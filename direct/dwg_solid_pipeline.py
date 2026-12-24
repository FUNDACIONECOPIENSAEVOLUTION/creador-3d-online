"""Private DWG conversion and reviewed DXF -> solid/GLB bridge.

Conversion never authorizes solid generation. Review the derived DXF and its
units/handles, then supply its SHA-256 and an explicit selection. No uploads.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from dxf_solid_pipeline import MAX_SOURCE, build, digest, dump, inventory, prepare

SCHEMA = "ecoblend.dwg-review.v1"
HASH = re.compile(r"[0-9a-f]{64}")
DWG_HEADER = re.compile(rb"AC10[0-9]{2}")


def converter_path(explicit=None):
    candidate = explicit or shutil.which("dwg2dxf")
    if not candidate and os.name != "nt":
        local = Path.home() / "EcoBlendStudio/tools/libredwg/programs/dwg2dxf"
        if local.is_file() and os.access(local, os.X_OK):
            candidate = str(local)
    if not candidate:
        raise ValueError("LibreDWG dwg2dxf not found; provide --converter")
    exe = Path(candidate).resolve(strict=True)
    if not exe.is_file() or not os.access(exe, os.X_OK):
        raise ValueError("Converter is not an executable file")
    return exe


def convert_dwg(source, review_root, converter=None):
    source = Path(source).resolve(strict=True)
    root = Path(review_root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Review root must be an existing private directory")
    if source.suffix.lower() != ".dwg" or not source.is_file() or not 6 <= source.stat().st_size <= MAX_SOURCE:
        raise ValueError("Expected local DWG <= 64 MiB")
    with source.open("rb") as stream:
        header = stream.read(6)
    if not DWG_HEADER.fullmatch(header):
        raise ValueError("Unrecognized DWG header")
    exe = converter_path(converter)
    original_sha = digest(source)
    converter_sha = digest(exe)
    stage = Path(tempfile.mkdtemp(prefix=".dwg-import-", dir=root))
    copied = stage / "input.dwg"
    dxf = stage / "review.dxf"
    try:
        # LibreDWG sees only a temporary copy, never the original DWG path.
        shutil.copyfile(source, copied)
        if digest(copied) != original_sha or digest(source) != original_sha:
            raise ValueError("DWG changed during copy")
        with (stage / "conversion.log").open("xb") as log:
            subprocess.run([str(exe), "-o", str(dxf), str(copied)], cwd=stage,
                           stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                           timeout=180, check=True)
        if digest(copied) != original_sha or digest(source) != original_sha:
            raise ValueError("DWG changed during conversion")
        if digest(exe) != converter_sha:
            raise ValueError("Converter changed during conversion")
        if dxf.is_symlink() or not dxf.is_file():
            raise ValueError("Converter did not produce a regular DXF")
        info = inventory(dxf)
        if not info["types"]:
            raise ValueError("Converted DXF has no modelspace entities")
        manifest = {"schema": SCHEMA, "converter": "LibreDWG dwg2dxf",
                    "converter_sha256": converter_sha,
                    "dwg_version": header.decode("ascii"), "dwg_sha256": original_sha,
                    "dxf_sha256": info["sha256"]}
        dump(stage / "manifest.json", manifest)
        dump(stage / "inventory.json", info)
        copied.unlink()
        final = root / stage.name.replace(".dwg-import-", "dwg-review-", 1)
        stage.rename(final)
        return {"status": "review_required", "folder": str(final), **manifest,
                "inventory": info}
    except Exception as exc:
        # Never expose failed conversions as review-ready bundles.
        copied.unlink(missing_ok=True)
        raise RuntimeError(f"Unpublished local DWG conversion: {stage}; {exc}") from exc


def reviewed_source(folder, expected_dxf_sha256):
    if not isinstance(expected_dxf_sha256, str) or not HASH.fullmatch(expected_dxf_sha256):
        raise ValueError("Supply the reviewed DXF SHA-256")
    folder = Path(folder).resolve(strict=True)
    manifest_path = folder / "manifest.json"
    dxf = folder / "review.dxf"
    if (not folder.name.startswith("dwg-review-") or manifest_path.is_symlink()
            or not manifest_path.is_file() or manifest_path.stat().st_size > 8192
            or dxf.is_symlink() or not dxf.is_file() or not 1 <= dxf.stat().st_size <= MAX_SOURCE):
        raise ValueError("Invalid review bundle")
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (not isinstance(m, dict) or set(m) != {"schema", "converter", "converter_sha256",
                                              "dwg_version", "dwg_sha256", "dxf_sha256"}
            or m["schema"] != SCHEMA or m["converter"] != "LibreDWG dwg2dxf"
            or not isinstance(m["dwg_version"], str) or not re.fullmatch(r"AC10[0-9]{2}", m["dwg_version"])
            or not all(isinstance(m[k], str) and HASH.fullmatch(m[k])
                       for k in ("converter_sha256", "dwg_sha256", "dxf_sha256"))):
        raise ValueError("Invalid DWG manifest")
    if m["dxf_sha256"] != expected_dxf_sha256 or digest(dxf) != expected_dxf_sha256:
        raise ValueError("Reviewed DXF SHA-256 mismatch; reconvert or review again")
    return dxf, m


def plan_review(folder, spec, expected_dxf_sha256):
    dxf, m = reviewed_source(folder, expected_dxf_sha256)
    plan = prepare(dxf, spec)
    if plan["source_sha256"] != expected_dxf_sha256:
        raise ValueError("Reviewed DXF SHA-256 mismatch")
    plan["dwg_import"] = m
    return plan


def build_review(folder, spec, expected_dxf_sha256, projects, freecad, blender):
    dxf, m = reviewed_source(folder, expected_dxf_sha256)
    return build(dxf, spec, Path(projects), freecad, blender,
                 expected_source_sha256=expected_dxf_sha256, source_provenance=m)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("convert", help="Convert to private review bundle without building solids")
    c.add_argument("dwg", type=Path)
    c.add_argument("--review-root", type=Path, required=True)
    c.add_argument("--converter", help="Path to local dwg2dxf executable")
    for name in ("plan", "build"):
        s = sub.add_parser(name)
        s.add_argument("bundle", type=Path)
        s.add_argument("--spec", type=Path, required=True)
        s.add_argument("--expect-dxf-sha256", required=True)
        if name == "build":
            s.add_argument("--projects", type=Path, required=True)
            s.add_argument("--freecad", required=True, help="Local FreeCAD CLI executable")
            s.add_argument("--blender", required=True, help="Local Blender executable")
    a = p.parse_args()
    if a.command == "convert":
        result = convert_dwg(a.dwg, a.review_root, a.converter)
    else:
        if a.spec.stat().st_size > 256 * 1024:
            p.error("Spec too large")
        spec = json.loads(a.spec.read_text(encoding="utf-8-sig"))
        if a.command == "plan":
            result = plan_review(a.bundle, spec, a.expect_dxf_sha256)
        else:
            result = build_review(a.bundle, spec, a.expect_dxf_sha256, a.projects, a.freecad, a.blender)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
