"""Explicit, checksum-pinned pilot installer; no PATH changes or execution."""
import argparse, hashlib, io, json, os, platform, sys, tarfile, tempfile, urllib.request, zipfile
from pathlib import Path
from light_engine_lab import PROFILE, HERE, validate_host

LIMIT=64*1024*1024
LOCK=json.loads((HERE/"light_engine_lock.json").read_text())

def executable_bytes(raw, entry):
    if hashlib.sha256(raw).hexdigest()!=entry["sha256"]:
        raise ValueError("SHA-256 incorrecto")
    if entry["format"]=="raw":
        return raw
    if entry["format"]=="zip":
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            info=z.getinfo(entry["executable"])
            if info.is_dir() or info.file_size>LIMIT:
                raise ValueError("Archivo no admitido")
            return z.read(info)
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
        m=t.getmember(entry["executable"])
        if not m.isfile() or m.size>LIMIT:
            raise ValueError("Archivo no admitido")
        return t.extractfile(m).read()

def main():
    validate_host()
    if platform.machine().lower() not in ("amd64","x86_64"):
        raise SystemExit("Instalador piloto exclusivo de x86-64")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",choices=("bob","sculta","all"),default="all")
    p.add_argument("--source-dir",type=Path,help="Carpeta opcional con los archivos oficiales descargados")
    p.add_argument("--install",action="store_true",help="Sin esta opcion solo muestra el plan")
    a=p.parse_args()
    dest=Path.home()/".ecoblend-light"/PROFILE/"bin"
    for name in ("bob","sculta") if a.engine=="all" else (a.engine,):
        entry=LOCK[name].get(PROFILE)
        if not entry:
            print(f"{name}: no hay binario nativo para {PROFILE}; consulte guia WSL")
            continue
        target=dest/entry["executable"]
        print(name,LOCK[name]["version"],entry["url"],target)
        if not a.install:
            continue
        if target.exists():
            print("Se conserva el binario instalado; revise y retire manualmente si desea reemplazarlo.")
            continue
        if a.source_dir:
            src=a.source_dir/entry["url"].rsplit("/",1)[1]
            if src.stat().st_size>LIMIT: raise ValueError("Descarga demasiado grande")
            raw=src.read_bytes()
        else:
            with urllib.request.urlopen(entry["url"],timeout=60) as response:
                raw=response.read(LIMIT+1)
        if len(raw)>LIMIT: raise ValueError("Descarga demasiado grande")
        payload=executable_bytes(raw,entry)
        dest.mkdir(parents=True,exist_ok=True)
        with target.open("xb") as stream: stream.write(payload)
        if PROFILE=="linux": target.chmod(0o755)
        print("SHA-256 verificado; instalado sin ejecutar:",target)
if __name__=="__main__":
    main()
