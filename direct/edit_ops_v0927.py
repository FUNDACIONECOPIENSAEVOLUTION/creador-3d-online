"""Blender worker for locally authorized JSON plans. No arbitrary code operations."""
import bpy, json, math, pathlib, sys
def vector(v,n,lo,hi):
    if not isinstance(v,list) or len(v)!=n or any(type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi for x in v): raise ValueError("Invalid vector")
    return v
def main():
    src,plan,out=map(pathlib.Path,sys.argv[sys.argv.index("--")+1:])
    if out.exists(): raise ValueError("Output must be new")
    if plan.stat().st_size>32768: raise ValueError("Plan too large")
    d=json.loads(plan.read_text())
    if d.get("units")!="m" or not isinstance(d.get("operations"),list) or not 1<=len(d["operations"])<=32: raise ValueError("Invalid plan")
    bpy.ops.wm.open_mainfile(filepath=str(src))
    for op in d["operations"]:
        kind=op["op"]; name=op["object"]
        if not isinstance(name,str) or not 1<=len(name)<=63: raise ValueError("Invalid name")
        obj=bpy.data.objects.get(name)
        if kind=="add":
            if obj: raise ValueError("Object exists")
            pos=vector(op["location"],3,-10000,10000)
            size=vector(op["dimensions"],3,0.001,10000)
            shape=op["shape"]
            if shape=="cube": bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
            elif shape=="sphere": bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=pos)
            elif shape=="cylinder": bpy.ops.mesh.primitive_cylinder_add(vertices=32,location=pos)
            else: raise ValueError("Unsupported shape")
            obj=bpy.context.object;obj.name=name;obj.dimensions=size
        else:
            if not obj or obj.type!="MESH": raise ValueError("Mesh not found: "+name)
            if kind=="material":
                color=vector(op["rgba"],4,0,1)
                m=bpy.data.materials.new(name+" edit");m.use_nodes=True;m.diffuse_color=color
                bs=m.node_tree.nodes.get("Principled BSDF")
                bs.inputs["Base Color"].default_value=color;bs.inputs["Alpha"].default_value=color[3]
                if color[3]<1 and hasattr(m,"blend_method"): m.blend_method="BLEND"
                obj.data=obj.data.copy();obj.data.materials.clear();obj.data.materials.append(m)
            elif kind=="transform":
                if "location" in op: obj.location=vector(op["location"],3,-10000,10000)
                if "rotation_deg" in op: obj.rotation_euler=[math.radians(x) for x in vector(op["rotation_deg"],3,-360,360)]
                if "dimensions" in op: obj.dimensions=vector(op["dimensions"],3,0.001,10000)
            else: raise ValueError("Unsupported operation")
        bpy.context.view_layer.update()
    out.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"demo.blend"))
    bpy.ops.export_scene.gltf(filepath=str(out/"demo.glb"),export_format="GLB")
    (out/"geometry.json").write_text(json.dumps([{"name":o.name,"dimensions_m":list(o.dimensions),"location_m":list(o.location)} for o in bpy.context.scene.objects if o.type=="MESH"],indent=2))
if __name__=="__main__": main()
