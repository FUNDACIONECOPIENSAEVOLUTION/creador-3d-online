#!/usr/bin/env python3
"""Read-only Linux engine inventory; no installation or remote execution."""
import json, shutil, subprocess, os
def run(args):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=30)
        return {"exit":p.returncode,"stdout":p.stdout.strip(),"stderr":p.stderr.strip()}
    except (OSError,subprocess.TimeoutExpired) as e:
        return {"error":str(e)}
def main():
    names=("blender","freecadcmd","FreeCADCmd","freecad","flatpak","godot3","godot4","godot","kicad-cli","kicad","geany","openscad")
    paths={n:shutil.which(n) for n in names}
    result={"paths":paths}
    if paths["flatpak"]:
        app="org.freecad.FreeCAD"
        result["freecad_flatpak"]=run(["flatpak","info",app])
        if result["freecad_flatpak"].get("exit")==0:
            result["freecad_candidates"]=run(["flatpak","run","--command=sh",app,"-c","find /app -iname '*freecad*' -type f 2>/dev/null | head -n 80"])
    for name in ("godot3","kicad-cli"):
        if paths[name]: result[name]=run([paths[name],"--version"])
    print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=="__main__":main()
