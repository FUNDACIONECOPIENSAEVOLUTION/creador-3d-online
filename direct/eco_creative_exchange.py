"""Local-only asset staging. Does not execute assets or install tools."""
import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path
from eco_creative_tools import TOOLS

MAX_BYTES = 64 * 1024 * 1024
FORMATS = {"png", "gif", "glb", "wav", "vox"}

def stage(tool, source, workspace):
    if tool not in TOOLS:
        raise ValueError("Unknown tool")
    source = Path(source)
    ext = source.suffix.lower().lstrip(".")
    if ext not in FORMATS or ext not in TOOLS[tool][3]:
        raise ValueError("Unsupported exchange format")
    if not source.is_file() or source.is_symlink():
        raise ValueError("Regular local file required")
    with source.open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    if not data or len(data) > MAX_BYTES:
        raise ValueError("Invalid asset size")
    signatures = {"png": b"\x89PNG\r\n\x1a\n", "gif": b"GIF8", "glb": b"glTF", "wav": b"RIFF", "vox": b"VOX "}
    if not data.startswith(signatures[ext]) or (ext == "wav" and data[8:12] != b"WAVE"):
        raise ValueError("Invalid asset signature")
    digest = hashlib.sha256(data).hexdigest()
    root = Path(workspace).resolve() / "CreativeAssets"
    root.mkdir(parents=True, exist_ok=True)
    if root.is_symlink():
        raise ValueError("Symlink workspace")
    dest = Path(tempfile.mkdtemp(prefix=tool + "-", dir=root))
    asset = dest / ("asset." + ext)
    asset.write_bytes(data)
    record = {"tool": tool, "sha256": digest, "bytes": len(data), "format": ext,
              "asset": asset.name, "license_status": "review_required", "validated": "signature_only"}
    (dest / "provenance.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return dest

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tool", choices=sorted(TOOLS))
    p.add_argument("source")
    p.add_argument("workspace")
    a = p.parse_args()
    print(stage(a.tool, a.source, a.workspace))

if __name__ == "__main__":
    main()
