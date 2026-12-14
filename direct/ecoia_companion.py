#!/usr/bin/env python3
"""Optional ECOIA companion. No microphone, network listener or arbitrary shell."""
import argparse, sqlite3, pathlib, shutil, subprocess, json, unicodedata
ROOT=pathlib.Path.home()/"ECOIA"
def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD",s.lower().strip()) if unicodedata.category(c)!="Mn")
def db(path):
    c=sqlite3.connect(path)
    c.execute("CREATE TABLE IF NOT EXISTS aliases (phrase TEXT PRIMARY KEY, target TEXT NOT NULL)")
    return c
TARGETS={"blender":["blender"],"freecad":["flatpak","run","org.freecad.FreeCAD"],"godot":["godot3"],"kicad":["kicad"],"ecoblend":["gtk-launch","ecoblend-integral"]}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["status","learn","open","list","forget","test","architecture-rules","plan","queue","interpret"])
    p.add_argument("phrase",nargs="?")
    p.add_argument("target",nargs="?")
    a=p.parse_args()
    if a.action=="interpret":
        if not a.phrase or not a.target: p.error("Indique instrucción y proyecto@revisión")
        try:
            project,sep,revision=a.target.partition("@")
            if not sep: raise ValueError("Falta revisión explícita")
            from prompt_execute import interpret_revision_request
            result=interpret_revision_request(a.phrase,project,revision)
        except (ValueError,TypeError) as exc:
            p.error(str(exc))
        print(json.dumps({"proposal":result,"execution_authorized":False},ensure_ascii=False))
        return
    if a.action=="queue":
        if not a.phrase or a.target is not None: p.error("Indique un objeto JSON con acción, proyecto, revisión y opciones")
        try:
            if len(a.phrase)>8192: raise ValueError("Solicitud demasiado larga")
            data=json.loads(a.phrase)
            if not isinstance(data,dict) or not {'action','project','revision'}<=set(data) or set(data)-{'action','project','revision','options'}:
                raise ValueError("Campos de solicitud inválidos")
            from integral_panel_linux import queue
            from prompt_execute import enqueue_integral
            result=enqueue_integral(queue(),**data)
        except (ValueError,TypeError,OSError) as exc:
            p.error(str(exc))
        print(json.dumps(result,ensure_ascii=False))
        return
    if a.action=="plan":
        if not a.phrase: p.error("Indique el encargo de diseño")
        from prompt_studio import load_catalog, plan
        try:
            result=plan(a.phrase,load_catalog(),a.target)
        except ValueError as exc:
            p.error(str(exc))
        result["execution_authorized"]=False
        result["source_policy"]="reference_only; no external code or media imported"
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return
    if a.action=="architecture-rules":
        print(json.dumps(json.loads(pathlib.Path(__file__).with_name("ecoia_architecture_rules.json").read_text(encoding="utf-8")),ensure_ascii=False,indent=2)); return
    if a.action=="test":
        with db(":memory:") as c:
            c.execute("INSERT INTO aliases VALUES (?,?)",(norm("Ábre diseño"),"blender"))
            assert c.execute("SELECT target FROM aliases WHERE phrase=?",("abre diseno",)).fetchone()==("blender",)
        print("SQLite and normalization OK"); return
    ROOT.mkdir(exist_ok=True)
    with db(ROOT/"commands.sqlite3") as c:
        if a.action=="status":
            print(json.dumps({k:bool(shutil.which(v[0])) for k,v in TARGETS.items()},indent=2))
        elif a.action=="list":
            print(c.execute("SELECT phrase,target FROM aliases ORDER BY phrase").fetchall())
        elif a.action=="learn":
            if not a.phrase or a.target not in TARGETS: p.error("phrase and allowed target required")
            c.execute("INSERT OR REPLACE INTO aliases VALUES (?,?)",(norm(a.phrase),a.target))
            print("Alias saved")
        elif a.action=="forget":
            if not a.phrase: p.error("phrase required")
            c.execute("DELETE FROM aliases WHERE phrase=?",(norm(a.phrase),))
        elif a.action=="open":
            if not a.phrase: p.error("phrase required")
            key=norm(a.phrase)
            row=c.execute("SELECT target FROM aliases WHERE phrase=?",(key,)).fetchone()
            target=row[0] if row else key
            if target not in TARGETS: p.error("unknown target")
            cmd=TARGETS[target]
            if not shutil.which(cmd[0]): p.error("launcher missing")
            subprocess.Popen(cmd)
            print("Launch requested:",target)
if __name__=="__main__": main()
