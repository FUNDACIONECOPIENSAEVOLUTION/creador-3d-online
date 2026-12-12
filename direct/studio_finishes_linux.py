"""Regenerate a separate Casa 48 viewer from the original local demo."""
import base64,json,math,re,sys
from pathlib import Path
from studio_index import optimize

def build(path):
    page=path.read_text(encoding="utf8")
    if 'gl.drawElements(' in page:
        raise ValueError("Usa el recorrido.html original sin indexar")
    m=re.search(r"atob\('([A-Za-z0-9+/=]+)'\).*?,walls=(\[.*?\]),cut=(\d+);",page)
    if not m: raise ValueError("Se requiere la plantilla Casa 48 original")
    raw=base64.b64decode(m[1],validate=True)
    walls=json.loads(m[2])
    if not all(len(b)==4 and all(type(x) in (float,int) and math.isfinite(x) for x in b) for b in walls):
        raise ValueError("Colisiones inválidas")
    if len(raw)%72 or not 0<int(m[3])*24<len(raw) or int(m[3])%3:
        raise ValueError("Geometría inválida")
    t=Path(__file__).with_name("studio_walk_template.html").read_text(encoding="utf8")
    result=optimize(t.replace("__MODEL__",m[1]).replace("__BOXES__",json.dumps(walls)).replace("__ROOF__",str(int(m[3]))),raw)
    out=path.with_name("recorrido-acabados.html")
    if out.exists():
        if out.read_text(encoding="utf8")!=result: raise FileExistsError("Conserva o renombra la versión anterior")
    else:
        with out.open("x",encoding="utf8") as f: f.write(result)
    print(out,"bytes",out.stat().st_size)

if __name__=="__main__": build(Path(sys.argv[1]))