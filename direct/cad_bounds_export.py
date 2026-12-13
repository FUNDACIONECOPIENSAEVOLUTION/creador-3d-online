"""Run inside FreeCAD. Export selected document shape IDs and world bounds in mm.
Use only on a reviewed document; does not modify the CAD source."""
import csv
import math
import re
from pathlib import Path

def export_bounds(doc, destination):
    rows=[]
    seen=set()
    for obj in doc.Objects:
        if not hasattr(obj, "Shape") or obj.Shape.isNull():
            continue
        if obj.TypeId.startswith("PartDesign::") and obj.TypeId!="PartDesign::Body":
            continue
        if not getattr(obj,"ViewObject",None) or not obj.ViewObject.Visibility:
            continue
        if getattr(obj,"TypeId","")=="App::Link":
            raise ValueError("Links require explicit transform handling")
        ident=obj.Name
        if not re.fullmatch(r"[A-Za-z0-9_]+",ident) or ident in seen:
            raise ValueError("Invalid component identifier")
        shape=obj.Shape.copy()
        if hasattr(obj,"getGlobalPlacement"):
            shape.Placement=obj.getGlobalPlacement().multiply(obj.Placement.inverse()).multiply(shape.Placement)
        b=shape.BoundBox
        vals=[b.XMin,b.YMin,b.ZMin,b.XMax,b.YMax,b.ZMax]
        if not all(math.isfinite(x) for x in vals):
            raise ValueError("Nonfinite bounds")
        rows.append([ident,*vals]);seen.add(ident)
    if not rows:
        raise ValueError("No visible shapes")
    with Path(destination).open("x",encoding="utf-8",newline="") as f:
        csv.writer(f,delimiter="\t",lineterminator="\n").writerows(rows)
    return len(rows)
