"""Read-only Blender asset audit for all studio modules. Run inside Blender."""
import bpy, json, sys, pathlib
def audit():
    rows=[]
    for obj in bpy.context.scene.objects:
        if obj.type!="MESH": continue
        mesh=obj.data
        mesh.calc_loop_triangles()
        edges={}
        for p in mesh.polygons:
            for e in p.edge_keys:
                k=tuple(sorted(e));edges[k]=edges.get(k,0)+1
        rows.append(dict(name=obj.name,vertices=len(mesh.vertices),triangles=len(mesh.loop_triangles),
            dimensions=list(obj.dimensions),boundary_edges=sum(v==1 for v in edges.values()),
            nonmanifold_edges=sum(v>2 for v in edges.values()),uv_layers=len(mesh.uv_layers),
            materials=[m.name if m else None for m in mesh.materials],
            armatures=[m.object.name for m in obj.modifiers if m.type=="ARMATURE" and m.object]))
    return dict(blender=bpy.app.version_string,unit_system=bpy.context.scene.unit_settings.system,
        unit_scale=bpy.context.scene.unit_settings.scale_length,meshes=rows,
        triangles=sum(r["triangles"] for r in rows),actions=[a.name for a in bpy.data.actions],
        missing_images=[i.name for i in bpy.data.images if i.source=="FILE" and not i.packed_file and not pathlib.Path(bpy.path.abspath(i.filepath)).is_file()])
def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    if args==["--self-test"]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.mesh.primitive_cube_add()
        r=audit()
        assert r["triangles"]==12 and r["meshes"][0]["boundary_edges"]==0
        print("ECOBLEND_QA_OK");return
    if len(args)!=1:raise ValueError("Specify new report JSON path")
    with open(args[0],"x",encoding="utf-8") as f:json.dump(audit(),f,indent=2)
if __name__=="__main__":main()
