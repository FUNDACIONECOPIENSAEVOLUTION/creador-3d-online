"""Export one reviewed storey to Pascal. All input dimensions except DXF in mm."""
import argparse
import hashlib
import json
import math
import tempfile
from pathlib import Path

from dxf_solid_pipeline import prepare, dump, number
from dwg_solid_pipeline import plan_review


def wall_axis(part, review):
    pts = part["points_mm"]
    edge = review["axis_edge"]
    if len(pts) != 4 or type(edge) is not int or edge not in range(4):
        raise ValueError("expected four corners and an explicit longitudinal edge")
    a, b, c, d = pts[edge:] + pts[:edge]
    width = number(review["thickness_mm"], .1, 200000)
    length = math.dist(a, b)
    if length <= width:
        raise ValueError("ambiguous axis or wrong thickness")
    # Match the complete oriented rectangle, including the two far corners.
    ux, uy = ((b[i] - a[i]) / length for i in range(2))
    side = 1 if ux*(d[1]-a[1]) - uy*(d[0]-a[0]) > 0 else -1
    offset = (-uy*width*side, ux*width*side)
    def shifted(p, fraction):
        return [v + fraction*dv for v, dv in zip(p, offset)]
    if max(math.dist(shifted(a, 1), d), math.dist(shifted(b, 1), c)) > .01:
        raise ValueError("profile disagrees with reviewed rectangle")
    return shifted(a, .5), shifted(b, .5), width


def export(source, selection, review, destination):
    expected = review["dxf_sha256"]
    plan = (plan_review(source, selection, expected) if source.is_dir()
            else prepare(source, selection))
    if plan["source_sha256"] != expected:
        raise ValueError("DXF revision changed")
    walls = review["walls"]
    if set(walls) != {p["id"] for p in plan["parts"]}:
        raise ValueError("review every selected wall exactly once")
    ox, oy = plan["origin_xy_mm"]
    base = number(review["base_mm"], -100000, 100000)
    height = number(review["storey_mm"], .1, 100000)
    # Require the reviewed rectangular site, never use Pascal's default plot.
    x0, y0, x1, y1 = [number(v, -1e12, 1e12) for v in review["site_bounds_mm"]]
    if not (x0 < x1 and y0 < y1):
        raise ValueError("invalid site bounds")
    nodes = {}
    def add(key, parent, **fields):
        nodes[key] = dict(id=key, type=key.split("_")[0], object="node",
                          visible=True, metadata={}, parentId=parent, children=[], **fields)
        if parent:
            nodes[parent]["children"].append(key)
    site = [[(x-ox)/1000, (oy-y)/1000] for x,y in
            [(x0,y1),(x1,y1),(x1,y0),(x0,y0)]]
    add("site_eco", None, polygon=dict(type="polygon", points=site))
    add("building_eco", "site_eco", position=[0,0,0], rotation=[0,0,0])
    add("level_eco", "building_eco", level=0, baseElevation=base/1000, height=height/1000)
    mapping = {}
    for part in plan["parts"]:
        name = part["id"]
        if part["base_mm"] != base or part["height_mm"] > height:
            raise ValueError(f"{name}: outside reviewed storey")
        if any(not (x0 <= x+ox <= x1 and y0 <= y+oy <= y1) for x,y in part["points_mm"]):
            raise ValueError(f"{name}: outside site")
        try:
            start, end, width = wall_axis(part, walls[name])
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"{name}: {exc}") from exc
        key = "wall_" + hashlib.sha256(name.encode()).hexdigest()[:24]
        add(key, "level_eco", start=[start[0]/1000, -start[1]/1000],
            end=[end[0]/1000, -end[1]/1000], thickness=width/1000,
            height=part["height_mm"]/1000, frontSide="unknown", backSide="unknown")
        mapping[key] = dict(id=name, handle=part["handle"])
    provenance = dict(origin_xy_mm=[ox,oy], units=plan["source_units"],
                      dxf_sha256=expected, walls=mapping)
    if "dwg_import" in plan:
        provenance["dwg_sha256"] = plan["dwg_import"]["dwg_sha256"]
    if destination.exists():
        raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        folder = Path(tmp) / "revision"
        folder.mkdir(mode=0o700)
        dump(folder / "scene.pascal.json", dict(nodes=nodes, rootNodeIds=["site_eco"]))
        dump(folder / "private-map.json", provenance)
        folder.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("source", "selection", "review", "destination"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    export(args.source, json.loads(args.selection.read_text(encoding="utf8")),
           json.loads(args.review.read_text(encoding="utf8")), args.destination)
