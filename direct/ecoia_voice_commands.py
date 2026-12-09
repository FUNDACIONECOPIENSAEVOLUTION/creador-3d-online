"""Local voice command mode; preserves earlier ECOIA revisions."""
import argparse, json, sqlite3, subprocess, unicodedata, queue, shutil
from pathlib import Path
BASE=Path.home()/"ECOIA"
TARGETS={"blender":["blender"],"ecoblend":["gtk-launch","ecoblend-integral"],"freecad":["flatpak","run","org.freecad.FreeCAD"],"godot":["godot3"],"kicad":["kicad"],"firefox":["firefox"]}
def norm(s):
    return " ".join("".join(c for c in unicodedata.normalize("NFD",s.lower()) if unicodedata.category(c)!="Mn").split())
def resolve(s, aliases):
    s=norm(s)
    if s.startswith("jarvis "): s=s.removeprefix("jarvis ")
    return aliases.get(s)
def aliases_load():
    a={v:k for k in TARGETS for v in ("abre "+k,"abrir "+k)}
    a.update({"abre estudio":"ecoblend","abre diseno":"blender","abre navegador":"firefox","abre fri cad":"freecad","abre blander":"blender"})
    try:
        with sqlite3.connect(BASE/"commands.sqlite3") as c:
            a.update({norm(p):t for p,t in c.execute("SELECT phrase,target FROM aliases") if t in TARGETS})
    except sqlite3.Error: pass
    return a
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--test",action="store_true")
    p.add_argument("--devices",action="store_true")
    p.add_argument("--device",type=int)
    a=p.parse_args()
    aliases=aliases_load()
    if a.test:
        assert resolve("Jarvis abre estudio",aliases)=="ecoblend"
        assert resolve("Jarvis abre diseño",aliases)=="blender"
        assert resolve("ahora africa",aliases) is None
        print("Command routing OK");return
    import sounddevice as sd
    from vosk import Model,KaldiRecognizer,SetLogLevel
    if a.devices: print(sd.query_devices());return
    SetLogLevel(-1)
    model=Model(str(BASE/"modelos/vosk-model-small-es-0.42"))
    phrases=list(aliases)+["jarvis "+x for x in aliases]+["salir","jarvis salir","recursos","[unk]"]
    def speak(s):
        print("ECOIA:",s,flush=True)
        subprocess.run(["espeak-ng","-v","es","-s","145",s],check=False)
    speak("Modo de comandos listo.")
    while True:
        q=queue.Queue(maxsize=64)
        def callback(data,frames,time,status):
            try:q.put_nowait(bytes(data))
            except queue.Full:pass
        rec=KaldiRecognizer(model,16000,json.dumps(phrases,ensure_ascii=False))
        rec.SetWords(True)
        print("Escuchando...",flush=True)
        with sd.RawInputStream(device=a.device,samplerate=16000,blocksize=4000,dtype="int16",channels=1,callback=callback):
            while True:
                if rec.AcceptWaveform(q.get()):
                    result=json.loads(rec.Result())
                    if result.get("text"):break
        s=result["text"]
        print("Transcripcion:",s,"Detalles:",result.get("result"),flush=True)
        if s in ("salir","jarvis salir"):break
        if s=="recursos":subprocess.run(["free","-h"]);continue
        target=resolve(s,aliases)
        if not target or any(w.get("conf",0)<0.65 for w in result.get("result",[])):
            speak("No estoy segura de la orden. Repitela.");continue
        cmd=TARGETS[target]
        if not shutil.which(cmd[0]):speak("Lanzador no disponible.");continue
        print("Confirmar apertura de",target,"[s/N]",flush=True)
        if input().strip().lower()=="s":
            subprocess.Popen(cmd)
            speak("Solicitando apertura de "+target)
if __name__=="__main__":main()
