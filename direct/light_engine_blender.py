"""Blender reference and geometry verification for EcoBlend's local pilot."""
import bpy
from mathutils import Vector
import json, math, pathlib, sys

root=pathlib.Path.cwd()
pieces=json.loads((root/"pieces.json").read_text())
mode=sys.argv[sys.argv.index("--")+1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system="METRIC"

if mode in ("build","render"):
    for name,p in pieces.items():
        bpy.ops.mesh.primitive_cube_add(size=1,location=[a+b/2 for a,b in zip(p["xyz"],p["size"])])
        obj=bpy.context.object
        obj.name=name
        obj.dimensions=p["size"]
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        mat=bpy.data.materials.new(name)
        mat.use_nodes=True
        bsdf=mat.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value=(*p["color"],1)
        bsdf.inputs["Roughness"].default_value=.75
        obj.data.materials.append(mat)
    if mode=="build":
        bpy.ops.wm.save_as_mainfile(filepath=str(root/"demo.blend"))
        bpy.ops.export_scene.gltf(filepath=str(root/"demo.glb"),export_format="GLB")
    else:
        spec=json.loads((root/"surface_inventory.json").read_text())["spec"]
        w,d,h=[spec[k] for k in ("width","depth","height")]
        bpy.ops.mesh.primitive_plane_add(size=100,location=(w/2,d/2,-spec["wall"]-.001))
        mat=bpy.data.materials.new("Ground")
        mat.diffuse_color=(.17,.24,.12,1)
        bpy.context.object.data.materials.append(mat)
        bpy.ops.object.camera_add(location=(w*1.45,-max(w,d)*1.25,h*1.65))
        cam=bpy.context.object; cam.rotation_euler=(Vector((w/2,d/2,h/2))-cam.location).to_track_quat("-Z","Y").to_euler()
        cam.data.angle=math.radians(43);scene.camera=cam
        world=bpy.data.worlds.new("Day");world.use_nodes=True;scene.world=world
        world.node_tree.nodes["Background"].inputs[0].default_value=(.6,.7,.9,1)
        world.node_tree.nodes["Background"].inputs[1].default_value=.6
        bpy.ops.object.light_add(type="SUN",location=(-4,-5,9))
        sun=bpy.context.object;sun.rotation_euler=Vector((.5,.7,-.65)).to_track_quat("-Z","Y").to_euler();sun.data.energy=2
        scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=16;scene.cycles.use_denoising=False
        scene.render.threads_mode="FIXED";scene.render.threads=2
        scene.render.resolution_x=640;scene.render.resolution_y=360;scene.render.resolution_percentage=100
        scene.render.image_settings.file_format="PNG";scene.render.filepath=str(root/"preview.png")
        bpy.ops.render.render(write_still=True)
elif mode=="verify":
    bpy.ops.import_scene.gltf(filepath=str(root/"demo.glb"))
    objs={obj.name:obj for obj in scene.objects if obj.type=="MESH"}
    if set(objs)!=set(pieces): raise RuntimeError("Importacion: piezas diferentes")
    for name,obj in objs.items():
        p=pieces[name];pts=[obj.matrix_world @ v.co for v in obj.data.vertices]
        lo=[min(v[i] for v in pts) for i in range(3)];hi=[max(v[i] for v in pts) for i in range(3)]
        for a,b in zip(lo+hi,p["xyz"]+[x+s for x,s in zip(p["xyz"],p["size"])]):
            if not math.isclose(a,b,rel_tol=1e-6,abs_tol=3e-5):
                raise RuntimeError("Coordenadas distintas: "+name+" "+str((a,b)))
    print("ECOBLEND_IMPORT_OK",len(objs))
else:
    raise ValueError("Modo invalido")
