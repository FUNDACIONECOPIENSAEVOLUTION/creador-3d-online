"""Convert locally generated CAD primitives to visual meshes, preserving source."""
import argparse,pathlib,re,json,subprocess,tempfile,os,shutil,hashlib
from agent_v04 import locate
def main():
 p=argparse.ArgumentParser();p.add_argument("project");p.add_argument("--apply",action="store_true",required=True);a=p.parse_args()
 if not re.fullmatch(r"job-cad-[a-f0-9]{24}",a.project): p.error("Invalid CAD project")
 root=pathlib.Path(__file__).resolve().parent.parent/"projects";src=root/a.project
 if src.is_symlink() or (src/"demo.FCStd").is_symlink(): p.error("Symlink refused")
 digest=hashlib.sha256((src/"demo.FCStd").read_bytes()).hexdigest()
 dest=root/("job-visual-"+digest[:24])
 if dest.exists(): p.error("Already generated")
 cad=locate("freecad");blender=locate("blender")
 wrapper=pathlib.Path(__file__).with_name("freecad_linux.sh")
 if not cad and os.access(wrapper,os.X_OK): cad=str(wrapper)
 if not cad or not blender: p.error("Engines missing")
 stage=pathlib.Path(tempfile.mkdtemp(prefix=".visual-",dir=root))
 shutil.copy2(src/"demo.FCStd",stage/"demo.FCStd")
 (stage/"cad.py").write_text("""import FreeCAD as App, pathlib, json
out=pathlib.Path(__file__).resolve().parent
doc=App.openDocument(str(out/'demo.FCStd'))
parts=[]
for o in doc.Objects:
 if o.TypeId not in ('Part::Box','Part::Cylinder'): raise ValueError('Unsupported object '+o.Name)
 s=o.Shape
 if s.isNull() or not s.isValid(): raise ValueError('Invalid solid')
 v,f=s.tessellate(0.05)
 b=s.BoundBox
 parts.append({'id':o.Name,'vertices':[[p.x/1000,p.y/1000,p.z/1000] for p in v],'faces':[list(t) for t in f],'bounds_m':[b.XLength/1000,b.YLength/1000,b.ZLength/1000]})
if not parts: raise ValueError('Empty CAD')
(out/'mesh.json').write_text(json.dumps(parts))
""")
 (stage/"visual.py").write_text("""import bpy,pathlib,json
out=pathlib.Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.unit_settings.system='METRIC'
report=[]
for p in json.loads((out/'mesh.json').read_text()):
 mesh=bpy.data.meshes.new(p['id']);mesh.from_pydata(p['vertices'],[],p['faces']);mesh.update()
 if mesh.validate(): raise ValueError('Invalid mesh')
 obj=bpy.data.objects.new(p['id'],mesh);bpy.context.collection.objects.link(obj)
 bpy.context.view_layer.update()
 dims=list(obj.dimensions)
 if any(abs(x-y)>0.00015 for x,y in zip(dims,p['bounds_m'])): raise ValueError('Scale mismatch')
 report.append({'id':obj.name,'dimensions_m':dims,'vertices':len(mesh.vertices)})
bpy.ops.wm.save_as_mainfile(filepath=str(out/'demo.blend'))
bpy.ops.export_scene.gltf(filepath=str(out/'demo.glb'),export_format='GLB')
(out/'visual_geometry.json').write_text(json.dumps(report,indent=2))
""")
 for name,args in [('cad',[cad,str(stage/'cad.py')]),('blender',[blender,'--background','--factory-startup','--disable-autoexec','--threads','2','--python-exit-code','1','--python',str(stage/'visual.py')])]:
  with (stage/(name+'.log')).open('w') as log: subprocess.run(args,cwd=stage,stdout=log,stderr=subprocess.STDOUT,timeout=180,check=True)
 for n in ('demo.blend','demo.glb','visual_geometry.json'):
  if not (stage/n).is_file() or not (stage/n).stat().st_size: raise RuntimeError('Missing '+n)
 with (stage/'demo.glb').open('rb') as f:
  if f.read(4)!=b'glTF': raise RuntimeError('Invalid GLB')
 if hashlib.sha256((src/'demo.FCStd').read_bytes()).hexdigest()!=digest: raise RuntimeError('Source changed')
 shutil.copy2(src/'demo.step',stage/'demo.step')
 (stage/'history.json').write_text(json.dumps({'source':a.project,'sha256':digest,'status':'pending_visual_review','cad_units':'mm','visual_units':'m'}))
 stage.rename(dest)
 print(json.dumps({'ok':True,'project':dest.name,'geometry':json.loads((dest/'visual_geometry.json').read_text())}))
if __name__=='__main__': main()
