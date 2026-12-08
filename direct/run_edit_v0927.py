"""Local explicit approval runner; immutable source and atomic publication."""
import argparse, hashlib, json, pathlib, re, subprocess, tempfile, shutil
from agent_v04 import locate
def main():
 p=argparse.ArgumentParser();p.add_argument("project");p.add_argument("plan",type=pathlib.Path);p.add_argument("--revision",required=True);p.add_argument("--apply",action="store_true",required=True);a=p.parse_args()
 root=pathlib.Path(__file__).resolve().parent.parent/"projects"
 if not re.fullmatch(r"job-[A-Za-z0-9_-]+",a.project): p.error("Invalid project")
 src=root/a.project
 if src.is_symlink() or any((src/n).is_symlink() for n in ("demo.blend","demo.glb")): p.error("Symlink refused")
 if str((src/"demo.glb").stat().st_mtime_ns)!=a.revision: p.error("Stale revision")
 if a.plan.stat().st_size>32768: p.error("Plan too large")
 raw=a.plan.read_bytes();plan=json.loads(raw)
 canonical=json.dumps(plan,sort_keys=True,separators=(",",":"),allow_nan=False)
 key=hashlib.sha256(json.dumps([a.project,a.revision,canonical]).encode()).hexdigest()
 dest=root/("job-edit-"+key[:32])
 if dest.exists(): p.error("Already generated")
 exe=locate("blender")
 if not exe: p.error("Blender missing")
 stage=pathlib.Path(tempfile.mkdtemp(prefix=".edit-",dir=root))
 try:
  (stage/"plan.json").write_text(canonical)
  with (stage/"engine.log").open("w") as log:
   subprocess.run([exe,"--background","--factory-startup","--disable-autoexec","--threads","2","--python-exit-code","1","--python",str(pathlib.Path(__file__).with_name("edit_ops_v0927.py")),"--",str(src/"demo.blend"),str(stage/"plan.json"),str(stage/"result")],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
  out=stage/"result"
  for n in ("demo.blend","demo.glb","geometry.json"):
   if not (out/n).is_file() or not (out/n).stat().st_size: raise RuntimeError("Missing "+n)
  with (out/"demo.glb").open("rb") as f:
   if f.read(4)!=b"glTF": raise RuntimeError("Invalid GLB")
  if str((src/"demo.glb").stat().st_mtime_ns)!=a.revision: raise RuntimeError("Stale source")
  (out/"history.json").write_text(json.dumps({"source":a.project,"revision":a.revision,"key":key,"status":"pending_visual_review"},indent=2))
  for n in ("plan.json","engine.log"): shutil.copy2(stage/n,out/n)
  out.rename(dest)
  shutil.rmtree(stage)
  print(json.dumps({"ok":True,"project":dest.name,"status":"pending_visual_review"}))
 except Exception:
  print("Diagnostics:",stage);raise
if __name__=="__main__": main()
