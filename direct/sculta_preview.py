"""Optional Sculta CLI preview of local EcoBlend GLBs. Original geometry stays private."""
import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile


def preview(source):
    source = Path(source).resolve(strict=True)
    if source.suffix.lower() != ".glb" or not 20 <= source.stat().st_size <= 128*1024**2:
        raise ValueError("Expected GLB (max 128 MiB)")
    with source.open("rb") as f:
        if struct.unpack("<4sII", f.read(12)) != (b"glTF", 2, source.stat().st_size):
            raise ValueError("Invalid GLB header")
    engine = shutil.which(os.environ.get("ECOBLEND_SCULTA") or "sculta")
    if not engine:
        raise FileNotFoundError("Instale Sculta CLI o indique ECOBLEND_SCULTA")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        shutil.copyfile(source, work/"model.glb")
        (work/"preview.sculta").write_text('load("model.glb")\n', encoding="utf8")
        subprocess.run([str(Path(engine).resolve()), "render", "--out", "view.png",
                        "preview.sculta"], cwd=work, check=True, timeout=90)
        png = work/"view.png"
        with png.open("rb") as f:
            if f.read(8) != b"\x89PNG\r\n\x1a\n" or f.read(8) != b"\0\0\0\rIHDR":
                raise ValueError("Invalid PNG header")
            f.seek(-12,2)
            if f.read() != b"\0\0\0\0IEND\xaeB\x60\x82":
                raise ValueError("Incomplete PNG")
        out = source.with_suffix(".sculta.png")
        with out.open("xb") as dest, png.open("rb") as src:
            shutil.copyfileobj(src, dest)
        return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb")
    try:
        print(preview(parser.parse_args().glb))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, str(error)+"\n")
