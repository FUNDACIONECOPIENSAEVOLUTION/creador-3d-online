"""Opt-in Windows wrapper; does not change the stable release."""
import ctypes
import sys
import subprocess
import pathlib
import urllib.request
import socket

HERE = pathlib.Path(__file__).resolve().parent
PORTS = {8787: "EcoBlend Studio", 8788: "EcoBlend | Studio"}

def listening(port):
    with socket.socket() as sock:
        sock.settimeout(0.3)
        return sock.connect_ex(("127.0.0.1", port)) == 0

def identified(port, marker):
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open("http://127.0.0.1:%d/" % port, timeout=2) as response:
            return response.status == 200 and marker in response.read(262144).decode("utf-8", errors="replace")
    except (OSError, ValueError):
        return False

def main():
    if sys.platform != "win32":
        raise SystemExit("Windows only")
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateMutexW
    create.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
    create.restype = ctypes.c_void_p
    close = kernel.CloseHandle
    close.argtypes = [ctypes.c_void_p]
    close.restype = ctypes.c_int
    handle = create(None, False, "Local\\EcoBlendStudioLauncherV0925")
    error = ctypes.get_last_error()
    if not handle:
        raise ctypes.WinError(error)
    try:
        if error == 183:
            print("EcoBlend ya se esta iniciando o esta activo; no se abren nuevas pestanas.")
            return 0
        if all(identified(p, marker) for p, marker in PORTS.items()):
            print("EcoBlend activo; se conservan servicios y pestanas existentes.")
            return 0
        if any(listening(p) for p in (8787, 8788, 8789)):
            print("Inicio parcial o puerto ocupado; no se cierran procesos ni se abren pestanas.")
            return 2
        return subprocess.call([sys.executable, str(HERE / "studio_launcher_portable_v0925.py"), *sys.argv[1:]], cwd=HERE)
    finally:
        close(handle)

if __name__ == "__main__":
    raise SystemExit(main())
