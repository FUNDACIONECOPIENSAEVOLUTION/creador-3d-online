"""Exportador local de la demo amueblada, desde Blender, con colores base."""
import bpy, struct, base64, json
from pathlib import Path

def export(out):
    raw=bytearray()
    boxes=[]
    graph=bpy.context.evaluated_depsgraph_get()
    objs=sorted((obj for obj in bpy.context.scene.objects if obj.type=="MESH"),key=lambda o:o.name=="C01")
    roof=None
    for obj in objs:
        if obj.name=="C01":roof=len(raw)//24
        ev=obj.evaluated_get(graph)
        mesh=ev.to_mesh()
        try:
            mesh.calc_loop_triangles()
            matrix=ev.matrix_world
            normal=matrix.to_3x3().inverted_safe().transposed()
            coords=[matrix@v.co for v in mesh.vertices]
            lo=[min(p[i] for p in coords) for i in range(3)]
            hi=[max(p[i] for p in coords) for i in range(3)]
            if hi[2]>.10 and lo[2]<1.79 and obj.name!="C01":
                boxes.append([round(v,4) for v in (lo[0],lo[1],hi[0],hi[1])])
            for t in mesh.loop_triangles:
                m=mesh.materials[t.material_index] if mesh.materials else None
                color=m.diffuse_color[:3] if m else (.55,.55,.55)
                rgb=[round(255*max(0,min(1,c))) for c in color]
                n=(normal@t.normal).normalized()
                for v in t.vertices:
                    raw.extend(struct.pack("<3f3h3B3x",*coords[v],*(round(x*32767) for x in n),*rgb))
        finally:
            ev.to_mesh_clear()
    template=Path(__file__).with_name("studio_walk_template.html").read_text(encoding="utf8")
    if roof is None: raise ValueError("Falta C01")
    page=template.replace("__MODEL__",base64.b64encode(raw).decode()).replace("__BOXES__",json.dumps(boxes)).replace("__ROOF__",str(roof))
    from studio_index import optimize
    page=optimize(page,bytes(raw))
    (out/"recorrido.html").write_text(page,encoding="utf8")

if __name__=="__main__":
    export(Path(bpy.data.filepath).parent)
