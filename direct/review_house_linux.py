"""Localiza y revisa la demostración de arquitectura en Linux."""
import argparse, json, os, re, struct, subprocess, sys
from pathlib import Path
from architecture_plus_v092 import ROOT, DEMO, build

HERE = Path(__file__).resolve().parent

def verify(folder):
    path = folder / "demo.glb"
    if path.is_symlink() or not path.is_file():
        return False
    with path.open("rb") as f:
        magic, version, total, n, kind = struct.unpack("<4sIII4s", f.read(20))
        if (magic,version,kind)!=(b"glTF",2,b"JSON") or total!=path.stat().st_size or not 0<n<=min(8388608,total-20):
            return False
        data=json.loads(f.read(n))
    pieces,_=build(DEMO)
    nodes=[node.get("name") for node in data["nodes"] if "mesh" in node]
    return len(nodes)==len(pieces) and set(nodes)=={p["id"] for p in pieces}

def locate_demo(root):
    hits=[]
    for folder in sorted(root.glob("job-*")):
        if folder.is_symlink() or not folder.is_dir() or not re.fullmatch("job-[A-Za-z0-9_-]+",folder.name):
            continue
        inv=folder/"surface_inventory.json"
        if inv.is_symlink() or not inv.is_file():
            continue
        try:
            if inv.stat().st_size>8388608:
                print(folder.name,"inventario demasiado grande")
                continue
            report=json.loads(inv.read_text(encoding="utf-8"))
            if report.get("spec")!=DEMO:
                print(folder.name,"otra especificación")
                continue
            if verify(folder):
                hits.append(folder)
                print(folder.name,"ficha y nombres de piezas coinciden")
            else:
                print(folder.name,"ficha coincidente, GLB ausente o diferente")
        except (OSError,ValueError,KeyError,TypeError,AttributeError,struct.error):
            print(folder.name,"inventario o GLB ilegible")
    return hits

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--create-if-missing",action="store_true")
    args=parser.parse_args()
    os.environ["ECOBLEND_THREADS"]="2"
    hits=locate_demo(ROOT)
    if not hits:
        if not args.create_if_missing:
            raise SystemExit("Sin coincidencia verificada. Para generar una copia use --create-if-missing.")
        print("Generando una demo independiente en Blender",flush=True)
        proc=subprocess.run([sys.executable,str(HERE/"architecture_plus_v092.py"),"--demo","--engine","blender"],capture_output=True,text=True)
        if proc.returncode:
            raise SystemExit("Falló la generación. Revise blender.log del proyecto nuevo.")
        folder=Path(json.loads(proc.stdout.strip().splitlines()[-1])["folder"])
        if folder.parent.resolve()!=ROOT.resolve() or not verify(folder):
            raise SystemExit("GLB generado sin verificar.")
    else:
        folder=max(hits,key=lambda p:(p/"demo.glb").stat().st_mtime_ns)
    print("Vivienda seleccionada",folder.name,flush=True)
    return subprocess.call([sys.executable,str(HERE/"review_linux.py")],env=dict(os.environ,ECOBLEND_REVIEW_JOB=folder.name))

if __name__=="__main__":
    sys.exit(main())
