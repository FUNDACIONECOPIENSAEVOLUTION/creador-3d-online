"""Read-only Blender asset audit for all studio modules. Run inside Blender."""
import bpy, json, sys, pathlib, math
from mathutils import Vector
def audit():
    rows=[]
    depsgraph=bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if obj.type!="MESH": continue
        mesh=obj.data
        mesh.calc_loop_triangles()
        edges={}
        for p in mesh.polygons:
            for e in p.edge_keys:
                k=tuple(sorted(e));edges[k]=edges.get(k,0)+1
        # Audit the actual modifier result separately from the editable base mesh.
        # Only one temporary evaluated mesh at a time; never apply modifiers.
        evaluated=obj.evaluated_get(depsgraph)
        result=evaluated.to_mesh()
        if result is None: raise RuntimeError("Evaluated mesh unavailable: "+obj.name)
        try:
            result.calc_loop_triangles()
            minimum=[math.inf]*3
            maximum=[-math.inf]*3
            for vertex in result.vertices:
                point=evaluated.matrix_world @ vertex.co
                if not all(math.isfinite(x) for x in point): raise ValueError("Non-finite vertex: "+obj.name)
                for i in range(3):
                    minimum[i]=min(minimum[i],point[i])
                    maximum[i]=max(maximum[i],point[i])
            evaluated_info=dict(vertices=len(result.vertices),triangles=len(result.loop_triangles),
                world_bounds=dict(min=minimum,max=maximum) if len(result.vertices) else None)
        finally:
            evaluated.to_mesh_clear()
        rows.append(dict(evaluated=evaluated_info,name=obj.name,vertices=len(mesh.vertices),triangles=len(mesh.loop_triangles),
            dimensions=list(obj.dimensions),boundary_edges=sum(v==1 for v in edges.values()),
            nonmanifold_edges=sum(v>2 for v in edges.values()),uv_layers=len(mesh.uv_layers),
            materials=[m.name if m else None for m in mesh.materials],
            armatures=[m.object.name for m in obj.modifiers if m.type=="ARMATURE" and m.object]))
    return dict(blender=bpy.app.version_string,unit_system=bpy.context.scene.unit_settings.system,
        unit_scale=bpy.context.scene.unit_settings.scale_length,meshes=rows,
        triangles=sum(r["triangles"] for r in rows),evaluated_triangles=sum(r["evaluated"]["triangles"] for r in rows),actions=[a.name for a in bpy.data.actions],
        missing_images=[i.name for i in bpy.data.images if i.source=="FILE" and not i.packed_file and not pathlib.Path(bpy.path.abspath(i.filepath)).is_file()])
def main():
    args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    if args==["--self-test"]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.mesh.primitive_cube_add()
        r=audit()
        assert r["triangles"]==12 and r["meshes"][0]["boundary_edges"]==0
        cube=bpy.context.object
        cube.location=(3,0,0)
        modifier=cube.modifiers.new("Audit array","ARRAY")
        modifier.count=2
        bpy.context.view_layer.update()
        r=audit()
        assert r["triangles"]==12 and r["evaluated_triangles"]==24
        bounds=r["meshes"][0]["evaluated"]["world_bounds"]
        assert abs(bounds["min"][0]-2)<1e-5 and abs(bounds["max"][0]-6)<1e-5
        assert len(cube.data.vertices)==8 and len(cube.modifiers)==1
        print("ECOBLEND_QA_OK");return
    if len(args)!=1:raise ValueError("Specify new report JSON path")
    with open(args[0],"x",encoding="utf-8") as f:json.dump(audit(),f,indent=2)
if __name__=="__main__":main()
