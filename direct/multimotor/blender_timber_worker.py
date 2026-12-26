"""Opt-in background Blender worker: generate independent timber meshes.
Run in a new factory-startup Blender process; no existing scene is edited.
Completed audit.json is the only success marker. Do not use for construction.
"""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from roof_timber import layout


def meshes():
    return [o for o in bpy.context.scene.objects if o.type == "MESH"]


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def create_member(record, material):
    a, b = (Vector(record[key]) / 1000 for key in ("start_mm", "end_mm"))
    w, d = [v / 2000 for v in record["section_mm"]]
    u = Vector(record["width_axis"]) * w
    v = Vector(record["depth_axis"]) * d
    vertices = [tuple(p + i*u + j*v) for p in (a,b)
                for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    faces = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh = bpy.data.meshes.new(record["id"])
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    if mesh.validate(verbose=False):
        raise RuntimeError("generated mesh needed repair")
    obj = bpy.data.objects.new(record["id"], mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(material)
    obj["ecoblend_member_id"] = record["id"]
    obj["ecoblend_role"] = record["role"]
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        if any(not e.is_manifold for e in bm.edges) or any(f.calc_area() <= 0 for f in bm.faces):
            raise RuntimeError("invalid timber geometry")
        volume = record["length_mm"] * record["section_mm"][0] * record["section_mm"][1] / 1e9
        if abs(bm.calc_volume(signed=True)-volume) > max(1e-8, volume*1e-5):
            raise RuntimeError("timber volume mismatch")
    finally:
        bm.free()


def bounds():
    bpy.context.view_layer.update()
    result = {}
    for o in meshes():
        key = o.get("ecoblend_member_id")
        if not key or key in result:
            raise RuntimeError("missing or duplicate member ID")
        vertices = [o.matrix_world @ v.co for v in o.data.vertices]
        result[key] = [[min(v[i] for v in vertices) for i in range(3)],
                       [max(v[i] for v in vertices) for i in range(3)]]
    return result


def run(source, destination):
    if not bpy.app.background or bpy.data.filepath:
        raise RuntimeError("use Blender background with --factory-startup and no input blend")
    with source.open("rb") as f:
        payload = f.read(2*1024*1024+1)
    if len(payload)>2*1024*1024:
        raise ValueError("input too large")
    plan = layout(json.loads(payload.decode("utf8")))
    if len(plan["members"]) > 2048:
        raise ValueError("member limit exceeded")
    # Exclusive destination, no overwrite or deletion of prior output.
    destination.mkdir(exist_ok=False)
    clear_scene()
    bpy.context.scene.unit_settings.system = "METRIC"
    material = bpy.data.materials.new("Timber preview (not verified material)")
    material.diffuse_color = (.38,.20,.09,1)
    for record in plan["members"]:
        create_member(record, material)
    expected = bounds()
    bpy.ops.wm.save_as_mainfile(filepath=str(destination/"timber.blend"))
    bpy.ops.export_scene.gltf(filepath=str(destination/"timber.glb"), export_format="GLB",
                              export_extras=True)
    bpy.ops.wm.open_mainfile(filepath=str(destination/"timber.blend"), load_ui=False)
    if bounds() != expected:
        raise RuntimeError("BLEND round-trip bounds or identity changed")
    clear_scene()
    bpy.ops.import_scene.gltf(filepath=str(destination/"timber.glb"))
    observed = bounds()
    if expected.keys() != observed.keys():
        raise RuntimeError("GLB round-trip member IDs changed")
    error = max(abs(expected[k][j][i]-observed[k][j][i])
                for k in expected for j in range(2) for i in range(3))
    if error > .001:
        raise RuntimeError(f"GLB round-trip bounds error {error} m exceeds 1 mm")
    with source.open("rb") as f:
        current = f.read(2*1024*1024+1)
    if hashlib.sha256(current).digest() != hashlib.sha256(payload).digest():
        raise RuntimeError("input changed during generation")
    (destination/"plan.json").write_text(json.dumps(plan, indent=2), encoding="utf8")
    (destination/"audit.json").write_text(json.dumps({
        "status":"verified_mesh_roundtrip", "member_count":len(expected),
        "bounds_error_m":error, "source_sha256":hashlib.sha256(payload).hexdigest(),
        "blender_version":bpy.app.version_string, "structural_design_verified":False,
        "placement":"local_only"
    },indent=2),encoding="utf8")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--")+1:]
    if len(args)!=2:
        raise ValueError("expected spec.json and a new output directory")
    run(Path(args[0]).resolve(),Path(args[1]).resolve())
