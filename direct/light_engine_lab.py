"""EcoBlend local architecture pilot. Fixed typed geometry, no remote execution."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import statistics
import struct
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
MAX_GLB = 128 * 1024 * 1024
ENGINES = ("bob", "sculta", "blender")
PROFILE = json.loads((HERE / "light_engine_profile.json").read_text())["profile"]


def validate_host():
    if (PROFILE == "windows" and sys.platform != "win32") or (PROFILE == "linux" and sys.platform != "linux"):
        raise ValueError("Perfil incompatible con este sistema operativo")


def architecture(spec):
    from architecture_plus_v092 import build
    pieces, surfaces = build(spec)
    if not 1 <= len(pieces) <= 600:
        raise ValueError("Limite de 600 piezas")
    result = {}
    for p in pieces:
        name = p["id"].replace("-", "_")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name) or name in result:
            raise ValueError("Identificador de pieza invalido")
        for key in ("xyz", "size", "color"):
            if len(p[key]) != 3 or any(type(v) not in (float, int) or not math.isfinite(v) for v in p[key]):
                raise ValueError("Geometria invalida")
        if any(v <= 0 or v > 200 for v in p["size"]) or any(abs(v) > 200 for v in p["xyz"]):
            raise ValueError("Dimension fuera del limite")
        if any(not 0 <= v <= 1 for v in p["color"]):
            raise ValueError("Color invalido")
        result[name] = p
    return result, surfaces


def num(v):
    return format(v, ".10f").rstrip("0").rstrip(".") or "0"


def tup(v):
    return "(" + ",".join(num(i) for i in v) + ")"


def scene_pipe(pieces, render=False, spec=None):
    lines = ['units("m")']
    for name, p in pieces.items():
        midpoint = [x + s / 2 for x, s in zip(p["xyz"], p["size"])]
        category = "roof" if p["id"] == "C01" else "floor" if p["id"] == "P01" or p["id"].endswith("-P") else "wall"
        # Keep render-only shaders out of the comparable geometry export.
        shader = (',shader="brick",scale=2,bump=0.1,color2=(0.45,0.35,0.3)' if render and category == "wall" and p["id"].startswith("F") else "")
        lines.append(f'{name} = box{tup(p["size"])} | move{tup(midpoint)} | mat("{category}",color={tup(p["color"])},roughness=0.75{shader})')
    if render:
        w, d, h = (spec[k] for k in ("width", "depth", "height"))
        lines.extend([
            f'camera({tup((w*1.45,-max(w,d)*1.25,h*1.65))}, {tup((w/2,d/2,h/2))}, fov=43)',
            'world(physical=3,sun=(-0.5,-0.7,0.65))',
            'ground(color=(0.33,0.40,0.27),roughness=0.9)',
            'render(size=(640,360),spp=16,bounces=6,threads=2,seed=42)'
        ])
    return "\n".join(lines) + "\n"


def glb_document(path):
    if path.is_symlink() or not 20 <= path.stat().st_size <= MAX_GLB:
        raise ValueError("GLB invalido")
    with path.open("rb") as f:
        magic, version, size, length, kind = struct.unpack("<4sIII4s", f.read(20))
        if (magic, version, size, kind) != (b"glTF", 2, path.stat().st_size, b"JSON") or not 2 <= length <= min(size-20, 16*1024*1024):
            raise ValueError("Cabecera GLB invalida")
        doc = json.loads(f.read(length))
        remaining = size - 20 - length
        if remaining < 8:
            raise ValueError("GLB sin malla binaria")
        binary, kind = struct.unpack("<I4s", f.read(8))
        if kind != b"BIN\0" or binary != remaining-8:
            raise ValueError("Chunk BIN invalido")
    if (not doc.get("meshes") or not doc.get("nodes") or any("uri" in x for x in doc.get("buffers", []))
            or any("bufferView" not in x for x in doc.get("images", []))):
        raise ValueError("GLB vacio o no autocontenido")
    return doc


def validate_glb(path, pieces):
    doc = glb_document(path)
    names = [n.get("name") for n in doc["nodes"] if "mesh" in n]
    if len(names) != len(pieces) or set(names) != set(pieces):
        raise ValueError("GLB no conserva todas las piezas")
    # Native engines publish per-part geometry; GLB bounds are independently checked
    # with Blender in verify_import.py. Here check each emitted mesh/primitive accessor.
    triangles = 0
    for node in doc["nodes"]:
        if "mesh" not in node: continue
        mesh = doc["meshes"][node["mesh"]]
        for primitive in mesh["primitives"]:
            if primitive.get("mode", 4) != 4 or "POSITION" not in primitive["attributes"]:
                raise ValueError("Primitiva invalida")
            pos = doc["accessors"][primitive["attributes"]["POSITION"]]
            if pos["count"] <= 0:
                raise ValueError("Malla vacia")
            count = doc["accessors"][primitive["indices"]]["count"] if "indices" in primitive else pos["count"]
            if count % 3:
                raise ValueError("Indices invalidos")
            triangles += count // 3
    if triangles != 12 * len(pieces):
        raise ValueError("Triangulacion inesperada para cajas")
    return {"mesh_nodes":len(names), "triangles":triangles, "bytes":path.stat().st_size}


def validate_report(path, pieces):
    report = json.loads(path.read_text(encoding="utf-8"))
    if not report.get("ok") or report.get("boolean_approximate") or set(report["parts"]) != set(pieces):
        raise ValueError("Diagnostico incompleto o aproximado")
    for name, p in pieces.items():
        r = report["parts"][name]
        if r.get("watertight") is not True:
            raise ValueError(f"Solido abierto: {name}")
        if not math.isclose(r["volume"], math.prod(p["size"]), rel_tol=6e-4, abs_tol=1e-7):
            raise ValueError(f"Volumen incorrecto: {name}")
        for got, want in ((r["bbox_min"],p["xyz"]), (r["bbox_max"], [a+b for a,b in zip(p["xyz"],p["size"])])):
            if len(got)!=3 or any(not math.isclose(a,b,abs_tol=3e-5,rel_tol=1e-6) for a,b in zip(got,want)):
                raise ValueError(f"Limites incorrectos: {name}")
    return report.get("elapsed_ms")


def command(engine, cwd, wsl_distro=None, wsl_bin=None):
    # Engines are configured by the local operator, not by the job JSON.
    if PROFILE == "windows" and engine == "bob":
        if not (wsl_distro and wsl_bin):
            raise FileNotFoundError("BOB Windows requiere WSL y binario Linux explicitos")
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", wsl_distro) or not wsl_bin.startswith("/") or "\x00" in wsl_bin:
            raise ValueError("Configuracion WSL invalida")
        exe = shutil.which("wsl.exe")
        if not exe:
            raise FileNotFoundError("WSL no disponible")
        return [exe, "--distribution", wsl_distro, "--cd", str(cwd), "--exec", wsl_bin]
    if engine == "blender":
        from agent_v04 import locate
        exe = locate("blender")
    else:
        override = os.environ.get("ECOBLEND_" + engine.upper())
        exe = shutil.which(override or engine)
        if not exe:
            base = Path.home()/".ecoblend-light"/PROFILE/"bin"
            candidate = base/(engine + (".exe" if PROFILE=="windows" else ""))
            exe = str(candidate) if candidate.is_file() else None
    if not exe:
        raise FileNotFoundError(f"Falta {engine}; instale fuera del repositorio")
    resolved = Path(exe).resolve(strict=True)
    if PROFILE=="windows" and resolved.suffix.lower() != ".exe":
        raise ValueError("Se requiere ejecutable nativo .exe")
    return [str(resolved)]


def run_process(cmd, cwd, log, limit):
    start = time.monotonic()
    peak = None
    with log.open("wb") as stream:
        child = subprocess.Popen(cmd,cwd=cwd,stdout=stream,stderr=subprocess.STDOUT)
        if sys.platform == "linux":
            while True:
                pid, status, usage = os.wait4(child.pid,os.WNOHANG)
                if pid:
                    child.returncode = os.waitstatus_to_exitcode(status)
                    peak = round(usage.ru_maxrss/1024,3)
                    break
                if time.monotonic()-start > limit:
                    child.kill()
                    _, status, usage = os.wait4(child.pid,0)
                    child.returncode = os.waitstatus_to_exitcode(status)
                    raise TimeoutError("Motor excedio tiempo limite")
                time.sleep(.001)
        else:
            try:
                child.wait(timeout=limit)
                if sys.platform == "win32":
                    from windows_ready import windows_peak_mib
                    peak = windows_peak_mib(child)
            except subprocess.TimeoutExpired:
                child.kill(); child.wait()
                raise TimeoutError("Motor excedio tiempo limite")
    if child.returncode:
        raise RuntimeError(f"Motor fallo ({child.returncode}); consulte {log.name}")
    return {"wall_ms":round((time.monotonic()-start)*1000,3),"peak_rss_mib":peak,"memory_metric":"windows_peak_working_set" if sys.platform=="win32" else "linux_child_peak_rss"}


def blender_cmd(base, mode):
    return base + ["--background","--factory-startup","--disable-autoexec","--threads","2","--python-exit-code","1","--python",str(HERE/"light_engine_blender.py"),"--",mode]


def png_check(path):
    if path.is_symlink() or not 45 <= path.stat().st_size < 32*1024*1024:
        raise ValueError("PNG invalido")
    b = path.read_bytes()
    if b[:8] != b"\x89PNG\r\n\x1a\n" or b[-12:] != b"\0\0\0\0IEND\xaeB\x60\x82":
        raise ValueError("PNG incompleto")
    w,h = struct.unpack_from(">II",b,16)
    if not (0 < w <= 1024 and 0 < h <= 1024):
        raise ValueError("Resolucion inesperada")
    return {"width":w,"height":h,"bytes":len(b)}


def render_cmd(engine, base):
    if engine == "bob":
        return base+["eval","--scene","--strict","--json","--render","preview.png","photo.pipe"]
    if engine == "sculta":
        return base+["eval","--scene","--strict","--no-fs","--json","--render","preview.png","--size","640","--view","iso","scene.pipe"]
    return blender_cmd(base,"render")


def evaluate(engine, pieces, surfaces, spec, root, runs, preview, wsl_distro, wsl_bin, verify=True):
    stage = Path(tempfile.mkdtemp(prefix=".light-",dir=root))
    try:
        base = command(engine, stage, wsl_distro, wsl_bin)
        version = base+(["version"] if engine=="bob" else ["--version"])
        run_process(version,stage,stage/"version.log",30)
        (stage/"scene.pipe").write_text(scene_pipe(pieces),encoding="utf-8")
        (stage/"pieces.json").write_text(json.dumps(pieces,allow_nan=False),encoding="utf-8")
        (stage/"surface_inventory.json").write_text(json.dumps({"units":"m","spec":spec,"pieces":list(pieces.values()),"surfaces":surfaces},ensure_ascii=False),encoding="utf-8")
        stats=[]
        for i in range(runs):
            out=stage/"demo.glb"
            if out.exists(): out.unlink()
            if (stage/"demo.blend").exists(): (stage/"demo.blend").unlink()
            if engine=="blender":
                cmd=blender_cmd(base,"build")
            else:
                cmd=base+["eval","--strict","--scene","--json"]+(["--no-fs"] if engine=="sculta" else [])+["--out","demo.glb","scene.pipe"]
            log=stage/f"run-{i+1}.log"
            s=run_process(cmd,stage,log,120)
            if engine!="blender": s["engine_ms"]=validate_report(log,pieces)
            metrics=validate_glb(out,pieces)
            stats.append(s)
        if verify:
            blender=command("blender",stage)
            run_process(blender_cmd(blender,"verify"),stage,stage/"verify.log",120)
        if preview:
            if engine=="bob": (stage/"photo.pipe").write_text(scene_pipe(pieces,True,spec),encoding="utf-8")
            render=run_process(render_cmd(engine,base),stage,stage/"render.log",180)
            render.update(png_check(stage/"preview.png"))
        else:
            render=None
        digest=hashlib.sha256((stage/"demo.glb").read_bytes()).hexdigest()
        data={"engine":engine,"profile":PROFILE,"status":"passed","runs":stats,
              "median_ms":round(statistics.median(s["wall_ms"] for s in stats),3),
              "peak_rss_mib":max((s["peak_rss_mib"] for s in stats if s["peak_rss_mib"] is not None),default=None),
              "glb":metrics,"sha256":digest,"independent_blender_geometry_check":verify,"render":render,
              "version":(stage/"version.log").read_text(encoding="utf-8",errors="replace").splitlines()[0]}
        (stage/"engine-report.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
        (stage/"studio_project.json").write_text(json.dumps({"name":f"Finca - piloto {engine}","state":"active"}),encoding="utf-8")
        # Publish only a validated project; no overwrite of existing jobs.
        target=root/f"job-light-{engine}-{stage.name.removeprefix('.light-')}"
        stage.rename(target)
        data["folder"]=str(target)
        return data
    except (OSError,ValueError,RuntimeError,TimeoutError,KeyError,TypeError,subprocess.SubprocessError) as exc:
        return {"engine":engine,"profile":PROFILE,"status":"failed","reason":str(exc),"logs":str(stage)}


def choose_engine(goal, profile, wsl_configured=False):
    if goal == "preview":
        return "sculta"
    if goal == "geometry":
        return "bob" if profile == "linux" else "sculta"
    if goal == "photo":
        return "bob" if profile == "linux" or wsl_configured else "blender"
    raise ValueError("Objetivo no admitido")


def select_engines(selected, profile, wsl_configured=False):
    if selected != "compare":
        return (selected,)
    if profile == "windows" and not wsl_configured:
        return ("sculta", "blender")
    return ENGINES


def check_finca_reference(manifest, spec, require_photos=False):
    """Local provenance gate; operator attests reviewed dimensions, no image inference."""
    if manifest.stat().st_size > 32768:
        raise ValueError("Manifiesto demasiado grande")
    record = json.loads(manifest.read_text(encoding="utf-8-sig"))
    if record.get("project") != "finca-sede-campestre" or record.get("dimensions_reviewed") is not True:
        raise ValueError("Se requiere la referencia de la finca y revision de cotas")
    if record.get("spec_sha256") != hashlib.sha256(spec.read_bytes()).hexdigest():
        raise ValueError("La especificacion no coincide con la revision aprobada")
    for key, extensions, required in (
        ("plans", {".dwg",".dxf",".pdf"}, True),
        ("photos", {".png",".jpg",".jpeg",".webp"}, require_photos),
        ("videos", {".mp4",".mov",".mkv"}, False),
    ):
        values=record.get(key,[])
        if not isinstance(values,list) or len(values)>100 or (required and not values):
            raise ValueError("Faltan referencias: "+key)
        for item in values:
            if not isinstance(item,str):
                raise ValueError("Ruta de referencia invalida")
            path=(manifest.parent/Path(item)).resolve(strict=True)
            if not path.is_file() or path.suffix.lower() not in extensions or path.stat().st_size<=0:
                raise ValueError("Referencia invalida: "+key)
    return {"reference":"finca-sede-campestre","reference_checked":True,
            "spec_sha256":record["spec_sha256"],"plans":len(record["plans"]),
            "photos":len(record.get("photos",[])),"videos":len(record.get("videos",[])),
            "limit":"Solo procedencia y cotas declaradas; no equivalencia visual ni automatica con DWG"}


def main():
    validate_host()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--projects",type=Path,required=True,help="Carpeta Projects de este equipo; nunca otra maquina")
    p.add_argument("--spec",type=Path,required=True,help="Especificacion local derivada de los planos de la finca")
    p.add_argument("--finca-manifest",type=Path,required=True,help="Manifiesto PRIVADO de referencias y cotas verificadas")
    selector=p.add_mutually_exclusive_group()
    selector.add_argument("--engine",choices=(*ENGINES,"compare"))
    selector.add_argument("--goal",choices=("geometry","preview","photo"),help="Selector piloto por objetivo; sin sustituir motores existentes")
    p.add_argument("--runs",type=int,choices=range(1,6),default=3)
    p.add_argument("--preview",action="store_true")
    p.add_argument("--wsl-distro");p.add_argument("--wsl-bin")
    a=p.parse_args()
    if a.spec.stat().st_size>32768: p.error("Spec demasiado grande")
    provenance=check_finca_reference(a.finca_manifest,a.spec,a.preview or a.goal in ("preview","photo"))
    spec=json.loads(a.spec.read_text(encoding="utf-8-sig"))
    pieces,surfaces=architecture(spec)
    root=a.projects.resolve();root.mkdir(parents=True,exist_ok=True)
    selected=a.engine or (choose_engine(a.goal,PROFILE,bool(a.wsl_distro and a.wsl_bin)) if a.goal else "compare")
    engines=select_engines(selected,PROFILE,bool(a.wsl_distro and a.wsl_bin))
    reports=[evaluate(e,pieces,surfaces,spec,root,a.runs,a.preview or a.goal in ("preview","photo"),a.wsl_distro,a.wsl_bin) for e in engines]
    for r in reports:
        if r["status"]=="passed":
            (Path(r["folder"])/"finca-provenance.json").write_text(json.dumps(provenance,indent=2),encoding="utf-8")
    print(json.dumps({"reference":provenance,"pieces":len(pieces),"surfaces":len(surfaces),"reports":reports},ensure_ascii=False,indent=2))
    return 0 if all(r["status"]=="passed" for r in reports) else 1


if __name__=="__main__":
    sys.exit(main())
