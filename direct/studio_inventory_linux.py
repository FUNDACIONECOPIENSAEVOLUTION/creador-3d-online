"""Read-only Linux inventory. Never imports add-ons or executes their code."""
from pathlib import Path
import os,shutil,re
home=Path.home()
root=Path(__file__).resolve().parent.parent
def inventory():
    for name in ("blender","godot","godot3","godot4","ffmpeg","freecad","openscad","rustc","cargo","rustup"):
        print(name,shutil.which(name) or "fuera del PATH")
    for name in ("rustc","cargo"):
        a,b=Path("/bin")/name,Path("/usr/bin")/name
        if a.is_file() and b.is_file(): print(name,"/bin y /usr/bin son el mismo archivo",a.samefile(b))
    print("Complementos presentes en rutas habituales. Activación sin verificar.")
    bases=[Path(os.environ.get("XDG_CONFIG_HOME",str(home/".config")))/"blender",Path("/usr/share/blender"),Path("/usr/local/share/blender"),home/".var/app/org.blender.Blender/config/blender"]
    dirs=set()
    for base in bases:
        for pattern in ("*/scripts/addons","*/scripts/addons_core","*/extensions/*"):
            dirs.update(base.glob(pattern))
    if os.getenv("BLENDER_USER_SCRIPTS"): dirs.add(Path(os.environ["BLENDER_USER_SCRIPTS"])/"addons")
    for folder in sorted(dirs):
        if not folder.is_dir():continue
        try:
            names=sorted(p.name for p in folder.iterdir() if not p.name.startswith((".","__")) and (p.suffix==".py" or (p/"__init__.py").is_file() or (p/"blender_manifest.toml").is_file()))
            print(folder,len(names),", ".join(names))
        except OSError: print("Sin lectura",folder)
    print("Perfiles del estudio")
    doc=root/"direct/STUDIO_SKILLS.md"
    if doc.exists(): print(", ".join(re.findall(r"^## (.+)$",doc.read_text(),re.M)))
    print("SKILL.md disponibles")
    for base in (root,home/".agents/skills",home/".codex/skills",home/".claude/skills"):
        for d,subs,files in os.walk(base):
            subs[:]=[s for s in subs if s not in {".git","node_modules","projects","vendor","venv",".venv","target","__pycache__"}]
            if "SKILL.md" in files: print(Path(d)/"SKILL.md")
if __name__=="__main__": inventory()