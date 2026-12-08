"""Local FreeCAD parametric creation from approved JSON, millimetres."""
import argparse,json,math,pathlib,re,subprocess,tempfile,hashlib,os
from agent_v04 import locate
def vec(v,n,lo,hi):
 if not isinstance(v,list) or len(v)!=n or any(type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi for x in v): raise ValueError("Invalid dimensions or position")
 return v
def validate(d):
 if d.get("units")!="mm" or not isinstance(d.get("parts"),list) or not 1<=len(d["parts"])<=64: raise ValueError("Invalid plan")
 seen=set()
 for p in d["parts"]:
  n=p["id"]
  if not re.fullmatch("[A-Za-z][A-Za-z0-9_]{0,39}",n) or n in seen: raise ValueError("Invalid ID")
  seen.add(n)
  shape=p["shape"]
  if shape not in ("box","cylinder"): raise ValueError("Invalid shape")
  vec(p["size"],3 if shape=="box" else 2,0.01,100000)
  vec(p["position"],3,-100000,100000)
 return d
def main():
 p=argparse.ArgumentParser();p.add_argument("plan",type=pathlib.Path);p.add_argument("--apply",action="store_true",required=True);a=p.parse_args()
 if a.plan.stat().st_size>32768: p.error("Plan too large")
 d=validate(json.loads(a.plan.read_text()))
 raw=json.dumps(d,sort_keys=True,allow_nan=False)
 root=pathlib.Path(__file__).resolve().parent.parent/"projects";root.mkdir(exist_ok=True)
 dest=root/("job-cad-"+hashlib.sha256(raw.encode()).hexdigest()[:24])
 if dest.exists(): p.error("Already generated")
 exe=locate("freecad")
 if not exe:
  wrapper=pathlib.Path(__file__).with_name("freecad_linux.sh")
  if os.access(wrapper,os.X_OK): exe=str(wrapper)
 if not exe: p.error("FreeCAD not found")
 stage=pathlib.Path(tempfile.mkdtemp(prefix=".cad-",dir=root))
 (stage/"plan.json").write_text(raw)
 code="""import FreeCAD as App, Part, json, pathlib
out=pathlib.Path(__file__).resolve().parent
d=json.loads((out/'plan.json').read_text())
doc=App.newDocument('EcoBlendCAD')
objs=[]
for p in d['parts']:
 o=doc.addObject('Part::Box' if p['shape']=='box' else 'Part::Cylinder',p['id'])
 if p['shape']=='box': o.Length,o.Width,o.Height=p['size']
 else: o.Radius,o.Height=p['size']
 o.Placement.Base=App.Vector(*p['position'])
 objs.append(o)
doc.recompute()
report=[]
for o in objs:
 s=o.Shape
 if s.isNull() or not s.isValid() or s.Volume<=0: raise RuntimeError('Invalid solid '+o.Name)
 b=s.BoundBox
 report.append({'id':o.Name,'bounds_mm':[b.XLength,b.YLength,b.ZLength],'volume_mm3':s.Volume})
doc.saveAs(str(out/'demo.FCStd'))
Part.export(objs,str(out/'demo.step'))
(out/'geometry.json').write_text(json.dumps(report,indent=2))
"""
 (stage/"job.py").write_text(code)
 with (stage/"engine.log").open("w") as log:
  subprocess.run([exe,str(stage/"job.py")],cwd=stage,stdout=log,stderr=subprocess.STDOUT,timeout=180,check=True)
 for n in ("demo.FCStd","demo.step","geometry.json"):
  if not (stage/n).is_file() or not (stage/n).stat().st_size: raise RuntimeError("Missing "+n+"; "+str(stage))
 stage.rename(dest)
 print(json.dumps({"ok":True,"project":dest.name,"units":"mm","geometry":json.loads((dest/"geometry.json").read_text())}))
if __name__=="__main__": main()
