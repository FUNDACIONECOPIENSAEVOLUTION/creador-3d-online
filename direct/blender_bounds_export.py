"""Run in Blender; export CAD-linked mesh bounding boxes in metres.
CAD IDs must be explicitly assigned by importer; excludes decoration.
Assumes CAD-aligned world axes. Does not modify the scene."""
import csv
import math
import re
from pathlib import Path

def export_bounds(scene, destination):
    from mathutils import Vector
    import bpy
    if scene.unit_settings.system!="METRIC":
        raise ValueError("Metric scene required")
    scale=scene.unit_settings.scale_length
    if not math.isfinite(scale) or scale<=0:
        raise ValueError("Invalid unit scale")
    rows=[];seen=set()
    depsgraph=bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        ident=obj.get("eco_cad_id")
        if ident is None:
            continue
        if obj.type!="MESH" or not isinstance(ident,str) or not re.fullmatch(r"[A-Za-z0-9_]+",ident) or ident in seen:
            raise ValueError("Invalid or duplicate CAD component")
        evaluated=obj.evaluated_get(depsgraph)
        mesh=evaluated.to_mesh()
        try:
            if not mesh or not mesh.vertices:
                raise ValueError("Empty CAD mesh")
            pts=[evaluated.matrix_world @ v.co for v in mesh.vertices]
            vals=[min(p[i] for p in pts)*scale for i in range(3)]+[max(p[i] for p in pts)*scale for i in range(3)]
            if not all(math.isfinite(x) for x in vals):
                raise ValueError("Nonfinite bounds")
            rows.append([ident,*vals]);seen.add(ident)
        finally:
            evaluated.to_mesh_clear()
    if not rows:
        raise ValueError("No CAD-linked meshes")
    with Path(destination).open("x",encoding="utf-8",newline="") as f:
        csv.writer(f,delimiter="\t",lineterminator="\n").writerows(rows)
    return len(rows)
