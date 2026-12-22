"""Private architectural massing from reviewed or provisional polygon traces.
No dimension is certified; structural design, foundation and fabrication are excluded.
Input JSON is data only. Original plans and outputs stay outside the repository.
"""
import argparse
import collections
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

CATEGORIES = {"floor_reference", "wall_candidate", "column_footprint", "roof_reference"}
def validate(data):
    if data.get("status") != "conceptual_not_for_construction" or data.get("units") != "m":
        raise ValueError("Explicit conceptual status and metre units required")
    if not re.fullmatch(r"[a-f0-9]{64}", data.get("source_sha256", "")):
        raise ValueError("Missing source fingerprint")
    if not isinstance(data.get("limitations"), list) or not data["limitations"]:
        raise ValueError("Missing limitations")
    parts = data.get("parts", [])
    if not 1 <= len(parts) <= 1000:
        raise ValueError("Invalid part count")
    ids = set()
    for p in parts:
        name = p.get("id", "")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name) or name in ids:
            raise ValueError("Duplicate or invalid ID")
        ids.add(name)
        if p.get("category") not in CATEGORIES or not isinstance(p.get("source"), str):
            raise ValueError("Unknown category or missing source")
        z,h=p["z_m"],p["height_m"]
        if any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>200 for v in (z,h)) or h<0 or h>12:
            raise ValueError("Invalid elevation/height")
        if p["category"]!="wall_candidate" and h!=0:
            raise ValueError("Only candidate walls may be extruded; no structural sizing")
        if p["category"]=="wall_candidate" and h<=0:
            raise ValueError("Wall preview height required")
        pts=p["polygon_xy_m"]
        if not 3<=len(pts)<=2000:
            raise ValueError("Invalid polygon size")
        for pt in pts:
            if len(pt)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>200 for v in pt):
                raise ValueError("Invalid coordinates")
        if len(set(map(tuple,pts)))!=len(pts):
            raise ValueError("Repeated polygon point")
        area=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pts,pts[1:]+pts[:1]))/2)
        if area<1e-5:
            raise ValueError("Degenerate polygon")
    return parts

CAD = r'''import FreeCAD as App, Part, pathlib, json
root=pathlib.Path(__file__).resolve().parent
data=json.loads((root/'architecture.json').read_text(encoding='utf-8'))
doc=App.newDocument("ArchitectureConcept")
groups={}; meshes=[]
for p in data["parts"]:
    cat=p["category"]; g=groups.get(cat)
    if g is None:
        g=doc.addObject("App::DocumentObjectGroup","Group_"+cat);g.Label=cat;groups[cat]=g
    pts=[App.Vector(x*1000,y*1000,p["z_m"]*1000) for x,y in p["polygon_xy_m"]]
    face=Part.Face(Part.makePolygon(pts+[pts[0]]))
    if face.isNull() or not face.isValid() or face.Area<=0:raise RuntimeError("Invalid face "+p["id"])
    shape=face.extrude(App.Vector(0,0,p["height_m"]*1000)) if p["height_m"] else face
    if not shape.isValid() or (p["height_m"] and (len(shape.Solids)!=1 or shape.Volume<=0)):raise RuntimeError("Invalid solid "+p["id"])
    obj=doc.addObject("Part::Feature",p["id"]);obj.Label=p["id"];obj.Shape=shape;g.addObject(obj)
    for name,value in [("SourceTrace",p["source"]),("ReviewStatus","CONCEPT - NOT FOR CONSTRUCTION"),("Category",cat)]:
        obj.addProperty("App::PropertyString",name,"Traceability");setattr(obj,name,value)
    vertices,triangles=shape.tessellate(.5)
    if not vertices or not triangles:raise RuntimeError("Empty tessellation "+p["id"])
    meshes.append({"id":p["id"],"category":cat,"vertices":[[v.x/1000,v.y/1000,v.z/1000] for v in vertices],"faces":[list(f) for f in triangles]})
meta=doc.addObject("App::FeaturePython","ReviewMetadata")
for name,value in [("SourceSHA256",data["source_sha256"]),("Limitations",json.dumps(data["limitations"],ensure_ascii=False)),("ReviewStatus",data["status"])]:
    meta.addProperty("App::PropertyString",name,"Traceability");setattr(meta,name,value)
doc.recompute();doc.saveAs(str(root/"demo.FCStd"));App.closeDocument(doc.Name)
doc=App.openDocument(str(root/"demo.FCStd"))
obs=[o for o in doc.Objects if hasattr(o,"SourceTrace")]
if len(obs)!=len(meshes) or any(o.Shape.isNull() or not o.Shape.isValid() for o in obs):raise RuntimeError("CAD reopen error")
solid_count=sum(len(o.Shape.Solids) for o in obs)
(root/"mesh_data.json").write_text(json.dumps(meshes),encoding="utf-8")
(root/"cad_proof.json").write_text(json.dumps({"reopened":True,"objects":len(obs),"solids":solid_count,"units":"mm"}),encoding="utf-8")
App.closeDocument(doc.Name)
'''

