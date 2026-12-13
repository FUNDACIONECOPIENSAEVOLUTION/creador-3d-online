"""Build a new catalog Casa 48 revision; never overwrite original. Linux only."""
import argparse, json, os, re, struct, subprocess, sys, tempfile
from pathlib import Path
from agent_v04 import locate
from house_access_linux import ROOT
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("job")
    p.add_argument("--quality",choices=["preview","final"],default="preview")
    a=p.parse_args()
    if sys.platform!="linux":p.error("Linux profile only")
    if not re.fullmatch(r"job-studio-[A-Za-z0-9_-]{1,100}",a.job):p.error("Invalid source ID")
    src=ROOT/a.job
    blend=src/"demo.blend"
    if src.is_symlink() or src.resolve().parent!=ROOT.resolve() or blend.is_symlink() or not blend.is_file():p.error("Missing trusted local source")
    blender=locate("blender")
    if not blender:p.error("Blender not found")
    out=Path(tempfile.mkdtemp(prefix="job-studio-",dir=ROOT))
    print("New revision:",out.name,flush=True)
    width,samples=("800","20") if a.quality=="preview" else ("1440","96")
    script=Path(__file__).with_name("casa48_garden.py").resolve()
    cmd=[blender,"--background","--factory-startup","--disable-autoexec",str(blend.resolve()),"--threads","2","--python-exit-code","1","--python",str(script),"--",str(out),width,samples,"catalog"]
    try:
        with (out/"render.log").open("w") as log:
            result=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,timeout=3600)
    except subprocess.TimeoutExpired:raise SystemExit("Render timeout; partial revision retained")
    if result.returncode:raise SystemExit("Render failed; consult local render.log")
    required=["demo.blend","demo.glb","audit.json","jardin.png","sala.png","cocina.png","habitacion.png"]
    if not all((out/f).is_file() and (out/f).stat().st_size for f in required):raise SystemExit("Incomplete output")
    glb=out/"demo.glb"
    with glb.open("rb") as f:
        magic,v,total,n,kind=struct.unpack("<4sIII4s",f.read(20))
        if magic!=b"glTF" or v!=2 or total!=glb.stat().st_size or kind!=b"JSON" or n>32*1024*1024:raise SystemExit("Invalid GLB")
        doc=json.loads(f.read(n))
    if not doc.get("meshes") or any("bufferView" not in i for i in doc.get("images",[])):raise SystemExit("Incomplete or non-contained GLB")
    audit=json.loads((out/"audit.json").read_text())
    report={"parent":a.job,"job":out.name,"quality":a.quality,"rendered_views":["jardin","sala","cocina","habitacion"],"glb_bytes":total,"glb_meshes":len(doc["meshes"]),"evaluated_triangles":audit["evaluated_triangles"],"visual_acceptance":"pending","walkthrough_acceptance":"pending","material_note":"Procedural Cycles textures may not appear in GLB until baked."}
    (out/"studio.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print(json.dumps(report,indent=2),flush=True)
    print("Local viewer: http://127.0.0.1:8788/?job="+out.name)
if __name__=="__main__":main()
