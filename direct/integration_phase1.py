#!/usr/bin/env python3
"""EcoBlend integration phase 1: local capability registry and FFmpeg smoke test.
No third-party scripts, no changes to projects, jobs, launchers or stable release.
"""
import json, pathlib, shutil, subprocess, sys, tempfile, os, socket, platform
HERE=pathlib.Path(__file__).resolve().parent
CATALOG={
 "Architecture":{"guides":["Bruno Builders","133 architecture skills"],"candidates":["ezdxf","IfcOpenShell","BlenderGIS","Blosm","Sverchok","OpenTopography","Copernicus","Open-Meteo","Pocket City (identity pending)"]},
 "Engineering":{"guides":["FreeCAD MCP (methods only)","Patent Studio"],"candidates":["build123d","CadQuery","OpenSCAD","SolidCraft","Sculta","SolidCore","KiKit","PcbDraw","Open Duck Mini V2","Stockpile (reference only)"]},
 "Anatomy":{"guides":["asset provenance and clinical review"],"candidates":["OpenSim","Liber Anatomiae","FreeMoCap"]},
 "Games":{"guides":["Game Studio skills","Blender Skills","ShaderAgent"],"candidates":["Rigify","Riggermortis","Retarget","NoSlide","Deep Motion Editing","Marionette","Effekseer","Polyfork","Teardown (reference only)"]},
 "Product":{"guides":["Blender Skills","Visual Audit"],"candidates":["FFmpeg","OpenVDB","Nerfstudio"]},
 "Web":{"guides":["Impeccable","UI UX Pro Max","Taste Skill"],"candidates":["Three.js","glTF Validator","meshoptimizer","glTF Transform","model-viewer","Tiiny Host (optional)"]},
 "Research":{"guides":["AutoInvent","arXiv","Paper Orchestra"],"candidates":["Agent Reach via ECOAGENT","Kimi K3 in C (deferred)"]}
}
def run(args,timeout=30):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
        return {"ok":p.returncode==0,"exit":p.returncode,"output":(p.stdout+"\n"+p.stderr)[-3000:]}
    except (OSError,subprocess.TimeoutExpired) as e:
        return {"ok":False,"error":str(e)}
def probe(names):
    return next((p for n in names if (p:=shutil.which(n))),None)
def main():
    state=pathlib.Path(os.environ.get("LOCALAPPDATA",str(pathlib.Path.home()/".local/state")))/"ecoblend"
    state.mkdir(parents=True,exist_ok=True)
    tools={"blender":(["blender"],["--version"]),"ffmpeg":(["ffmpeg"],["-version"]),"ffprobe":(["ffprobe"],["-version"]),"godot":(["godot3","godot4","godot"],["--version"]),"kicad":(["kicad-cli"],["--version"]),"node":(["node"],["--version"]),"freecad":(["FreeCADCmd","freecadcmd"],["--version"])}
    report={"platform":platform.platform(),"python":sys.version,"profile":{"threads":2,"texture_px":1024},"catalog":CATALOG,"catalog_status":"candidates only; individual license, version and runtime approval pending","tools":{},"ports":{}}
    for key,(names,args) in tools.items():
        path=probe(names)
        report["tools"][key]={"path":path,"probe":run([path,*args]) if path else None}
    if not report["tools"]["freecad"]["path"] and sys.platform.startswith("linux") and shutil.which("flatpak"):
        entry=report["tools"]["freecad"]
        entry["flatpak"]=run(["flatpak","info","org.freecad.FreeCAD"])
        if entry["flatpak"]["ok"] and (HERE/"freecad_linux.sh").is_file():
            entry["adapter"]=str(HERE/"freecad_linux.sh")
            entry["probe"]=run(["sh",entry["adapter"],"--version"],timeout=45)
        entry["installed"]=entry["flatpak"]["ok"]
    for port in (8787,8788,8789,8790,8791,8080,8081):
        with socket.socket() as s:
            s.settimeout(.2)
            report["ports"][str(port)]=s.connect_ex(("127.0.0.1",port))==0
    ff=report["tools"]["ffmpeg"]["path"]; fp=report["tools"]["ffprobe"]["path"]
    if ff and fp:
        with tempfile.TemporaryDirectory() as t:
            out=str(pathlib.Path(t)/"test.mp4")
            result=run([ff,"-nostdin","-v","error","-f","lavfi","-i","color=c=blue:s=160x120:r=10:d=1","-threads","2","-c:v","mpeg4",out])
            if result["ok"]:
                result["validation"]=run([fp,"-v","error","-show_entries","stream=width,height","-of","json",out])
                result["ok"]=result["validation"]["ok"] and json.loads(result["validation"]["output"])["streams"][0]=={"width":160,"height":120}
            report["ffmpeg_smoke"]=result
    else: report["ffmpeg_smoke"]={"ok":False,"reason":"missing ffmpeg or ffprobe"}
    report["core_files"]={n:(HERE/n).is_file() for n in ("STUDIO_SKILLS.md","studio_launcher_integrated_linux.py","freecad_linux.sh","panel_v0925.py","gallery_v0926_review.py")}
    dest=state/"integration_report.json"
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=state,delete=False) as f:
        json.dump(report,f,ensure_ascii=False,indent=2); tmp=f.name
    os.replace(tmp,dest)
    print(json.dumps({"report":str(dest),"tools":{k:bool(v.get("probe",{} ) and v["probe"]["ok"]) for k,v in report["tools"].items()},"ffmpeg_smoke":report["ffmpeg_smoke"]["ok"],"ports":report["ports"],"core_files":report["core_files"]},indent=2))
if __name__=="__main__":
    main()
