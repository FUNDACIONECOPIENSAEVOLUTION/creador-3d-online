"""Read-only probe of existing EcoBlend viewer. No browser or new services."""
import argparse
import json
import re
import struct
import urllib.request

BASE = "http://127.0.0.1:8788"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def probe(job):
    if not re.fullmatch(r"job-[A-Za-z0-9_-]+", job):
        raise ValueError("Invalid project ID")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(BASE + "/api/projects", timeout=5) as response:
        raw = response.read(4_000_001)
        if len(raw) > 4_000_000:
            raise ValueError("Catalog too large")
        catalog = json.loads(raw)
    rows = catalog["projects"]
    if not any(isinstance(row, dict) and row.get("id") == job for row in rows):
        raise ValueError("Project absent from catalog")
    with opener.open(BASE + "/model/" + job + "/demo.glb", timeout=5) as response:
        header = response.read(12)
        if len(header) != 12:
            raise ValueError("Incomplete GLB header")
        magic, version, length = struct.unpack("<4sII", header)
        if magic != b"glTF" or version != 2 or length < 20:
            raise ValueError("Invalid GLB header")
        if int(response.headers.get("Content-Length", "-1")) != length:
            raise ValueError("GLB declared size mismatch")
    return {"ok": True, "project": job, "viewer_version": catalog.get("version"),
            "glb_version": version, "declared_bytes": length,
            "scope": "catalog_and_header_only", "visual_verified": False}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("job")
    args = parser.parse_args()
    try:
        print(json.dumps(probe(args.job)))
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        raise SystemExit(1)
