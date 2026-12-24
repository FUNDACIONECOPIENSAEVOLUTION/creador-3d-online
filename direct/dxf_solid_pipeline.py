"""Local DXF -> reviewed profiles -> editable FreeCAD extrusions -> Blender/GLB.

No layer-name inference, remote execution, uploads or changes to the input DXF.
The model contains only the explicitly selected, straight, simple closed profiles.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import tempfile

UNITS = {"mm": (4, 1), "cm": (5, 10), "m": (6, 1000),
         "in": (1, 25.4), "ft": (2, 304.8)}
MAX_SOURCE = 64 * 1024 * 1024
MAX_COMPONENTS = 512
MAX_VERTICES = 256
MAX_TOTAL_VERTICES = 20000
MAX_MODELSPACE = 100000
EPS = 1e-6  # millimetres


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def dump(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


def number(value, lo, hi):
    if type(value) not in (int, float) or not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError("Numeric field outside allowed range")
    return float(value)


def open_dxf(source):
    import ezdxf
    if source.suffix.lower() != ".dxf" or not source.is_file() or not 1 <= source.stat().st_size <= MAX_SOURCE:
        raise ValueError("Expected a local DXF <= 64 MiB")
    sha = digest(source)
    doc = ezdxf.readfile(source)
    if len(doc.modelspace()) > MAX_MODELSPACE:
        raise ValueError("Modelspace entity limit exceeded")
    audit = doc.audit()
    if audit.has_errors or audit.has_fixes:
        raise ValueError("DXF audit errors or repairs; repair a separate copy first")
    if digest(source) != sha:
        raise ValueError("DXF changed during reading")
    return doc, sha


def closed_2d_profile(entity):
    kind = entity.dxftype()
    return ((kind == "LWPOLYLINE" and entity.closed) or
            (kind == "POLYLINE" and entity.is_2d_polyline and entity.is_closed))


def inventory(source):
    """Local inventory; do not share the report without reviewing its private data."""
    doc, sha = open_dxf(source)
    entities = doc.modelspace()
    return {"status": "inventory_only", "sha256": sha,
            "insunits": int(doc.header.get("$INSUNITS", 0)),
            "types": dict(Counter(e.dxftype() for e in entities)),
            "layers": dict(Counter(e.dxf.layer for e in entities)),
            "candidate_handles": [{"handle": e.dxf.handle, "layer": e.dxf.layer,
                                   "vertices": len(e), "entity_type": e.dxftype()} for e in entities
                                  if closed_2d_profile(e)],
            "note": "Candidates are not automatically validated or classified."}


def cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def intersects(a, b, c, d):
    def sign(p, q, r):
        z = cross(p, q, r)
        tol = EPS * max(1, math.dist(p, q))
        return 0 if abs(z) <= tol else (1 if z > 0 else -1)

    def on(p, q, r):
        return all(min(x, y)-EPS <= z <= max(x, y)+EPS for x, y, z in zip(p, q, r))

    o1, o2, o3, o4 = sign(a, b, c), sign(a, b, d), sign(c, d, a), sign(c, d, b)
    return ((o1*o2 < 0 and o3*o4 < 0) or
            (o1 == 0 and on(a, b, c)) or (o2 == 0 and on(a, b, d)) or
            (o3 == 0 and on(c, d, a)) or (o4 == 0 and on(c, d, b)))


def polygon(entity, scale):
    if not closed_2d_profile(entity):
        raise ValueError("Selected handle must be a closed LWPOLYLINE or 2D POLYLINE")
    if len(entity) > MAX_VERTICES + 1:
        raise ValueError("Profile vertex limit exceeded")
    if tuple(entity.dxf.extrusion) != (0, 0, 1):
        raise ValueError("Only XY profiles at zero elevation; supply base_mm explicitly")
    if entity.dxf.thickness != 0:
        raise ValueError("DXF thickness is not a reviewed extrusion; supply height_mm explicitly")
    if entity.dxftype() == "LWPOLYLINE":
        elevation = (entity.dxf.elevation,)
        if entity.dxf.const_width != 0:
            raise ValueError("Polyline width is not a solid footprint")
        raw = entity.get_points("xyseb")
    else:
        # Legacy POLYLINE is also used for 3D, fitted curves and meshes.
        # Accept only ordinary straight 2D vertices (closed + optional PLINEGEN).
        if entity.dxf.flags & ~(1 | 128) or entity.dxf.smooth_type != 0:
            raise ValueError("Fitted or non-simple legacy POLYLINE is unsupported")
        elevation = tuple(entity.dxf.elevation)
        if entity.dxf.default_start_width != 0 or entity.dxf.default_end_width != 0:
            raise ValueError("Polyline width is not a solid footprint")
        raw = []
        for vertex in entity.vertices:
            v = vertex.dxf
            x, y, z = tuple(v.location)
            if v.flags != 0:
                raise ValueError("Fitted or non-simple legacy POLYLINE vertex is unsupported")
            if not math.isfinite(z) or abs(z * scale) > EPS:
                raise ValueError("Only XY profiles at zero elevation; supply base_mm explicitly")
            raw.append((x, y, v.start_width, v.end_width, v.bulge))
    if any(not math.isfinite(v) or abs(v * scale) > EPS for v in elevation):
        raise ValueError("Only XY profiles at zero elevation; supply base_mm explicitly")
    pts = []
    for x, y, start, end, bulge in raw:
        if start != 0 or end != 0 or bulge != 0:
            raise ValueError("Bulges and variable widths require a reviewed conversion")
        pts.append([number(float(x)*scale, -1e9, 1e9), number(float(y)*scale, -1e9, 1e9)])
    if len(pts) > 1 and math.dist(pts[0], pts[-1]) <= EPS:
        pts.pop()
    if not 3 <= len(pts) <= MAX_VERTICES:
        raise ValueError("Invalid profile vertex count")
    n = len(pts)
    for i in range(n):
        a, b, c = pts[i-1], pts[i], pts[(i+1)%n]
        if math.dist(a, b) <= EPS:
            raise ValueError("Duplicate consecutive vertices")
        if abs(cross(a, b, c)) <= EPS*max(1, math.dist(a, b), math.dist(b, c)):
            if sum((a[k]-b[k])*(c[k]-b[k]) for k in range(2)) > 0:
                raise ValueError("Adjacent profile edges overlap")
        for j in range(i+1, n):
            if j == i+1 or (i == 0 and j == n-1):
                continue
            if intersects(b, c, pts[j], pts[(j+1)%n]):
                raise ValueError("Self-intersecting or touching profile")
    # Translate before the shoelace calculation to avoid large-coordinate cancellation.
    origin = pts[0]
    rel = [[x-origin[0], y-origin[1]] for x, y in pts]
    signed = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(rel, rel[1:]+rel[:1])) / 2
    if abs(signed) < 1:
        raise ValueError("Degenerate profile area")
    if signed < 0:
        pts.reverse()
    return pts, abs(signed)


def prepare(source, spec):
    if not isinstance(spec, dict) or set(spec) != {"units", "components"} or spec["units"] not in UNITS:
        raise ValueError("Specify reviewed units and components")
    code, scale = UNITS[spec["units"]]
    doc, sha = open_dxf(source)
    header = int(doc.header.get("$INSUNITS", 0))
    if header not in (0, code):
        raise ValueError("Explicit units disagree with DXF INSUNITS")
    components = spec["components"]
    if not isinstance(components, list) or not 1 <= len(components) <= MAX_COMPONENTS:
        raise ValueError("Component limit exceeded")
    used, ids, parts = set(), set(), []
    total_vertices = 0
    for comp in components:
        if not isinstance(comp, dict) or set(comp) != {"handle", "id", "base_mm", "height_mm", "color"}:
            raise ValueError("Each component needs handle, id, base_mm, height_mm and color")
        handle, name = comp["handle"], comp["id"]
        if (not isinstance(handle, str) or not re.fullmatch(r"[0-9A-Fa-f]{1,16}", handle)
                or handle.upper() in used or not isinstance(name, str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,39}", name)
                or name.casefold() in ids):
            raise ValueError("Duplicate or invalid handle/component ID")
        handle = handle.upper()
        used.add(handle)
        ids.add(name.casefold())
        ent = doc.entitydb.get(handle)
        if ent is None or not ent.is_alive or ent.dxf.owner != doc.modelspace().layout_key:
            raise ValueError("Handle not in modelspace")
        pts, area = polygon(ent, scale)
        total_vertices += len(pts)
        if total_vertices > MAX_TOTAL_VERTICES:
            raise ValueError("Total profile vertex limit exceeded")
        base = number(comp["base_mm"], -100000, 100000)
        height = number(comp["height_mm"], .1, 100000)
        color = comp["color"]
        if not isinstance(color, list) or len(color) != 3:
            raise ValueError("Expected explicit RGB color")
        color = [number(v, 0, 1) for v in color]
        parts.append({"id": name, "handle": handle, "layer": ent.dxf.layer,
                      "entity_type": ent.dxftype(), "points_mm": pts, "base_mm": base, "height_mm": height,
                      "area_mm2": area, "color": color})
    # Recenter XY only, keeping a reversible source origin (Z is reviewed separately).
    origin = [min(point[axis] for p in parts for point in p["points_mm"]) for axis in range(2)]
    for p in parts:
        p["points_mm"] = [[v[0]-origin[0], v[1]-origin[1]] for v in p["points_mm"]]
        if any(abs(v) > 200000 for point in p["points_mm"] for v in point):
            raise ValueError("Selected model exceeds 200 m per XY axis")
        bounds = [[min(v[i] for v in p["points_mm"]) for i in range(2)]+[p["base_mm"]],
                  [max(v[i] for v in p["points_mm"]) for i in range(2)]+[p["base_mm"]+p["height_mm"]]]
        p["bounds_mm"] = bounds
    if digest(source) != sha:
        raise ValueError("DXF changed during preparation")
    return {"schema": "ecoblend.dxf-solid.v1", "status": "reviewed_selection_only",
            "source_sha256": sha, "unit_header": header, "source_units": spec["units"],
            "units": "mm", "origin_xy_mm": origin, "selected": len(parts),
            "unselected_modelspace_entities": len(doc.modelspace())-len(parts),
            "parts": parts}


CAD = r'''import FreeCAD as App, Part, Sketcher, json, pathlib, math
out=pathlib.Path(__file__).resolve().parent
plan=json.loads((out/'plan.json').read_text(encoding='utf-8'))
doc=App.newDocument('EcoBlendDXF')
objs=[]
for i,p in enumerate(plan['parts']):
    sketch=doc.addObject('Sketcher::SketchObject','Profile_%04d'%i)
    points=[App.Vector(x,y,0) for x,y in p['points_mm']]
    sketch.addGeometry([Part.LineSegment(a,b) for a,b in zip(points,points[1:]+points[:1])],False)
    for j in range(len(points)):
        sketch.addConstraint(Sketcher.Constraint('Coincident',j,2,(j+1)%len(points),1))
    sketch.Placement.Base=App.Vector(0,0,p['base_mm'])
    obj=doc.addObject('Part::Extrusion','Solid_%04d'%i)
    obj.Label=p['id'];obj.Base=sketch;obj.Dir=App.Vector(0,0,1)
    obj.LengthFwd=p['height_mm'];obj.Solid=True
    obj.addProperty('App::PropertyString','ComponentId','Source');obj.ComponentId=p['id']
    obj.addProperty('App::PropertyString','SourceHandle','Source');obj.SourceHandle=p['handle']
    obj.addProperty('App::PropertyString','DXFLayer','Source');obj.DXFLayer=p['layer']
    obj.addProperty('App::PropertyString','SourceOriginXYmm','Source');obj.SourceOriginXYmm=json.dumps(plan['origin_xy_mm'])
    if sketch.ViewObject: sketch.ViewObject.Visibility=False
    objs.append(obj)
doc.recompute()
def check(o,p):
    s=o.Shape
    expected=p['area_mm2']*p['height_mm']
    if s.isNull() or not s.isValid() or len(s.Solids)!=1 or not math.isclose(s.Volume,expected,rel_tol=1e-7,abs_tol=.01):
        raise RuntimeError('Invalid solid '+p['id'])
    b=s.BoundBox
    bounds=[[b.XMin,b.YMin,b.ZMin],[b.XMax,b.YMax,b.ZMax]]
    if any(abs(a-b)>.001 for row,want in zip(bounds,p['bounds_mm']) for a,b in zip(row,want)):
        raise RuntimeError('CAD bounds mismatch '+p['id'])
    return {'id':p['id'],'bounds_mm':bounds,'volume_mm3':s.Volume}
for o,p in zip(objs,plan['parts']):check(o,p)
doc.saveAs(str(out/'demo.FCStd'))
Part.export(objs,str(out/'demo.step'))
App.closeDocument(doc.Name)
doc=App.openDocument(str(out/'demo.FCStd'))
found={o.ComponentId:o for o in doc.Objects if hasattr(o,'ComponentId')}
if set(found)!={p['id'] for p in plan['parts']}:raise RuntimeError('FCStd component inventory mismatch')
report=[];meshes=[]
for p in plan['parts']:
    o=found[p['id']]
    if o.TypeId!='Part::Extrusion' or o.Base.TypeId!='Sketcher::SketchObject':
        raise RuntimeError('Parametric profile not preserved')
    report.append(check(o,p))
    v,f=o.Shape.tessellate(.05)
    if not v or not f:raise RuntimeError('Empty mesh')
    meshes.append({'id':p['id'],'vertices':[[q.x/1000,q.y/1000,q.z/1000] for q in v],
                   'faces':[list(t) for t in f],'color':p['color'],'layer':p['layer'],'handle':p['handle']})
App.closeDocument(doc.Name)
step=Part.read(str(out/'demo.step'))
if step.isNull() or not step.isValid() or len(step.Solids)!=len(report) or not math.isclose(step.Volume,sum(r['volume_mm3'] for r in report),rel_tol=1e-7,abs_tol=.01):
    raise RuntimeError('STEP reopen volume/count mismatch')
(out/'cad-proof.json').write_text(json.dumps({'reopened':True,'step_reopened':True,'components':report}),encoding='utf-8')
(out/'mesh.json').write_text(json.dumps(meshes),encoding='utf-8')
'''

BLENDER = r'''import bpy, json, pathlib
out=pathlib.Path(__file__).resolve().parent
plan=json.loads((out/'plan.json').read_text(encoding='utf-8'))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system='METRIC'
bpy.context.scene.unit_settings.scale_length=1
for p in json.loads((out/'mesh.json').read_text(encoding='utf-8')):
    mesh=bpy.data.meshes.new(p['id'])
    mesh.from_pydata(p['vertices'],[],p['faces']);mesh.update()
    if mesh.validate():raise RuntimeError('Invalid mesh '+p['id'])
    o=bpy.data.objects.new(p['id'],mesh);bpy.context.collection.objects.link(o)
    o['component_id']=p['id'];o['dxf_layer']=p['layer'];o['source_handle']=p['handle']
    mat=bpy.data.materials.new(p['id']+'_Preview')
    mat.diffuse_color=(*p['color'],1);mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*p['color'],1)
    shader.inputs['Roughness'].default_value=.8
    mesh.materials.append(mat)
def verify():
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    by={o.get('component_id'):o for o in meshes}
    if len(meshes)!=len(plan['parts']) or set(by)!={p['id'] for p in plan['parts']}:
        raise RuntimeError('Component inventory mismatch')
    report=[]
    for p in plan['parts']:
        o=by[p['id']]
        pts=[o.matrix_world @ v.co for v in o.data.vertices]
        if not pts or not o.data.polygons or not o.data.materials:
            raise RuntimeError('Missing geometry/material')
        lo=[min(v[i] for v in pts) for i in range(3)]
        hi=[max(v[i] for v in pts) for i in range(3)]
        if any(abs(a-b/1000)>.0002 for row,want in zip((lo,hi),p['bounds_mm']) for a,b in zip(row,want)):
            raise RuntimeError('Metric bounds mismatch '+p['id'])
        if o.get('source_handle')!=p['handle']:
            raise RuntimeError('Source handle lost')
        report.append({'id':p['id'],'bounds_m':[lo,hi],'faces':len(o.data.polygons)})
    return report
verify()
bpy.ops.wm.save_as_mainfile(filepath=str(out/'demo.blend'))
bpy.ops.export_scene.gltf(filepath=str(out/'demo.glb'),export_format='GLB',export_extras=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(out/'demo.glb'))
(out/'visual-proof.json').write_text(json.dumps({'reimported':True,'components':verify()}),encoding='utf-8')
'''


def verify_glb(path, expected):
    size = path.stat().st_size
    if not 28 <= size <= 128*1024*1024:
        raise ValueError("GLB size outside limits")
    with path.open("rb") as stream:
        magic, version, total, length, kind = struct.unpack("<4sIII4s", stream.read(20))
        if (magic, version, total, kind) != (b"glTF", 2, size, b"JSON") or not 2 <= length <= min(size-28, 16*1024*1024):
            raise ValueError("Invalid GLB header")
        doc = json.loads(stream.read(length))
        n, kind = struct.unpack("<I4s", stream.read(8))
        if kind != b"BIN\0" or n != size-28-length or not n:
            raise ValueError("Invalid GLB binary chunk")
    if any("uri" in x for k in ("images", "buffers") for x in doc.get(k, [])):
        raise ValueError("External GLB resources")
    ids = [n.get("extras", {}).get("component_id") for n in doc.get("nodes", []) if "mesh" in n]
    if len(ids) != len(expected) or set(ids) != set(expected):
        raise ValueError("GLB component IDs differ from selected handles")


def run_engine(command, cwd, name):
    with (cwd/(name+".log")).open("wb") as log:
        subprocess.run(command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=log,
                       stderr=subprocess.STDOUT, timeout=300, check=True,
                       env={**os.environ, "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2"})


def build(source, spec, root, freecad, blender, *, expected_source_sha256=None, source_provenance=None):
    source = source.resolve(strict=True)
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Projects must be an existing local directory")
    plan = prepare(source, spec)
    if expected_source_sha256 is not None and plan["source_sha256"] != expected_source_sha256:
        raise ValueError("Reviewed DXF SHA-256 mismatch")
    if source_provenance is not None:
        plan["dwg_import"] = source_provenance
    stage = Path(tempfile.mkdtemp(prefix=".dxf-solid-", dir=root))
    try:
        dump(stage/"plan.json", plan)
        (stage/"cad.py").write_text(CAD, encoding="utf-8")
        (stage/"visual.py").write_text(BLENDER, encoding="utf-8")
        run_engine([freecad, str(stage/"cad.py")], stage, "freecad")
        for name in ("demo.FCStd", "demo.step", "mesh.json", "cad-proof.json"):
            if not (stage/name).is_file() or not (stage/name).stat().st_size:
                raise ValueError("Missing CAD output "+name)
        run_engine([blender, "--background", "--factory-startup", "--disable-autoexec",
                    "--threads", "2", "--python-exit-code", "1", "--python", str(stage/"visual.py")], stage, "blender")
        for name in ("demo.FCStd", "demo.step", "demo.blend", "demo.glb", "cad-proof.json", "visual-proof.json"):
            if not (stage/name).is_file() or not (stage/name).stat().st_size:
                raise ValueError("Missing output "+name)
        expected = {p["id"] for p in plan["parts"]}
        cad = json.loads((stage/"cad-proof.json").read_text(encoding="utf-8"))
        visual = json.loads((stage/"visual-proof.json").read_text(encoding="utf-8"))
        if not (cad["reopened"] and cad["step_reopened"] and visual["reimported"]):
            raise ValueError("Engine proof missing")
        for proof in (cad, visual):
            if len(proof["components"]) != len(expected) or {p["id"] for p in proof["components"]} != expected:
                raise ValueError("Engine component mismatch")
        verify_glb(stage/"demo.glb", expected)
        if digest(source) != plan["source_sha256"]:
            raise ValueError("DXF changed during build")
        (stage/"mesh.json").unlink()
        report = {"status": "selected_profiles_verified", "components": len(expected),
                  "source_sha256": plan["source_sha256"], "origin_xy_mm": plan["origin_xy_mm"],
                  "unselected_modelspace_entities": plan["unselected_modelspace_entities"],
                  "cad": cad, "visual": visual, "outputs": {n:digest(stage/n) for n in
                       ("demo.FCStd", "demo.step", "demo.blend", "demo.glb", "plan.json")},
                  "limitations": "Explicit profiles only; no holes, openings, roof interpretation, overlap or structural certification."}
        if source_provenance is not None:
            report["dwg_import"] = source_provenance
        dump(stage/"audit.json", report)
        dump(stage/"studio_project.json", {"name": "DXF - perfiles extruidos revisados", "state": "active"})
        target = root/("job-dxf-solid-"+stage.name.removeprefix(".dxf-solid-"))
        stage.rename(target)
        return {**report, "project": target.name, "folder": str(target),
                "viewer": "http://127.0.0.1:8788/?job="+target.name}
    except Exception as exc:
        raise RuntimeError(f"Unpublished local stage: {stage}; {exc}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dxf", type=Path)
    parser.add_argument("--spec", type=Path, help="Local reviewed selection JSON")
    parser.add_argument("--projects", type=Path)
    parser.add_argument("--apply", action="store_true", help="Authorize local CAD and visual build")
    parser.add_argument("--freecad")
    parser.add_argument("--blender")
    args = parser.parse_args()
    if not args.spec:
        if args.apply:
            parser.error("--apply requires a reviewed --spec")
        print(json.dumps(inventory(args.dxf), ensure_ascii=False, indent=2))
        return
    if args.spec.stat().st_size > 256*1024:
        parser.error("Spec too large")
    spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
    if not args.apply:
        result = prepare(args.dxf, spec)
    else:
        from agent_v04 import locate
        freecad = args.freecad or locate("freecad")
        wrapper = Path(__file__).with_name("freecad_linux.sh")
        if not freecad and os.name != "nt" and os.access(wrapper, os.X_OK):
            freecad = str(wrapper)
        blender = args.blender or locate("blender")
        if not args.projects or not freecad or not blender:
            parser.error("--projects and local FreeCAD/Blender are required")
        result = build(args.dxf, spec, args.projects, freecad, blender)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
