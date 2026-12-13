#!/usr/bin/env python3
"""Linux launcher for existing EcoBlend services; no changes to Windows release."""
import os, pathlib, shutil, subprocess, sys, socket, time, webbrowser, signal, urllib.request, json
HERE=pathlib.Path(__file__).resolve().parent
def listening(port):
    with socket.socket() as s:
        s.settimeout(.2)
        return s.connect_ex(("127.0.0.1",port))==0
# Reopen only identified EcoBlend services; do not trust occupied ports alone.
CORE_TITLES={8787:b"<title>EcoBlend Studio v",8788:b"<title>EcoBlend Studio ",8789:b"<title>Reality Painter</title>"}
def recognized(port):
    import http.client
    conn=http.client.HTTPConnection("127.0.0.1",port,timeout=3)
    try:
        conn.request("GET","/")
        res=conn.getresponse()
        return res.status==200 and CORE_TITLES[port] in res.read(65536)
    except (OSError,http.client.HTTPException):
        return False
    finally:
        conn.close()

def core_state(probe=listening,identify=recognized):
    occupied=[p for p in CORE_TITLES if probe(p)]
    if not occupied: return "stopped"
    if len(occupied)==len(CORE_TITLES) and all(identify(p) for p in occupied):
        return "existing"
    return "conflict"

def check_mcp(eco,node):
    # Uses its own temporary stdio child; never changes existing services.
    script=eco/"connector/smoke-mcp-linux.mjs"
    if not node.is_file() or not script.is_file():
        print("MCP Linux: prueba no disponible; no se cambia la instalacion.",flush=True)
        return 1
    try:
        return subprocess.run([str(node),str(script)],cwd=eco,timeout=50).returncode
    except (OSError,subprocess.TimeoutExpired):
        print("MCP Linux: comprobacion local incompleta.",flush=True)
        return 1

def reopen(first=False):
    # Prefer the existing display. A deliberate --open-tabs can restore closed tabs.
    if not first and "--open-tabs" not in sys.argv:
        return
    webbrowser.open("http://127.0.0.1:8787/")
    webbrowser.open("http://127.0.0.1:8788/")

def should_start_ecoagent(eco,node,studio_only=False):
    return not studio_only and node.is_file() and (eco/"unified.mjs").is_file()

def main():
    if sys.platform != 'linux':
        raise SystemExit('Este lanzador es exclusivo de EcoBlend Linux. Utilice el lanzador Windows correspondiente.')
    root=HERE.parent
    projects=root/"projects"
    logs=pathlib.Path.home()/".local/state/ecoblend"
    eco=pathlib.Path.home()/"ECOAGENT"/"ECOAGENT-Open-Source-Browser-Automation"
    node=pathlib.Path.home()/".local/ecoagent-node/bin/node"
    if "--check-mcp" in sys.argv:
        raise SystemExit(check_mcp(eco,node))
    state=core_state()
    if state=="existing":
        print("EcoBlend Integral ya activo; se reutilizan los servicios. Acceso remoto sin verificar.",flush=True)
        if "--review" in sys.argv:
            raise SystemExit(subprocess.call([sys.executable,str(HERE/"review_linux.py")],cwd=HERE))
        reopen()
        return
    if state=="conflict":
        raise SystemExit("Servicios parciales o puertos no identificados; no se detiene ni duplica ningun proceso.")
    projects.mkdir(exist_ok=True)
    logs.mkdir(parents=True,exist_ok=True)
    os.environ.update(ECOBLEND_PROJECTS=str(projects),ECOBLEND_LOGS=str(logs),ECOBLEND_THREADS="2",ECOBLEND_TEXTURE_PX="1024",LIBGL_ALWAYS_SOFTWARE="1",DRI_PRIME="0")
    blender=shutil.which("blender")
    if not blender: raise SystemExit("Blender no encontrado")
    os.environ["ECOBLEND_BLENDER"]=blender
    wrapper=HERE/"freecad_linux.sh"
    if os.access(wrapper,os.X_OK): os.environ["ECOBLEND_FREECAD"]=str(wrapper)
    modules=[(8787,"panel_v0925"),(8788,"gallery_v0926_review"),(8789,"painter_panel_v092")]
    studio_only="--studio-only" in sys.argv
    eco_available=should_start_ecoagent(eco,node,studio_only)
    if studio_only: print("EcoBlend independiente; ECOAGENT no se inicia ni se detiene.",flush=True)
    elif not eco_available: print("EcoAgent no disponible; EcoBlend continuara",flush=True)
    os.environ["PLAYWRIGHT_BROWSERS_PATH"]=str(pathlib.Path.home()/".cache/ecoagent/browsers")
    ports=[p for p,_ in modules]
    eco_ports=[8790,8791,8080,8081]
    review=[sys.executable,str(HERE/"review_linux.py")]
    if "--review" in sys.argv and listening(8788):
        print("Revisando el visor existente sin reiniciar servicios.",flush=True)
        raise SystemExit(subprocess.call(review,cwd=HERE))
    if any(listening(p) for p in ports): raise SystemExit("Puertos ocupados: cierre servicios anteriores")
    children=[]
    def launch(module):
        code="import runpy,webbrowser;webbrowser.open=lambda *a,**k:False;runpy.run_module("+repr(module)+",run_name='__main__')"
        with (logs/(module+".log")).open("a") as log:
            return subprocess.Popen([sys.executable,"-u","-c",code],cwd=HERE,stdout=log,stderr=subprocess.STDOUT)
    try:
        for port,module in modules:
            children.append(launch(module))
        core_children=list(children)
        if eco_available and not any(listening(p) for p in eco_ports):
            try:
                with (logs/"ecoagent.log").open("a") as log:
                    children.append(subprocess.Popen([str(node),str(eco/"unified.mjs")],cwd=eco,stdout=log,stderr=subprocess.STDOUT))
            except OSError as e: print("EcoAgent no iniciado: "+str(e),flush=True)
        elif eco_available: print("EcoAgent: puertos ocupados; no se inicia otra instancia",flush=True)
        deadline=time.monotonic()+40
        while not all(listening(p) for p in ports):
            if any(c.poll() is not None for c in core_children) or time.monotonic()>deadline: raise RuntimeError("Arranque fallido; logs: "+str(logs))
            time.sleep(.2)
        print("EcoBlend activo; EcoAgent independiente; conexion remota no verificada",flush=True)
        reopen(first=True)
        if "--review" in sys.argv:
            if subprocess.call(review,cwd=HERE):
                print("Revisión incompleta. EcoBlend sigue abierto.",flush=True)
        retries=0
        while True:
            time.sleep(1)
            for i,proc in enumerate(core_children):
                if proc is None or proc.poll() is None:
                    continue
                port,module=modules[i]
                print(f"{module} terminó con código {proc.returncode}. Registro {logs/(module+'.log')}",flush=True)
                if port!=8788:
                    raise RuntimeError("Servicio detenido: "+module)
                if retries>=2 or listening(port):
                    print("Visor sin recuperar. Se mantienen los otros servicios.",flush=True)
                    core_children[i]=None
                    continue
                retries+=1
                print(f"Reiniciando visor, intento {retries}/2",flush=True)
                child=launch(module)
                children.append(child)
                core_children[i]=child
    finally:
        for c in children:
            if c.poll() is None: c.terminate()
        for c in children:
            try: c.wait(timeout=5)
            except subprocess.TimeoutExpired: c.kill();c.wait()
if __name__=="__main__":
    signal.signal(signal.SIGTERM,lambda *_:sys.exit(0))
    main()
