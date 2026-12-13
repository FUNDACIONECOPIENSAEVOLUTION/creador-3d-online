"""Local FreeCAD adapter for explicitly dimensioned rectangular components.
Requires ECO_FACTORY_OUT (empty directory), ECO_HOUSE_SPEC (local TSV),
and ECO_HOUSE_VALIDATOR (compiled trusted Rust eco_house_spec executable).
Conceptual geometry only, not certified construction design."""
import os, subprocess, json, csv
from pathlib import Path
import FreeCAD as App
import Part
out=Path(os.environ["ECO_FACTORY_OUT"])
src=Path(os.environ["ECO_HOUSE_SPEC"])
validator=Path(os.environ["ECO_HOUSE_VALIDATOR"])
if not out.is_dir() or any(out.iterdir()):
    raise RuntimeError("Output directory must be new and empty")
if not src.is_file() or src.stat().st_size>1000000 or not validator.is_file():
    raise ValueError("Missing or oversized source, or missing validator")
raw=src.read_bytes()
r=subprocess.run([str(validator)],input=raw,capture_output=True,timeout=30)
if r.returncode:
    raise ValueError(r.stderr.decode("utf8",errors="replace"))
rows=[s.split("\t") for s in r.stdout.decode("utf8").splitlines()]
doc=App.newDocument("EcoHouse")
boxes={}
for row in rows:
    if row[0]=="BOX":
        boxes[row[1]]=(list(map(int,row[2:])),[])
for row in rows:
    if row[0]=="OPEN":
        boxes[row[2]][1].append(list(map(int,row[3:])))
def solid(v):
    return Part.makeBox(*v[3:],App.Vector(*v[:3]))
components=[]
for ident,(v,openings) in boxes.items():
    def native_box(name, dims):
        obj=doc.addObject("Part::Box",name)
        obj.Length,obj.Width,obj.Height=dims[3:]
        obj.Placement.Base=App.Vector(*dims[:3])
        return obj
    obj=native_box(ident if not openings else ident+"_Base",v)
    for i,o in enumerate(openings):
        tool=native_box(ident+"_Opening_"+str(i+1),o)
        cut=doc.addObject("Part::Cut",ident if i==len(openings)-1 else ident+"_Cut_"+str(i+1))
        cut.Base=obj
        cut.Tool=tool
        if obj.ViewObject: obj.ViewObject.Visibility=False
        if tool.ViewObject: tool.ViewObject.Visibility=False
        obj=cut
    doc.recompute()
    if obj.Name!=ident or obj.Shape.isNull() or not obj.Shape.isValid() or obj.Shape.Volume<=0:
        raise ValueError("Invalid or renamed component: "+ident)
    components.append(obj)
doc.recompute()
doc.saveAs(str(out/"demo.FCStd"))
Part.export(components,str(out/"demo.step"))
(out/"source_mm.tsv").write_bytes(raw)
with (out/"quantities.csv").open("x",encoding="utf8",newline="") as f:
    writer=csv.writer(f)
    writer.writerow(["component_id","solid_volume_m3","total_surface_m2"])
    for obj in components:
        writer.writerow([obj.Name,format(obj.Shape.Volume/1e9,".9f"),format(obj.Shape.Area/1e6,".6f")])
meshes=[]
with (out/"cad_mm.tsv").open("x",encoding="utf8",newline="") as f:
    writer=csv.writer(f,delimiter="\t",lineterminator="\n")
    for obj in components:
        b=obj.Shape.BoundBox
        writer.writerow([obj.Name,b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax])
        vertices,faces=obj.Shape.tessellate(0.5)
        meshes.append({"id":obj.Name,"vertices_mm":[list(v) for v in vertices],"faces":[list(t) for t in faces]})
(out/"cad_meshes.json").write_text(json.dumps({"units":"mm","fixture":"explicit_schedule_unverified","meshes":meshes},allow_nan=False),encoding="utf8")
