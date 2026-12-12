"""Diagnóstico Linux de ECOAGENT y EcoBlend. Solo lectura, sin credenciales."""
import http.client
import json
import socket
import subprocess
from pathlib import Path

HOME = Path.home()
ROOT = HOME / "ECOAGENT/ECOAGENT-Open-Source-Browser-Automation"
NODE = HOME / ".local/ecoagent-node/bin/node"


def check(port, path=None, mode=None):
    if not path:
        try:
            with socket.create_connection(("127.0.0.1", port), 2):
                return "TCP activo, identidad sin verificar"
        except OSError:
            return "sin respuesta TCP"
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
    try:
        conn.request("GET", path)
        res = conn.getresponse()
        if res.status != 200:
            return f"HTTP {res.status}"
        body = res.read(65536)
        if path == "/":
            return "panel ECOAGENT" if b"ecoagent" in body.lower() else "HTTP 200 sin identificar"
        data = json.loads(body)
        if not isinstance(data, dict):
            return "JSON inesperado"
        if port == 8787:
            return "receptor activo" if data.get("receiver") is True else "receptor no confirmado"
        if data.get("mode") == mode and data.get("ok") is True:
            return "OK " + mode
        return "respuesta sin identificar"
    except (OSError, http.client.HTTPException, ValueError) as err:
        return type(err).__name__
    finally:
        conn.close()


def main():
    print("Lanzador unificado presente:", (ROOT / "unified.mjs").is_file())
    try:
        version = subprocess.check_output([str(NODE), "-v"], timeout=4, stderr=subprocess.DEVNULL)
        print("Node >=22:", int(version.strip().lstrip(b"v").split(b".")[0]) >= 22)
        for folder, module in [(".", "playwright"), ("cloud", "playwright"),
                                ("connector", "@modelcontextprotocol/sdk/server/streamableHttp.js"),
                                ("connector", "zod")]:
            cwd = ROOT / folder
            if not cwd.is_dir():
                print(folder, "carpeta ausente")
                continue
            code = "import.meta.resolve(process.argv[1])"
            rc = subprocess.run([str(NODE), "--input-type=module", "-e", code, module],
                                cwd=cwd, timeout=5, capture_output=True).returncode
            print(folder, module, "localizado" if not rc else "revisar dependencia")
    except (OSError, ValueError, subprocess.SubprocessError) as err:
        print("Node o dependencias:", type(err).__name__)
    for p, args in [(8787, ("/health",)), (8790, ("/",)), (8791, ()),
                    (8080, ("/health", "single-operator-preview")),
                    (8081, ("/health", "public-reader")), (8793, ())]:
        print(p, check(p, *args))
    print("8793 es opcional para Chrome Direct. Acceso desde ChatGPT sin verificar.")
    log = HOME / ".local/state/ecoblend/ecoagent.log"
    try:
        with log.open("rb") as stream:
            stream.seek(max(0, log.stat().st_size - 8192))
            tail = stream.read(8192)
        for key in ("ERR_MODULE_NOT_FOUND", "EADDRINUSE", "Health failed", "EACCES",
                    "Puerto ocupado", "stopped:", "health OK"):
            if key.encode() in tail:
                print("Registro reciente o anterior:", key)
    except OSError:
        print("Registro no disponible")


if __name__ == "__main__":
    main()
