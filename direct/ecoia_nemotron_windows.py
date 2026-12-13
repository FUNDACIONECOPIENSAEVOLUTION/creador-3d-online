"""Local inference only. Model output is a proposal, never executed."""
import json
import time
import urllib.request

BASE = "http://127.0.0.1:11434"
MODEL = "nemotron-3-nano:4b"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def request(path, body=None):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    req = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with opener.open(req, timeout=240) as response:
        raw = response.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("Response too large")
        return json.loads(raw)

def smoke():
    version = request("/api/version")
    tags = request("/api/tags")
    if not any(m.get("name") == MODEL for m in tags.get("models", [])):
        raise ValueError("Nemotron not installed")
    start = time.monotonic()
    result = request("/api/chat", {
        "model": MODEL, "stream": False, "think": False, "keep_alive": 0,
        "options": {"num_thread": 2, "num_gpu": 0, "num_ctx": 2048, "num_predict": 96, "temperature": 0},
        "format": {"type": "object", "properties": {"action": {"type": "string", "enum": ["inspect_viewer"]}}, "required": ["action"], "additionalProperties": False},
        "messages": [{"role": "system", "content": "Return only a JSON object proposing the permitted action inspect_viewer. Never execute commands."},
                     {"role": "user", "content": "Revisa el estado del visor EcoBlend."}]
    })
    proposal = json.loads(result["message"]["content"])
    if proposal != {"action": "inspect_viewer"}:
        raise ValueError("Unexpected model proposal")
    return {"ok": True, "ollama": version.get("version"), "model": MODEL, "proposal": proposal,
            "elapsed_seconds": round(time.monotonic()-start, 2), "eval_count": result.get("eval_count"),
            "executed_tools": False}

if __name__ == "__main__":
    try:
        print(json.dumps(smoke()))
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        raise SystemExit(1)
