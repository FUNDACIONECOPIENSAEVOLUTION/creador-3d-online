"""Importación local DWG para Linux. No envía el plano ni modifica el original."""
import argparse
from collections import Counter
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def select():
    desktop = Path(subprocess.check_output(["xdg-user-dir", "DESKTOP"], text=True).strip())
    folders = [p for p in desktop.iterdir() if p.is_dir() and
               p.name.casefold().strip() == "finca ecopiensa sede campestre"]
    files = [f for folder in folders for f in folder.iterdir()
             if f.is_file() and f.suffix.lower() == ".dwg"]
    if len(files) == 1:
        return files[0]
    if shutil.which("zenity"):
        result = subprocess.run(["zenity", "--file-selection", "--title=Seleccione el plano DWG",
                                 "--filename=" + str((folders or [desktop])[0]) + "/"],
                                capture_output=True, text=True)
        if result.returncode == 0:
            return Path(result.stdout.rstrip("\n"))
    raise SystemExit("Indique el DWG con su ruta como argumento.")


def inspect_dxf(path):
    section = prev = units = None
    types, layers = Counter(), Counter()
    with path.open(encoding="latin1") as stream:
        for line in stream:
            code = int(line.strip())
            value = next(stream, "").strip()
            if prev == (0, "SECTION") and code == 2:
                section = value
            if prev == (9, "$INSUNITS") and code == 70:
                units = value
            if code == 0 and value == "ENDSEC":
                section = None
            if section == "ENTITIES":
                if code == 0:
                    types[value] += 1
                if code == 8:
                    layers[value] += 1
            prev = code, value
    if prev != (0, "EOF") or not types:
        raise ValueError("DXF incompleto o sin entidades")
    return units, types, layers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dwg", nargs="?", type=Path)
    parser.add_argument("--abrir", action="store_true")
    args = parser.parse_args()
    src = (args.dwg or select()).resolve()
    if not src.is_file() or src.suffix.lower() != ".dwg":
        raise SystemExit("Seleccione un archivo DWG.")
    local = Path.home() / "EcoBlendStudio/tools/libredwg/programs/dwg2dxf"
    exe = str(local) if os.access(local, os.X_OK) else shutil.which("dwg2dxf")
    if not exe:
        raise SystemExit("No se encontró dwg2dxf.")
    root = src.parent / "02_Planos_DXF"
    root.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="CAD_", dir=root))
    temp = folder / "revision.dxf"
    log = folder / "conversion.log"
    print("Registro local:", log, flush=True)
    with log.open("wb") as output:
        result = subprocess.run([exe, "-o", str(temp), str(src)], cwd=folder,
                                stdout=output, stderr=subprocess.STDOUT)
    if result.returncode or not temp.is_file():
        raise SystemExit(f"Conversión fallida ({result.returncode}). Revise {log}")
    try:
        units, types, layers = inspect_dxf(temp)
    except ValueError as exc:
        raise SystemExit(f"Revisar DXF antes de abrirlo: {exc}") from exc
    dest = folder / "Plano.dxf"
    temp.rename(dest)
    print("DXF:", dest, "\nINSUNITS:", units, "\nEntidades:", sum(types.values()),
          "\nTipos:", types.most_common(12), "\nCapas usadas:", len(layers),
          "\nCapas frecuentes:", layers.most_common(15), flush=True)
    if args.abrir:
        subprocess.run(["flatpak", "run", "--filesystem=" + str(folder) + ":ro",
                        "org.freecad.FreeCAD", str(dest)], check=True)


if __name__ == "__main__":
    main()
