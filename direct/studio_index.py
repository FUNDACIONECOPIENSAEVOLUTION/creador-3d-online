"""Index EcoBlend WebGL geometry. Run with a local recorrido.html to benchmark."""
import base64, re, shutil, statistics, subprocess, sys, tempfile, time
from pathlib import Path
from array import array

HERE=Path(__file__).resolve().parent
BIN=Path.home()/".cache"/"ecoblend"/"index-v1"

def python_pack(raw):
    seen={}
    ids=array("H")
    for i in range(0,len(raw),24):
        v=raw[i:i+24]
        n=seen.setdefault(v,len(seen))
        if n>=65536: return raw
        ids.append(n)
    if sys.byteorder!="little": ids.byteswap()
    return b"".join(seen)+ids.tobytes()

def native(raw):
    return subprocess.run([str(BIN)],input=raw,stdout=subprocess.PIPE,
                          check=True,timeout=10).stdout

def optimize(page,raw,fn=None):
    if not raw or len(raw)%72 or len(raw)>64*1024**2: return page
    try:
        packed=(fn or (native if BIN.is_file() else python_pack))(raw)
    except (OSError,subprocess.SubprocessError):
        packed=python_pack(raw)
    if len(packed)>=len(raw): return page
    count=len(raw)//24
    split=len(packed)-count*2
    if split<=0 or split%24 or split>65536*24: return page
    draw="gl.drawArrays(gl.TRIANGLES,0,roof?bytes.length/24:cut)"
    upload="gl.bufferData(gl.ARRAY_BUFFER,bytes,gl.STATIC_DRAW);"
    old=base64.b64encode(raw).decode()
    if any(page.count(s)!=1 for s in (old,draw,upload)): return page
    code=f"""gl.bufferData(gl.ARRAY_BUFFER,bytes.subarray(0,{split}),gl.STATIC_DRAW);
gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,bytes.subarray({split}),gl.STATIC_DRAW);"""
    return page.replace(old,base64.b64encode(packed).decode()).replace(upload,code).replace(
        draw,f"gl.drawElements(gl.TRIANGLES,roof?{count}:cut,gl.UNSIGNED_SHORT,0)")

def main(path):
    page=path.read_text(encoding="utf8")
    if "gl.drawElements(" in page: raise SystemExit("Ya optimizado. Usa el recorrido original.")
    raw=base64.b64decode(re.search(r"atob\('([^']+)'",page)[1],validate=True)
    if not raw or len(raw)%72 or len(raw)>64*1024**2: raise SystemExit("Datos incompatibles")
    timings={}
    def measure(fn):
        times=[]
        for _ in range(7):
            start=time.perf_counter()
            result=fn(raw)
            times.append(1000*(time.perf_counter()-start))
        timings[fn]=statistics.median(times)
        print(fn.__name__,round(statistics.median(times),2),"ms (mediana)")
        return result
    ref=measure(python_pack)
    if len(ref)>=len(raw): raise SystemExit("Sin ahorro. Se conserva el original.")
    ids=array("H")
    ids.frombytes(ref[-len(raw)//12:])
    if sys.byteorder!="little": ids.byteswap()
    if b"".join(ref[n*24:n*24+24] for n in ids)!=raw: raise SystemExit("Error de reconstrucción")
    result=optimize(page,raw,lambda _:ref)
    if result==page: raise SystemExit("Plantilla incompatible")
    target=path.with_name("recorrido-ligero.html")
    if not target.exists():
        with target.open("x",encoding="utf8") as f: f.write(result)
    elif target.read_text(encoding="utf8")!=result: raise SystemExit("Ya existe otra versión ligera")
    print(target, len(raw),"->",len(ref),"bytes. Reconstrucción exacta")
    if not shutil.which("rustc"):
        print("Python activo. Para comparar con Rust instala rustc y vuelve a ejecutar.")
        return
    BIN.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BIN.parent) as d:
        exe=Path(d)/"index"
        subprocess.run(["rustc","--edition=2021","-O",str(HERE/"studio_index.rs"),"-o",str(exe)],check=True)
        def rust(data):
            return subprocess.run([str(exe)],input=data,stdout=subprocess.PIPE,check=True,timeout=10).stdout
        if measure(rust)!=ref: raise SystemExit("Rust no coincide. Activación cancelada.")
        if timings[rust]>=timings[python_pack]:
            print("Sin ventaja de Rust. No se instala el nuevo binario.")
            return
        exe.replace(BIN)
        print("Rust verificado y activado para próximas demos.")

if __name__=="__main__":
    main(Path(sys.argv[1]))