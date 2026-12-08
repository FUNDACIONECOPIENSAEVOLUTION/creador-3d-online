#!/usr/bin/env python3
"""Linux launcher for existing EcoBlend services; no changes to Windows release."""
import os, pathlib, shutil, subprocess, sys, socket, time, webbrowser
HERE=pathlib.Path(__file__).resolve().parent
def listening(port):
    with socket.socket() as s:
        s.settimeout(.2)
        return s.connect_ex(("127.0.0.1",port))==0
def main():
    root=HERE.parent
    projects=root/"projects"
    logs=pathlib.Path.home()/".local/state/ecoblend"
    projects.mkdir(exist_ok=True)
    logs.mkdir(parents=True,exist_ok=True)
    os.environ.update(ECOBLEND_PROJECTS=str(projects),ECOBLEND_LOGS=str(logs),ECOBLEND_THREADS="2",ECOBLEND_TEXTURE_PX="1024",LIBGL_ALWAYS_SOFTWARE="1",DRI_PRIME="0")
    blender=shutil.which("blender")
    if not blender: raise SystemExit("Blender no encontrado")
    os.environ["ECOBLEND_BLENDER"]=blender
    wrapper=HERE/"freecad_linux.sh"
    if os.access(wrapper,os.X_OK): os.environ["ECOBLEND_FREECAD"]=str(wrapper)
    modules=[(8787,"panel_v0925"),(8788,"gallery_v0916"),(8789,"painter_panel_v092")]
    if any(listening(p) for p,_ in modules): raise SystemExit("Puertos ocupados: cierre servicios anteriores")
    children=[]
    try:
        for port,module in modules:
            code="import runpy,webbrowser;webbrowser.open=lambda *a,**k:False;runpy.run_module("+repr(module)+",run_name='__main__')"
            with (logs/(module+".log")).open("a") as log:
                children.append(subprocess.Popen([sys.executable,"-u","-c",code],cwd=HERE,stdout=log,stderr=subprocess.STDOUT))
        deadline=time.monotonic()+20
        while not all(listening(p) for p,_ in modules):
            if any(c.poll() is not None for c in children) or time.monotonic()>deadline: raise RuntimeError("Arranque fallido; logs: "+str(logs))
            time.sleep(.2)
        print("EcoBlend activo: 8787, 8788, 8789",flush=True)
        webbrowser.open("http://127.0.0.1:8787/")
        webbrowser.open("http://127.0.0.1:8788/")
        while all(c.poll() is None for c in children): time.sleep(1)
        raise RuntimeError("Servicio detenido; consulte "+str(logs))
    finally:
        for c in children:
            if c.poll() is None: c.terminate()
        for c in children:
            try: c.wait(timeout=5)
            except subprocess.TimeoutExpired: c.kill();c.wait()
if __name__=="__main__": main()
