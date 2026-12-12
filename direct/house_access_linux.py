"""Comparación de circulación de la demo 8 x 6. No modifica proyectos existentes."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
from house_window_linux import variant, build, HERE, ROOT

def alternative():
    spec=variant()
    front,=[o for o in spec["openings"] if o["side"]=="F01"]
    front["offset"]=5.4
    m,n=spec["partitions"]
    m["doors"].append(dict(offset=3.8,width=.9,height=2.1))
    n["doors"]=[]
    return spec

def plan(spec,title,origin):
    pieces,_=build(spec)
    result=[f'<g transform="translate({origin} 100)"><text font-size="19" font-weight="bold" y="-19">{title}</text>']
    for room in spec["rooms"]:
        x,y,w,h=room["rect"]
        name=room["name"].replace("Habitacion","Habitación")
        cx,cy=60*(x+w/2),60*(6-y-h/2)
        fill={"I01":"#d5eee6","I02":"#f8e7d0","I03":"#e0eaf8"}[room["id"]]
        result.append(f'<rect x="{60*x}" y="{60*(6-y-h)}" width="{60*w}" height="{60*h}" fill="{fill}"/><text text-anchor="middle" x="{cx}" y="{cy}">{name}<tspan x="{cx}" dy="20" font-size="13">{w*h:.2f} m²</tspan></text>')
    for p in pieces:
        x,y,z=p["xyz"]
        a,b,c=p["size"]
        if z<=1.2<z+c:
            result.append(f'<rect x="{60*x}" y="{60*(6-y-b)}" width="{60*a}" height="{60*b}" fill="#20394b"/>')
    for o in spec["openings"]:
        if o["side"]=="F01":
            x=60*(o["offset"]+o["width"]/2)
            result.append(f'<path d="M{x} 379v-40m-7 9 7-9 7 9" fill="none" stroke="#b7441e" stroke-width="3"/><text x="{x}" y="398" text-anchor="middle" fill="#b7441e">Entrada</text>')
        if o["side"]=="F03":
            y=60*(6-.2-o["offset"])
            result.append(f'<path d="M6 {y}v{-60*o["width"]}" stroke="#008bb5" stroke-width="5"/>')
    return "".join(result)+"</g>"

def compare():
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 570" width="1080" height="570" font-family="sans-serif" font-size="16" fill="#20394b"><rect width="100%" height="100%" fill="white"/><text x="40" y="35" font-size="22" font-weight="bold">EcoBlend · Vivienda de prueba de 8 × 6 m</text>'
            +plan(variant(),"Actual · Acceso por la habitación",40)
            +plan(alternative(),"Propuesta · Acceso por la sala",560)
            +'<text x="40" y="542" font-size="14">Corte a 1,20 m · Azul indica la ventana. Los huecos entre muros son pasos. Esquema conceptual sin uso constructivo.</text></svg>')

def main():
    spec=alternative()
    build(spec)
    if "--check-only" in sys.argv:
        return 0
    env=dict(os.environ,ECOBLEND_THREADS="2")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"spec.json"
        path.write_text(json.dumps(spec),encoding="utf-8")
        result=subprocess.run([sys.executable,str(HERE/"architecture_plus_v092.py"),"--engine","blender","--spec",str(path)],env=env,text=True,stdout=subprocess.PIPE)
        if result.returncode:
            print(result.stdout)
            return result.returncode
        folder=Path(json.loads(result.stdout.strip().splitlines()[-1])["folder"])
    if folder.parent.resolve()!=ROOT.resolve() or not (folder/"demo.glb").is_file():
        raise SystemExit("Exportación sin confirmar")
    svg=folder/"circulation.svg"
    with svg.open("x",encoding="utf-8") as f:
        f.write(compare())
    print("Proyecto nuevo",folder.name,svg,flush=True)
    subprocess.Popen(["xdg-open",str(svg)])
    env["ECOBLEND_REVIEW_JOB"]=folder.name
    return subprocess.call([sys.executable,str(HERE/"review_linux.py")],env=env)

if __name__=="__main__":
    sys.exit(main())
