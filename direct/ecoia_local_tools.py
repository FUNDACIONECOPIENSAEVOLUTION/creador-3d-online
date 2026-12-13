"""ECOIA local tool routing. No arbitrary commands, network destinations or mutations."""
import json
import urllib.request
from ecoia_nemotron_windows import request, MODEL, NoRedirect
from verify_viewer_windows import probe

ACTIONS = ("inspect_viewer", "verify_latest_glb", "needs_help")
def catalog():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open("http://127.0.0.1:8788/api/projects", timeout=5) as response:
        raw = response.read(4_000_001)
    if len(raw)>4_000_000:
        raise ValueError("Catalog too large")
    data=json.loads(raw)
    if not isinstance(data.get("projects"),list):
        raise ValueError("Invalid catalog")
    return data

def dispatch(action):
    if action=="needs_help":
        return {"ok":False,"status":"unsupported","executed":False}
    if action not in ACTIONS:
        raise ValueError("Unknown action")
    data=catalog()
    rows=data["projects"]
    if action=="inspect_viewer":
        return {"ok":True,"status":"catalog_read","project_count":len(rows),"version":data.get("version"),"visual_verified":False}
    if not rows:
        return {"ok":False,"status":"empty_catalog"}
    return probe(rows[0]["id"])

def route(instruction):
    if not isinstance(instruction,str) or not 0<len(instruction.strip())<=1000:
        raise ValueError("Invalid instruction length")
    aliases={"estado del visor":"inspect_viewer","verifica ultimo modelo":"verify_latest_glb"}
    action=aliases.get(instruction.strip().lower())
    if action is None:
        result=request("/api/chat",{
            "model":MODEL,"stream":False,"think":False,"keep_alive":0,
            "options":{"num_thread":2,"num_gpu":0,"num_ctx":2048,"num_predict":64,"temperature":0},
            "format":{"type":"object","properties":{"action":{"type":"string","enum":list(ACTIONS)}},"required":["action"],"additionalProperties":False},
            "messages":[{"role":"system","content":"Eres un selector de herramientas de EcoBlend. inspect_viewer consulta el catalogo; verify_latest_glb comprueba la cabecera del ultimo GLB; para cualquier otra solicitud usa needs_help. No afirmes haber ejecutado herramientas."},{"role":"user","content":instruction}]
        })
        proposal=json.loads(result["message"]["content"])
        if not isinstance(proposal,dict) or set(proposal)!={"action"} or proposal["action"] not in ACTIONS:
            raise ValueError("Invalid tool proposal")
        action=proposal["action"]
    return {"action":action,"evidence":dispatch(action)}

if __name__=="__main__":
    import sys
    try:
        if len(sys.argv)!=2:
            raise ValueError("Supply one instruction")
        print(json.dumps(route(sys.argv[1]),ensure_ascii=True))
    except Exception as exc:
        print(json.dumps({"ok":False,"error":str(exc)},ensure_ascii=True))
        raise SystemExit(1)
