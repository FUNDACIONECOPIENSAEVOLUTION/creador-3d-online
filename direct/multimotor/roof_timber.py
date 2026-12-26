"""Portable, explicit geometric timber layout. Not a structural calculation.

All coordinates and dimensions are local millimetres. The caller must review
the facet, sections, direction, and support positions. No filesystem access
except the CLI's explicitly supplied JSON input and exclusive output.
"""
import argparse
import json
import math
import re
from pathlib import Path

MAX_MEMBERS = 2048
MAX_MM = 1_000_000.0
ROLES = frozenset({"primary_beam", "perimeter_beam", "ridge_beam", "hip_beam",
                   "valley_beam", "purlin", "column", "brace"})
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}\Z")


def token(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("invalid module, revision or member identifier")
    return value


def numeric(value, minimum=-MAX_MM, maximum=MAX_MM):
    if type(value) not in (int, float) or not minimum <= value <= maximum:
        raise ValueError("non-finite or out-of-range dimension")
    return float(value)


def vec(value):
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError("expected XYZ list in local millimetres")
    return tuple(numeric(x) for x in value)


def section(value):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("provide reviewed section [width_mm, depth_mm]")
    return [numeric(x, .1, 10000) for x in value]


def unit(v):
    length = math.hypot(*v)
    if not math.isfinite(length) or length < 0.01:
        raise ValueError("zero-length direction")
    return tuple(x / length for x in v)


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def dot(a, b):
    return sum(x*y for x,y in zip(a,b))


def cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])


def member(identifier, role, start, end, dims, width_axis):
    # Cross-section axes are perpendicular to the member. Section dimensions
    # and supports are inputs, never guessed by this geometric tool.
    token(identifier)
    axis = unit(sub(end, start))
    u = unit(width_axis)
    if abs(dot(axis, u)) > 1e-7:
        raise ValueError(f"{identifier}: section axis must be perpendicular to member")
    v = unit(cross(axis, u))
    for coordinate in (*start, *end):
        numeric(coordinate)
    return {"id": identifier, "role": role, "start_mm": list(start),
            "end_mm": list(end), "section_mm": dims, "width_axis": list(u),
            "depth_axis": list(v), "length_mm": math.dist(start, end)}


def layout(spec):
    if not isinstance(spec, dict) or spec.get("schema") != "ecoblend.roof-timber.v1" or spec.get("units") != "mm":
        raise ValueError("expected reviewed v1 geometry in mm")
    if spec.get("reviewed_geometry") is not True:
        raise ValueError("explicit geometry review required")
    module_id, revision = token(spec["roof_module_id"]), token(spec["revision"])
    f = spec["rectangular_facet"]
    a, b = vec(f["eave_start_mm"]), vec(f["eave_end_mm"])
    if abs(a[2] - b[2]) > 1e-7:
        raise ValueError("v1 requires horizontal eave")
    width = math.dist(a, b)
    across = unit(sub(b, a))
    run = numeric(f["horizontal_run_mm"], .1, MAX_MM)
    slope = numeric(f["slope_percent"], 0.01, 300)
    side = f["uphill_side"]
    if type(side) is not int or side not in (-1, 1):
        raise ValueError("explicit uphill side (+1 left / -1 right of eave direction)")
    step = numeric(f["max_spacing_mm"], .1, MAX_MM)
    dims = section(f["rafter_section_mm"])
    # Include both edges without duplicating a last member on exact multiples.
    # Stations use centre lines; do not infer overhang or cuts.
    count = math.floor(width / step)
    if count + 2 > MAX_MEMBERS:
        raise ValueError("rafter limit exceeded")
    stations = [i*step for i in range(count+1)]
    if abs(width - stations[-1]) <= 1e-7:
        stations[-1] = width
    else:
        stations.append(width)
    uphill = (-across[1]*side, across[0]*side, 0.0)
    rise = run*slope/100.0
    members = []
    for i, distance in enumerate(stations):
        start = tuple(a[j] + across[j]*distance for j in range(3))
        end = (start[0]+uphill[0]*run, start[1]+uphill[1]*run, start[2]+rise)
        members.append(member(f"rafter-{i+1:04d}", "secondary_rafter", start, end, dims, across))
    explicit = spec.get("reviewed_support_members", [])
    if not isinstance(explicit, list) or len(members) + len(explicit) > MAX_MEMBERS:
        raise ValueError("support count limit")
    ids = {m["id"] for m in members}
    for raw in explicit:
        ident = token(raw["id"])
        if ident in ids or raw["role"] not in ROLES:
            raise ValueError("duplicate member or unsupported role")
        ids.add(ident)
        members.append(member(ident, raw["role"], vec(raw["start_mm"]), vec(raw["end_mm"]),
                              section(raw["section_mm"]), vec(raw["width_axis"])))
    return {"schema": "ecoblend.roof-timber-plan.v1", "roof_module_id": module_id,
            "revision": revision, "units": "mm", "layer": "timber_structure",
            "placement": "local_only", "geometry_status": "reviewed_input_only",
            "structural_design_verified": False, "roof_covering_included": False,
            "rafter_count": len(stations), "member_count": len(members), "members": members}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.spec.stat().st_size > 2 * 1024 * 1024:
        raise ValueError("input too large")
    plan = layout(json.loads(args.spec.read_text(encoding="utf8")))
    data = json.dumps(plan, allow_nan=False, indent=2) + "\n"
    with args.output.open("x", encoding="utf8") as f:
        f.write(data)


if __name__ == "__main__":
    main()
