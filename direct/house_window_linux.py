"""Variante independiente de la demo de 8 x 6 m con ventana en la habitación."""
import copy, json, os, subprocess, sys, tempfile
from pathlib import Path
from architecture_plus_v092 import DEMO, ROOT, build

HERE = Path(__file__).resolve().parent

def variant():
    spec = copy.deepcopy(DEMO)
    window, = [o for o in spec["openings"] if o["side"] == "F03"]
    room, = [r for r in spec["rooms"] if r["id"] == "I02"]
    x, y, width, depth = room["rect"]
    wall = spec["wall"]
    window["offset"] = round(y - wall + (depth - window["width"]) / 2, 6)
    start = wall + window["offset"]
    end = start + window["width"]
    if x != wall or not y < start < end < y + depth:
        raise ValueError("La ventana queda fuera de la habitación")
    pieces, _ = build(spec)
    for piece in pieces:
        if not piece["id"].startswith("M"):
            continue
        px, py, pz = piece["xyz"]
        dx, dy, dz = piece["size"]
        if (px <= wall <= px+dx and py < end and py+dy > start
                and pz < window["bottom"]+window["height"] and pz+dz > window["bottom"]):
            raise ValueError("Tabique en el vano")
    return spec

def main():
    spec = variant()
    print("Variante F03 verificada en parámetros. Ventana centrada en I02.", flush=True)
    if "--check-only" in sys.argv:
        return 0
    env = dict(os.environ, ECOBLEND_THREADS="2")
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp)/"house.json"
        f.write_text(json.dumps(spec), encoding="utf-8")
        run = subprocess.run([sys.executable,str(HERE/"architecture_plus_v092.py"),
                              "--engine","blender","--spec",str(f)],env=env,
                             stdout=subprocess.PIPE,text=True)
        if run.returncode:
            print(run.stdout)
            return run.returncode
        result=json.loads(run.stdout.strip().splitlines()[-1])
    folder=Path(result["folder"])
    if not result["ok"] or folder.parent.resolve()!=ROOT.resolve() or not (folder/"demo.glb").is_file():
        raise SystemExit("No se verificó la exportación")
    print("Nueva vivienda",folder.name,flush=True)
    env["ECOBLEND_REVIEW_JOB"]=folder.name
    return subprocess.call([sys.executable,str(HERE/"review_linux.py")],env=env)

if __name__=="__main__":
    sys.exit(main())
