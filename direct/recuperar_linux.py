"""Diagnóstico local de LibreDWG y recuperación opcional de EcoBlend en Linux."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import studio_launcher_integrated_linux as studio

HOME = Path.home()
CAD = HOME / "EcoBlendStudio/tools/libredwg"
ECO = HOME / "ECOAGENT/ECOAGENT-Open-Source-Browser-Automation"
NODE = HOME / ".local/ecoagent-node/bin/node"
PORTS = (8790, 8791, 8080, 8081)


def sample(root):
    result = {}
    for p in Path("/proc").glob("[0-9]*"):
        try:
            name = (p / "comm").read_text().strip()
            if name not in ("make", "cc1", "gcc", "as", "ld", "ld.bfd", "sudo", "ar"):
                continue
            if not (p / "cwd").readlink().is_relative_to(root):
                continue
            fields = (p / "stat").read_text().split()
            result[(p.name, name)] = int(fields[13]) + int(fields[14])
        except (OSError, IndexError, ValueError):
            continue
    return result


def report(root):
    first = sample(root)
    if first:
        time.sleep(3)
    last = sample(root)
    print("LibreDWG, procesos observados:", [k[1] for k in last])
    if last:
        progress = any(k not in first or v > first[k] for k,v in last.items())
        print("Actividad detectada." if progress else "Sin avance visible en 3 s. Revise la terminal original.")
    print("Objetos:", sum(1 for _ in (root / "src").rglob("*.o")))
    exe = shutil.which("dwg2dxf") or "/usr/local/bin/dwg2dxf"
    for tool in (Path(exe), root / "programs/dwg2dxf"):
        if tool.is_file() and os.access(tool, os.X_OK):
            try:
                r = subprocess.run([str(tool), "--version"], timeout=5, capture_output=True)
                print(tool, "código", r.returncode, (r.stdout+r.stderr)[:180].decode(errors="replace"))
                if not r.returncode:
                    return
            except (OSError, subprocess.TimeoutExpired):
                print("Prueba incompleta", tool)
    print("Conversor sin verificar. No se reinició la compilación.")


def recover(start):
    state = studio.core_state()
    busy = [p for p in PORTS if studio.listening(p)]
    print("EcoBlend:", state, "Puertos ocupados del grupo ECOAGENT:", busy,
          "Acceso remoto sin verificar.", flush=True)
    if not start:
        return
    if state == "conflict":
        raise SystemExit("Servicios parciales o desconocidos. Se conservan.")
    if state == "stopped":
        os.execv(sys.executable, [sys.executable, studio.__file__, "--open-tabs"])
        return
    if not busy and studio.should_start_ecoagent(ECO, NODE):
        print("Iniciando ECOAGENT en esta terminal. Manténgala abierta.", flush=True)
        os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(HOME / ".cache/ecoagent/browsers")
        os.chdir(ECO)
        os.execv(str(NODE), [str(NODE), str(ECO / "unified.mjs")])
        return
    print("EcoBlend activo. ECOAGENT ocupado o sin lanzador disponible. No se duplican procesos.")


if __name__ == "__main__":
    if sys.platform != "linux":
        raise SystemExit("Solo Linux")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--iniciar", action="store_true")
    args = parser.parse_args()
    report(CAD.resolve())
    recover(args.iniciar)
