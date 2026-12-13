"""FreeCAD macro adapter: synthetic fixture only, dimensions in mm.
Run with ECO_FACTORY_OUT pointing to an existing empty project directory."""
import os, json, csv
from pathlib import Path
import FreeCAD as App
import Part
out=Path(os.environ["ECO_FACTORY_OUT"])
if not out.is_dir() or any(out.iterdir()):
    raise RuntimeError("Use a new empty output directory")
doc=App.newDocument("EcoFactoryDemo")
components=[]
def box(ident, x,y,z,w,d,h, openings=()):
    obj=doc.addObject("Part::Feature",ident)
    shape=Part.makeBox(w,d,h,App.Vector(x,y,z))
    for o in openings:
        shape=shape.cut(Part.makeBox(o[3],o[4],o[5],App.Vector(*o[:3])))
    if shape.isNull() or not shape.isValid():
        raise RuntimeError("Invalid CAD geometry: "+ident)
    obj.Shape=shape
    components.append(obj)
box("Floor",0,0,-150,8000,6000,150)
box("WallFront",0,0,0,8000,200,2600,[(1000,-1,0,900,202,2100),(4000,-1,900,1500,202,1100)])
box("WallBack",0,5800,0,8000,200,2600,[(3000,5799,900,1500,202,1100)])
box("WallLeft",0,200,0,200,5600,2600)
box("WallRight",7800,200,0,200,5600,2600)
box("Partition",3900,200,0,100,5600,2600,[(3899,1500,0,102,900,2100)])
box("Roof",0,0,2600,8000,6000,150)
doc.recompute()
doc.saveAs(str(out/"demo.FCStd"))
Part.export(components,str(out/"demo.step"))
meshes=[]
with (out/"cad_mm.tsv").open("x",encoding="utf8",newline="") as f:
    writer=csv.writer(f,delimiter="\t",lineterminator="\n")
    for obj in components:
        b=obj.Shape.BoundBox
        writer.writerow([obj.Name,b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax])
        vertices,faces=obj.Shape.tessellate(0.5)
        meshes.append({"id":obj.Name,"vertices_mm":[list(v) for v in vertices],"faces":[list(t) for t in faces]})
(out/"cad_meshes.json").write_text(json.dumps({"units":"mm","fixture":"synthetic_not_for_construction","meshes":meshes},allow_nan=False),encoding="utf8")
