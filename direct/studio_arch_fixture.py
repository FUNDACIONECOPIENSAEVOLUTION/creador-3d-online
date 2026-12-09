"""Synthetic architectural fixture, not a surveyed property or structural design."""
import bpy, sys, pathlib, json
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from studio_mesh_audit import audit
def main():
    args=sys.argv[sys.argv.index("--")+1:]
    if len(args)!=1: raise ValueError("New output directory required")
    out=pathlib.Path(args[0]).expanduser().resolve()
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    def mat(name,color):
        m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);return m
    wall=mat("Plaster",(.8,.76,.67)); floor=mat("Floor",(.4,.35,.3)); roof=mat("Roof",(.22,.25,.28))
    def box(id,center,size,material):
        bpy.ops.mesh.primitive_cube_add(size=1,location=center)
        o=bpy.context.object;o.name=id;o.dimensions=size
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        o.data.materials.append(material);o["surface_id"]=id
    box("FLOOR-01",(0,0,-.1),(6,4,.2),floor)
    box("WALL-BACK",(0,1.9,1.4),(6,.2,2.8),wall)
    for side,x in [("L",-2.9),("R",2.9)]:box("WALL-"+side,(x,0,1.4),(.2,3.6,2.8),wall)
    # Front: 1 m door centered, 1.2 m window to right.
    for id,x,w in [("A",-1.75,2.5),("B",.95,.9),("C",2.8,.4)]:
        box("FRONT-"+id,(x,-1.9,1.4),(w,.2,2.8),wall)
    box("DOOR-LINTEL",(0,-1.9,2.45),(1,.2,.7),wall)
    box("WINDOW-SILL",(2,-1.9,.5),(1.2,.2,1),wall)
    box("WINDOW-LINTEL",(2,-1.9,2.5),(1.2,.2,.6),wall)
    box("ROOF-01",(0,0,2.9),(6.2,4.2,.2),roof)
    report=audit()
    assert all(x["boundary_edges"]==0 and x["nonmanifold_edges"]==0 for x in report["meshes"])
    report["fixture"]="synthetic; dimensions assumed; not structural"
    (out/"audit.json").write_text(json.dumps(report,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"architecture.blend"))
    bpy.ops.export_scene.gltf(filepath=str(out/"architecture.glb"),export_format="GLB",export_extras=True)
    assert (out/"architecture.glb").read_bytes()[:4]==b"glTF"
    print("ECOBLEND_ARCH_FIXTURE_OK",out)
if __name__=="__main__":main()
