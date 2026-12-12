"""EcoBlend creative tools: independent local applications, no automatic downloads."""
import argparse
import json
import shutil
from pathlib import Path

TOOLS = {
    "pixelorama": ("Orama-Interactive/Pixelorama", "MIT", ["pixelorama"], ["png", "gif"]),
    "laigter": ("azagaya/laigter", "review-required", ["laigter"], ["png"]),
    "blockbench": ("JannisX11/blockbench", "review-required", ["blockbench"], ["glb", "gltf"]),
    "goxel": ("guillaumechereau/goxel", "review-required", ["goxel"], ["obj", "vox"]),
    "dust3d": ("huxingyi/dust3d", "MIT (verify pinned version)", ["dust3d"], ["glb", "fbx"]),
    "furnace": ("tildearrow/furnace", "review-required", ["furnace"], ["wav"]),
    "bfxr2": ("increpare/bfxr2", "review-required", [], ["wav"]),
    "rigby2d": (None, "review-required", [], []),
    "pixelfx": ("patch-gg/pixelfx", "review-required; font exception", [], ["png"]),
}

def inventory():
    result = []
    for key, (repo, license_note, commands, formats) in TOOLS.items():
        executable = next((p for cmd in commands if (p := shutil.which(cmd))), None)
        result.append({"id": key, "source": "https://github.com/" + repo if repo else None,
                       "license": license_note, "executable": executable,
                       "formats_to_validate": formats, "status": "detected" if executable else "not_detected",
                       "distribution_approved": False})
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    rows = inventory()
    if args.selftest:
        assert len(rows) == 9
        assert len({r["id"] for r in rows}) == 9
        assert not any(r["distribution_approved"] for r in rows)
        print("CREATIVE REGISTRY SELFTEST OK")
    else:
        print(json.dumps(rows, indent=2))

if __name__ == "__main__":
    main()
