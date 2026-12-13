"""Blender background adapter; imports only CAD-produced mesh data."""
import os,json,csv,math
from pathlib import Path
import bpy
out=Path(os.environ["ECO_FACTORY_OUT"])
data=json.loads((out/"cad_meshes.json").read_text(encoding="utf8"))
if data["units"]!="mm" or data["fixture"] not in ("synthetic_not_for_construction","explicit_schedule_unverified"):
    raise ValueError("Unexpected fixture")
for name in ("demo.blend","demo.glb","visual_m.tsv"):
    if (out/name).exists():raise FileExistsError(name)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system="METRIC"
scene.unit_settings.scale_length=1
seen=set()
with (out/"visual_m.tsv").open("x",encoding="utf8",newline="") as f:
    writer=csv.writer(f,delimiter="\t",lineterminator="\n")
    for item in data["meshes"]:
        ident=item["id"]
        if ident in seen:raise ValueError("Duplicate ID")
        seen.add(ident)
        pts=[tuple(float(x)/1000 for x in v) for v in item["vertices_mm"]]
        if not pts or any(not math.isfinite(x) for v in pts for x in v):raise ValueError("Invalid vertex")
        mesh=bpy.data.meshes.new(ident)
        mesh.from_pydata(pts,[],item["faces"])
        if mesh.validate():raise ValueError("Invalid mesh topology")
        mesh.update()
        obj=bpy.data.objects.new(ident,mesh)
        scene.collection.objects.link(obj)
        obj["eco_cad_id"]=ident
        mat=bpy.data.materials.new(ident+"_finish")
        mat.use_nodes=True
        bsdf=mat.node_tree.nodes.get("Principled BSDF")
        color=(0.32,0.24,0.16,1) if ident=="Floor" else (0.78,0.75,0.69,1)
        bsdf.inputs["Base Color"].default_value=color
        bsdf.inputs["Roughness"].default_value=0.65
        obj.data.materials.append(mat)
        bpy.context.view_layer.update()
        coords=[obj.matrix_world@v.co for v in mesh.vertices]
        writer.writerow([ident,*[min(p[i] for p in coords) for i in range(3)],*[max(p[i] for p in coords) for i in range(3)]])
bpy.ops.wm.save_as_mainfile(filepath=str(out/"demo.blend"))
bpy.ops.export_scene.gltf(filepath=str(out/"demo.glb"),export_format="GLB",export_extras=True)
