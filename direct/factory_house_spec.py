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
    shape=solid(v)
    for o in openings:
        shape=shape.cut(solid(o))
    if shape.isNull() or not shape.isValid() or shape.Volume<=0:
        raise ValueError("Invalid component: "+ident)
    obj=doc.addObject("Part::Feature",ident)
    obj.Shape=shape
    components.append(obj)
doc.recompute()
doc.saveAs(str(out/"demo.FCStd"))
Part.export(components,str(out/"demo.step"))
(out/"source_mm.tsv").write_bytes(raw)
meshes=[]
with (out/"cad_mm.tsv").open("x",encoding="utf8",newline="") as f:
    writer=csv.writer(f,delimiter="\t",lineterminator="\n")
    for obj in components:
        b=obj.Shape.BoundBox
        writer.writerow([obj.Name,b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax])
        vertices,faces=obj.Shape.tessellate(0.5)
        meshes.append({"id":obj.Name,"vertices_mm":[list(v) for v in vertices],"faces":[list(t) for t in faces]})
(out/"cad_meshes.json").write_text(json.dumps({"units":"mm","fixture":"explicit_schedule_unverified","meshes":meshes},allow_nan=False),encoding="utf8")
