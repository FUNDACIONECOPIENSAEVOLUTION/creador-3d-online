"""Explicit local demo operation, not a general natural-language executor."""
import argparse, pathlib, json, hashlib, subprocess, shutil, tempfile, os
from agent_v04 import locate
p=argparse.ArgumentParser()
p.add_argument("review_id")
p.add_argument("--apply",action="store_true",required=True)
a=p.parse_args()
import re
if not re.fullmatch("[a-f0-9]{32}",a.review_id): p.error("Invalid review ID")
root=pathlib.Path(__file__).resolve().parent.parent/"projects"
record=pathlib.Path.home()/".ecoblend"/"reviews"/(a.review_id+".json")
d=json.loads(record.read_text())
if d.get("id")!=a.review_id or d.get("status")!="pending" or d.get("project")!="job-kxqlupms" or d.get("piece")!="EcoBlend_demo" or d.get("request")!="poner circulo rojo en el interior y cambiar el colo del cuadrado a azul": p.error("Only the approved demo review is supported")
src=root/d["project"]
if str((src/"demo.glb").stat().st_mtime_ns)!=str(d["revision"]): p.error("Source revision changed")
key=hashlib.sha256(json.dumps([d["project"],d["revision"],d["piece"],d["request"].strip()],ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
out=root/("job-review-"+key[:24])
if out.exists(): p.error("Result already exists; inspect it instead of repeating")
exe=locate("blender")
if not exe: p.error("Blender not found")
stage=pathlib.Path(tempfile.mkdtemp(prefix=".review-",dir=root))
code="""import bpy, pathlib, sys, json
src,out=map(pathlib.Path,sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.open_mainfile(filepath=str(src/'demo.blend'))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(meshes)==1
cube=meshes[0]
assert all(abs(v-2)<0.001 for v in cube.dimensions)
assert cube.name.replace(' ','_')=='EcoBlend_demo'
def mat(name,color):
 m=bpy.data.materials.new(name);m.diffuse_color=color;m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=color
 bs.inputs['Alpha'].default_value=color[3]
 if color[3]<1:
  if hasattr(m,'blend_method'): m.blend_method='BLEND'
  elif hasattr(m,'surface_render_method'): m.surface_render_method='DITHERED'
 return m
cube.data.materials.clear()
cube.data.materials.append(mat('Review blue',(0.03,0.2,0.9,0.28)))
bpy.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=12,major_radius=0.55,minor_radius=0.075,location=cube.location)
ring=bpy.context.object;ring.name='Review red ring'
ring.data.materials.append(mat('Review red',(0.9,0.015,0.02,1)))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'demo.blend'))
bpy.ops.export_scene.gltf(filepath=str(out/'demo.glb'),export_format='GLB')
(out/'geometry.json').write_text(json.dumps({'cube_m':list(cube.dimensions),'ring_m':list(ring.dimensions),'mesh_count':2}))
"""
try:
 script=stage/"review.py";script.write_text(code)
 with (stage/"engine.log").open("w") as log:
  subprocess.run([exe,"--background","--factory-startup","--disable-autoexec","--threads","2","--python-exit-code","1","--python",str(script),"--",str(src),str(stage)],stdout=log,stderr=subprocess.STDOUT,timeout=180,check=True)
 for name in ("demo.blend","demo.glb","geometry.json"):
  if not (stage/name).is_file() or not (stage/name).stat().st_size: raise RuntimeError("Missing "+name)
 if (stage/"demo.glb").open("rb").read(4)!=b"glTF": raise RuntimeError("Invalid GLB header")
 if str((src/"demo.glb").stat().st_mtime_ns)!=str(d["revision"]): raise RuntimeError("Source changed during execution")
 (stage/"review-result.json").write_text(json.dumps({"source":d["project"],"revision":d["revision"],"key":key,"status":"generated_pending_visual_review"},indent=2))
 stage.rename(out)
 print(json.dumps({"ok":True,"project":out.name,"status":"generated_pending_visual_review"}))
except Exception:
 print("Failed; diagnostic files:",stage)
 raise