BLENDER = r'''import bpy, pathlib, json, math
from mathutils import Vector
root=pathlib.Path(__file__).resolve().parent
data=json.loads((root/"architecture.json").read_text(encoding="utf-8")); meshes=json.loads((root/"mesh_data.json").read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene;scene.unit_settings.system="METRIC";scene["review_status"]=data["status"];scene["source_sha256"]=data["source_sha256"]
colors={"wall_candidate":(.56,.29,.17,1),"floor_reference":(.66,.37,.25,1),"column_footprint":(.23,.16,.09,1),"roof_reference":(.28,.34,.37,1)}
mats={}
for cat,c in colors.items():
    m=bpy.data.materials.new(cat);m.diffuse_color=c;m.use_nodes=True
    m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=c
    m.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.83;mats[cat]=m
collection={}
for p in meshes:
    cat=p["category"]
    if cat not in collection:
        g=bpy.data.collections.new(cat);scene.collection.children.link(g);collection[cat]=g
    mesh=bpy.data.meshes.new(p["id"]);mesh.from_pydata(p["vertices"],[],p["faces"]);mesh.update()
    o=bpy.data.objects.new(p["id"],mesh);collection[cat].objects.link(o);mesh.materials.append(mats[cat]);o["review_status"]=data["status"];o["category"]=cat
bpy.ops.wm.save_as_mainfile(filepath=str(root/"demo.blend"))
bpy.ops.export_scene.gltf(filepath=str(root/"demo.glb"),export_format="GLB",export_extras=True)
pts=[Vector(v) for p in meshes for v in p["vertices"]]
lo=Vector(tuple(min(v[i] for v in pts) for i in range(3)));hi=Vector(tuple(max(v[i] for v in pts) for i in range(3)));center=(lo+hi)/2;span=max(hi-lo)
# Render a low-cost technical isometric preview; saved BLEND/GLB contain geometry only.
bpy.ops.object.camera_add(location=center+Vector((1.25,-1.55,1.50))*span)
camera=bpy.context.object;camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler();camera.data.type="ORTHO";camera.data.ortho_scale=span*1.45;scene.camera=camera
scene.world=bpy.data.worlds.new("Preview");scene.world.use_nodes=True;scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.76,.83,.9,1);scene.world.node_tree.nodes["Background"].inputs[1].default_value=.65
bpy.ops.object.light_add(type="SUN",location=(0,0,10));sun=bpy.context.object;sun.rotation_euler=(.5,-.4,-.5);sun.data.energy=2.1
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=12;scene.cycles.use_denoising=False;scene.render.threads_mode="FIXED";scene.render.threads=2
scene.render.resolution_x=1000;scene.render.resolution_y=780;scene.render.resolution_percentage=100;scene.render.image_settings.file_format="PNG";scene.render.filepath=str(root/"preview.png")
bpy.ops.render.render(write_still=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(root/"demo.glb"))
objs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
if set(objs)!=set(p["id"] for p in meshes):raise RuntimeError("GLB objects mismatch")
# Check every part against FreeCAD mesh extents, not just the overall box.
for p in meshes:
    a=[Vector(v) for v in p["vertices"]];b=[objs[p["id"]].matrix_world@v.co for v in objs[p["id"]].data.vertices]
    for i in range(3):
        if abs(min(v[i] for v in a)-min(v[i] for v in b))>1e-4 or abs(max(v[i] for v in a)-max(v[i] for v in b))>1e-4:raise RuntimeError("GLB bounds mismatch "+p["id"])
(root/"visual_proof.json").write_text(json.dumps({"reimport_verified":True,"objects":len(objs),"units":"m","bounds_m":[list(lo),list(hi)]}),encoding="utf-8")
'''

