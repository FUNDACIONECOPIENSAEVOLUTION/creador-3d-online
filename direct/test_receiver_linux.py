"""Linux panel regression, isolated files and simulated GitHub responses."""
import io, json, tempfile, threading, http.client, os
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

def test_receiver():
    import panel_v0925 as p
    with tempfile.TemporaryDirectory() as tmp, patch.object(p,"HISTORY",Path(tmp)/"history"), patch.object(p,"POLICY",Path(tmp)/"policy"), patch.dict(p.STATE, pending=None,until=0), patch.dict(os.environ,ECOBLEND_PROJECTS=tmp), patch.object(p.urllib.request,"urlopen") as remote:
        def answer(name):
            return io.BytesIO(json.dumps(dict(id=name,action="demo",engine="blender",size=2)).encode())
        server=p.ThreadingHTTPServer(("127.0.0.1",0),p.Handler)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        def request(path="/",action=None):
            c=http.client.HTTPConnection("127.0.0.1",server.server_port,timeout=4)
            c.request("POST" if action else "GET",path,urlencode(dict(token=p.TOKEN,action=action)) if action else None,{"Origin":f"http://127.0.0.1:{server.server_port}"})
            r=c.getresponse()
            body=r.read()
            c.close()
            assert r.status<400,body
            return body
        try:
            assert not json.loads(request("/health"))["receiver"]
            remote.side_effect=lambda *a,**kw:answer("first")
            request(action="persist")
            assert json.loads(request("/health"))["persistent"]
            assert b"link2" in request()
            remote.side_effect=TimeoutError()
            p.fetch(True)
            assert p.STATE["last_error"]=="TimeoutError"
            remote.side_effect=lambda *a,**kw:answer("next")
            p.fetch(True)
            assert p.STATE["pending"]["id"]=="first" and p.STATE["last_job"]=="next"
            assert p.STATE["last_error"] is None
            def late(*a,**kw):
                request(action="disconnect")
                return answer("late")
            remote.side_effect=late
            p.fetch(True)
            assert p.STATE["pending"] is None and not p.session_enabled()
            assert not json.loads(request("/health"))["receiver"]
            assert not p.HISTORY.exists()
        finally:
            server.shutdown()
            server.server_close()

if __name__=="__main__":
    test_receiver()
    print("Receiver regression OK")
