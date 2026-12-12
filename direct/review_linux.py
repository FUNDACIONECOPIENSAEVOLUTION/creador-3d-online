"""Prueba el visor existente o inicia una galería temporal solo para la revisión."""
import os
import sys
import time
import socket
import http.client
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGS = Path.home()/".local/state/ecoblend"


def listening(port):
    with socket.socket() as sock:
        sock.settimeout(1)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def check_gallery():
    conn = http.client.HTTPConnection("127.0.0.1", 8788, timeout=6)
    try:
        conn.request("GET", "/")
        response = conn.getresponse()
        if response.status != 200 or b"<title>EcoBlend" not in response.read(4096):
            raise SystemExit("8788 ocupado por un servicio sin identificar. Se conserva intacto.")
    finally:
        conn.close()


def main():
    env = os.environ.copy()
    env.setdefault("ECOBLEND_PROJECTS", str(HERE.parent/"projects"))
    env.setdefault("ECOBLEND_LOGS", str(LOGS))
    node = Path.home()/".local/ecoagent-node/bin/node"
    if not node.is_file() and "--check-only" not in sys.argv:
        raise SystemExit("No se encontró Node de ECOAGENT")
    child = None
    try:
        for port in (8787, 8788, 8789):
            print(port, "activo" if listening(port) else "sin escucha", flush=True)
        if not listening(8788):
            LOGS.mkdir(parents=True, exist_ok=True)
            log = LOGS/"gallery-recovery.log"
            print("Iniciando visor temporal en 127.0.0.1:8788", flush=True)
            code = "import runpy,webbrowser;webbrowser.open=lambda *a,**k:False;runpy.run_module('gallery_v0926_review',run_name='__main__')"
            with log.open("a") as f:
                child = subprocess.Popen([sys.executable,"-u","-c",code], cwd=HERE,
                                         env=env, stdout=f, stderr=subprocess.STDOUT)
            for _ in range(100):
                if child.poll() is not None:
                    raise SystemExit(f"El visor terminó con código {child.returncode}. Registro local {log}")
                if listening(8788):
                    break
                time.sleep(.1)
            else:
                raise SystemExit(f"Tiempo de inicio agotado. Registro local {log}")
        check_gallery()
        print("Visor EcoBlend confirmado", flush=True)
        if "--check-only" not in sys.argv:
            return subprocess.run([str(node),str(HERE/"ecoagent_views_linux.mjs")],
                                  cwd=HERE, env=env).returncode
        return 0
    finally:
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=4)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
            print("Visor temporal cerrado. Para mantenerlo abierto usa el lanzador de EcoBlend.")


if __name__ == "__main__":
    sys.exit(main())
