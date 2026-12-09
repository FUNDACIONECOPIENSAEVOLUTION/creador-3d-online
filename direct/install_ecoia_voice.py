"""Install a separate voice-enabled ECOIA revision, preserving the original."""
import ast, pathlib, sqlite3, subprocess, sys, tempfile, os
ROOT=pathlib.Path.home()/"ECOIA"
HERE=pathlib.Path(__file__).resolve().parent
HOOK='''        # EcoBlend approved persistent voice aliases
        if orden.startswith("jarvis "):
            orden = orden[7:].strip()
        try:
            import sqlite3
            with sqlite3.connect(BASE / "commands.sqlite3") as con:
                row = con.execute("SELECT target FROM aliases WHERE phrase=?", (orden,)).fetchone()
            if row and row[0] in ("blender", "freecad", "godot", "kicad", "ecoblend"):
                orden = "abre " + row[0]
        except sqlite3.Error:
            pass
        if orden == "abre ecoblend":
            if shutil.which("gtk-launch"):
                subprocess.Popen(["gtk-launch", "ecoblend-integral"])
                hablar("Solicitando apertura de EcoBlend.")
            else:
                hablar("No encuentro el lanzador.")
            continue
'''
def transform(source):
    marker="        orden = equivalencias.get(orden, orden)\n"
    if source.count(marker)!=1: raise ValueError("Original incompatible; no changes")
    result=source.replace(marker,marker+HOOK)
    ast.parse(result)
    return result
def main():
    original=ROOT/"ecoia.py"
    result=transform(original.read_text(encoding="utf-8"))
    target=ROOT/"ecoia_integral.py"
    if target.exists() and target.read_text()!=result:
        raise SystemExit("Existing revision differs; preserved")
    if not target.exists():
        with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=ROOT,delete=False) as f:
            f.write(result); name=f.name
        os.replace(name,target)
    subprocess.run([sys.executable,"-m","py_compile",str(target)],check=True)
    print("Voice revision prepared:",target)
    print("Start:",ROOT/"venv/bin/python",target)
    if shutil_which_flatpak():
        p=subprocess.run(["flatpak","info","org.freecad.FreeCAD"],capture_output=True,text=True,timeout=20)
        print("FreeCAD Flatpak installed:",p.returncode==0)
        if p.returncode==0:
            try:
                p=subprocess.run(["sh",str(HERE/"freecad_linux.sh"),"--version"],capture_output=True,text=True,timeout=45)
                print("FreeCAD CLI:",p.returncode,p.stdout[-1000:],p.stderr[-1000:])
            except subprocess.TimeoutExpired: print("FreeCAD CLI timeout")
def shutil_which_flatpak():
    import shutil
    return shutil.which("flatpak")
if __name__=="__main__": main()