def run(input_file,out,blender,freecad):
    data=json.loads(input_file.read_text(encoding="utf-8"));parts=validate(data)
    if out.exists():raise FileExistsError("Refusing to replace project")
    out.parent.mkdir(parents=True,exist_ok=True)
    staging=Path(tempfile.mkdtemp(prefix=".architecture-",dir=out.parent))
    (staging/"architecture.json").write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding="utf-8")
    (staging/"build_cad.py").write_text(CAD,encoding="utf-8")
    (staging/"build_blender.py").write_text(BLENDER,encoding="utf-8")
    for name,cmd in (("cad",[str(freecad),str(staging/"build_cad.py")]),("blender",[str(blender),"--background","--factory-startup","--disable-autoexec","--threads","2","--python-exit-code","1","--python",str(staging/"build_blender.py")])):
        with (staging/(name+".log")).open("wb") as log:
            subprocess.run(cmd,cwd=staging,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=300,check=True)
    c=json.loads((staging/"cad_proof.json").read_text());v=json.loads((staging/"visual_proof.json").read_text())
    if c["objects"]!=len(parts) or c["solids"]!=sum(p["height_m"]>0 for p in parts) or v["objects"]!=len(parts) or not c["reopened"] or not v["reimport_verified"]:raise RuntimeError("Verification mismatch")
    if not all((staging/f).stat().st_size>0 for f in ("demo.FCStd","demo.blend","demo.glb","preview.png")):raise RuntimeError("Missing export")
    report={"status":data["status"],"source_sha256":data["source_sha256"],"categories":dict(collections.Counter(p["category"] for p in parts)),"cad":c,"visual":v,"limitations":data["limitations"]}
    (staging/"audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    (staging/"studio_project.json").write_text(json.dumps({"name":data.get("name","Architectural concept"),"state":"active"}),encoding="utf-8")
    staging.rename(out);return report

class Tests(unittest.TestCase):
    def fixture(self):
        return {"status":"conceptual_not_for_construction","units":"m","source_sha256":"a"*64,"limitations":["preview"],"parts":[{"id":"wall_a","source":"fixture","category":"wall_candidate","z_m":0,"height_m":2,"polygon_xy_m":[[0,0],[1,0],[1,.2],[0,.2]]}]}
    def test_valid(self):self.assertEqual(len(validate(self.fixture())),1)
    def test_no_foundation(self):
        d=self.fixture();d["parts"][0]["category"]="foundation"
        with self.assertRaises(ValueError):validate(d)
    def test_no_floor_sizing(self):
        d=self.fixture();d["parts"][0]["category"]="floor_reference"
        with self.assertRaises(ValueError):validate(d)
    def test_no_duplicate(self):
        d=self.fixture();d["parts"].append(d["parts"][0])
        with self.assertRaises(ValueError):validate(d)
    def test_invalid_units(self):
        d=self.fixture();d["units"]="mm"
        with self.assertRaises(ValueError):validate(d)
    def test_invalid_numbers(self):
        d=self.fixture();d["parts"][0]["polygon_xy_m"][0][0]=float("nan")
        with self.assertRaises(ValueError):validate(d)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input",type=Path);ap.add_argument("--output",type=Path)
    ap.add_argument("--blender",type=Path);ap.add_argument("--freecad",type=Path);ap.add_argument("--selftest",action="store_true")
    a=ap.parse_args()
    if a.selftest:return 0 if unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful() else 1
    if not all((a.input,a.output,a.blender,a.freecad)):ap.error("input, output, blender and freecad required")
    print(json.dumps(run(a.input.resolve(strict=True),a.output.resolve(),a.blender.resolve(strict=True),a.freecad.resolve(strict=True)),ensure_ascii=False,indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
