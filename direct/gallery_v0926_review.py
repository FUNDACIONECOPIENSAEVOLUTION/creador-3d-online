"""Read-only local project gallery; serves only generated GLB files."""
import html, pathlib, re, json, webbrowser, secrets, threading, os, struct
from urllib.parse import parse_qs
TOKEN=secrets.token_urlsafe(32)
LOCK=threading.RLock()
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
ROOT=pathlib.Path(os.environ.get("ECOBLEND_PROJECTS",str(pathlib.Path(__file__).resolve().parent.parent/"projects"))).resolve()
def project(jid):
    if not re.fullmatch(r"job-[A-Za-z0-9_-]+",jid): raise ValueError("ID invalido")
    p=ROOT/jid
    if p.is_symlink() or not p.is_dir() or not p.resolve().is_relative_to(ROOT): raise ValueError("Proyecto no disponible")
    return p
def metadata(p):
    f=p/"studio_project.json"
    if f.is_symlink(): raise ValueError("Metadata invalida")
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"name":p.name,"state":"active"}
def change(jid,action,name=""):
    with LOCK:
        p=project(jid); m=metadata(p)
        if action=="rename":
            name=name.strip()
            if not name or len(name)>100 or any(ord(c)<32 for c in name): raise ValueError("Nombre invalido")
            m["name"]=name
        elif action in ("archive","trash","restore"):
            m["state"]={"archive":"saved","trash":"trash","restore":"active"}[action]
        else: raise ValueError("Accion invalida")
        f=p/"studio_project.json"; tmp=p/(".metadata-"+secrets.token_hex(8))
        tmp.write_text(json.dumps(m,ensure_ascii=False),encoding="utf-8")
        os.replace(tmp,f)
def catalog():
    rows=[]
    for p in ROOT.glob("job-*"):
        try:
            p=project(p.name)
            m=metadata(p)
            if m.get("state")!="active":continue
            f=p/"demo.glb"
            if f.is_symlink() or not f.is_file():continue
            st=f.stat()
            with f.open("rb") as stream:
                header=stream.read(12)
            if len(header)!=12:continue
            magic,version,size=struct.unpack("<4sII",header)
            if magic!=b"glTF" or version!=2 or size!=st.st_size or size<20:continue
            rows.append(dict(id=p.name,name=str(m.get("name",p.name)),revision=str(st.st_mtime_ns),mtime=st.st_mtime_ns))
        except (OSError,ValueError,TypeError,AttributeError):continue
    return sorted(rows,key=lambda r:(r["mtime"],r["id"]),reverse=True)
def save_review(d):
    jid=d.get("project","")
    p=project(jid)
    f=p/"demo.glb"
    if f.is_symlink() or not f.is_file(): raise ValueError("Modelo invalido")
    revision=str(f.stat().st_mtime_ns)
    if d.get("revision")!=revision: raise ValueError("Revision desactualizada")
    note=d.get("request","")
    piece=d.get("piece","")
    if not isinstance(note,str) or not 0<len(note.strip())<=2000 or not isinstance(piece,str) or not 0<len(piece)<=300: raise ValueError("Encargo invalido")
    folder=pathlib.Path.home()/".ecoblend"/"reviews"
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    if folder.is_symlink(): raise ValueError("Buzon invalido")
    with LOCK:
        if sum(1 for _ in folder.glob("*.json"))>=1000: raise ValueError("Buzon lleno")
        rid=secrets.token_hex(16)
        record={"id":rid,"project":jid,"revision":revision,"piece":piece,"request":note.strip(),"status":"pending","created":__import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()}
        fd=os.open(folder/(rid+".json"),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as out: json.dump(record,out,ensure_ascii=False)
    return {"id":rid,"status":"pending"}
def render_evidence(jid,revision):
    """Read only manifested PNGs for an active, exact model revision."""
    import hashlib
    p=project(jid)
    glb=p/'demo.glb'
    manifest=p/'manifest.json'
    if metadata(p).get('state')!='active' or glb.is_symlink() or not glb.is_file() or str(glb.stat().st_mtime_ns)!=revision:
        raise ValueError('Revisión no disponible')
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size>1048576:
        return {}
    data=json.loads(manifest.read_text(encoding='utf-8'))
    if data.get('job')!=jid or data.get('revision')!=revision or data.get('action') not in ('render','integral'):
        return {}
    files=data.get('files',{})
    result={}
    for name,digest in files.items():
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}\.png',name) or not isinstance(digest,str) or not re.fullmatch(r'[0-9a-f]{64}',digest):
            continue
        f=p/name
        if f.is_symlink() or not f.is_file() or not 24<=f.stat().st_size<=32*1024*1024:
            continue
        with f.open('rb') as stream:
            raw=stream.read(32*1024*1024+1)
        if len(raw)<=32*1024*1024 and raw.startswith(b'\x89PNG\r\n\x1a\n') and hashlib.sha256(raw).hexdigest()==digest:
            result[name]=digest
    return result

def comparison_page(baseline='',candidate=''):
    from render_compare_linux import load, compare
    e=html.escape
    options=[]
    for row in catalog():
        try:
            jid,rev=row['id'],row['revision']
            p=project(jid)/'manifest.json'
            if p.is_symlink() or not p.is_file() or p.stat().st_size>1048576:
                continue
            m=json.loads(p.read_text(encoding='utf-8'))
            if m.get('action')=='render' and m.get('job')==jid and m.get('revision')==rev and 'render.png' in m.get('files',{}):
                options.append((jid+'@'+rev,row['name']+' · '+jid+' · '+rev))
        except (OSError,ValueError,TypeError,AttributeError):
            continue
    def select(name,value):
        return '<select required name="'+name+'"><option value="">Elegir render</option>'+''.join('<option value="'+e(k,quote=True)+'"'+(' selected' if k==value else '')+'>'+e(label)+'</option>' for k,label in options)+'</select>'
    body='<h1>EcoRender Compare</h1><p>Compare dos renders individuales del mismo origen, cámara y calidad. Solo lectura.</p><form method="get" action="/compare"><p>Base '+select('baseline',baseline)+'</p><p>Candidato '+select('candidate',candidate)+'</p><button>Comparar</button></form>'
    if baseline or candidate:
        try:
            if len(baseline)>180 or len(candidate)>180:
                raise ValueError('Selección inválida')
            a=load(ROOT,*baseline.split('@'))
            b=load(ROOT,*candidate.split('@'))
            result=compare(a,b)
            figures=[]
            for label,record in (('Base',a),('Candidato',b)):
                jid,rev=record['project'],record['revision']
                if 'render.png' not in render_evidence(jid,rev):
                    raise ValueError('Imagen no disponible en galería')
                url='/renders/'+jid+'/render.png?rev='+rev
                figures.append('<figure><img loading="lazy" src="'+e(url,quote=True)+'" alt="'+label+'"><figcaption>'+label+' · '+e(record['profile'].get('lighting','original'))+'</figcaption><pre>'+e(json.dumps(record['metrics'],ensure_ascii=False,indent=2))+'</pre></figure>')
            body+='<div class="pair">'+''.join(figures)+'</div><h2>Diferencias (candidato menos base)</h2><pre>'+e(json.dumps(result['delta_candidate_minus_baseline'],ensure_ascii=False,indent=2))+'</pre><h2>Propuesta de exposición</h2><pre>'+e(json.dumps(result['candidate_exposure_hint'],ensure_ascii=False,indent=2))+'</pre><p>No se ejecuta ningún ajuste. Las métricas no certifican hiperrealismo.</p>'
        except (ValueError,TypeError,KeyError,OSError,AttributeError) as exc:
            body+='<p role="alert">Comparación no disponible: '+e(str(exc)[:200])+'</p>'
    return '<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>EcoRender Compare</title><style>body{font:16px system-ui;background:#101923;color:#edf5f8;margin:20px}a{color:#8cd9ec}select{max-width:100%}figure{margin:0;min-width:0}img{width:100%;height:auto}pre{white-space:pre-wrap;overflow-wrap:anywhere}.pair{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:20px}</style><a href="/">Volver al visor</a>'+body+'</html>'

class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path=="/api/reviews":
            if self.headers.get("Host")!="127.0.0.1:8788" or self.headers.get("Origin")!="http://127.0.0.1:8788" or not secrets.compare_digest(self.headers.get("X-Review-Token",""),TOKEN): self.send_error(403);return
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=12000: raise ValueError()
                data=json.dumps(save_review(json.loads(self.rfile.read(n)))).encode()
                self.send_response(201);self.send_header("Content-Type","application/json");self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(data)
            except (ValueError,TypeError,OSError,AttributeError): self.send_error(400,"Encargo no registrado")
            return
        if self.headers.get("Host")!="127.0.0.1:8788" or self.headers.get("Origin")!="http://127.0.0.1:8788" or self.path!="/manage":
            self.send_error(403);return
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=4096: raise ValueError("Solicitud invalida")
            d=parse_qs(self.rfile.read(n).decode());g=lambda k:d.get(k,[""])[0]
            if not secrets.compare_digest(g("token"),TOKEN): self.send_error(403);return
            change(g("job"),g("action"),g("name"))
            self.send_response(303);self.send_header("Location","/?state="+("trash" if g("action")=="trash" else "saved" if g("action")=="archive" else "active"));self.end_headers()
        except Exception: self.send_error(400,"Operacion no realizada")

    def do_GET(self):
        if self.headers.get("Host")!="127.0.0.1:8788":
            self.send_error(403); return
        path=urlsplit(self.path).path
        if path=="/compare":
            query=parse_qs(urlsplit(self.path).query)
            raw=comparison_page(query.get('baseline',[''])[0],query.get('candidate',[''])[0]).encode('utf-8')
            self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'");self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            return
        evidence=re.fullmatch(r"/renders/(job-[A-Za-z0-9_-]+)(?:/([A-Za-z0-9_-]{1,64}\.png))?",path)
        if evidence:
            try:
                jid,name=evidence.groups()
                revision=parse_qs(urlsplit(self.path).query).get('rev',[''])[0]
                files=render_evidence(jid,revision)
                if name:
                    import hashlib
                    if name not in files:raise ValueError()
                    f=project(jid)/name
                    if f.is_symlink():raise ValueError()
                    with f.open('rb') as stream:
                        raw=stream.read(32*1024*1024+1)
                    if hashlib.sha256(raw).hexdigest()!=files[name]:raise ValueError()
                    kind='image/png'
                else:
                    items=''.join(f'<figure><a href="/renders/{jid}/{n}?rev={revision}"><img loading="lazy" src="/renders/{jid}/{n}?rev={revision}" alt="{n}" width="640"></a><figcaption>{n} · SHA-256 {d}</figcaption></figure>' for n,d in files.items())
                    raw=('<!doctype html><meta charset="utf-8"><title>EcoBlend · Renders</title><h1>Renders de la revisión</h1><p>'+html.escape(jid)+' · '+html.escape(revision)+'</p><a href="/?job='+jid+'&amp;rev='+revision+'">Volver al modelo</a>'+(items or '<p>No hay renders verificados en esta revisión.</p>')).encode()
                    kind='text/html; charset=utf-8'
                self.send_response(200);self.send_header('Content-Type',kind);self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Content-Security-Policy',"default-src 'none'; img-src 'self'; frame-ancestors 'none'");self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
            except (OSError,ValueError,TypeError,AttributeError):self.send_error(404,'Evidencia no disponible')
            return
        if path=="/api/projects":
            data=json.dumps({"version":"0.9.26-review","projects":catalog()},ensure_ascii=False).encode()
            self.send_response(200);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data);return
        if path.startswith("/vendor/three/"):
            base=(pathlib.Path(__file__).resolve().parent.parent/"vendor"/"three").resolve()
            f=(base/path.removeprefix("/vendor/three/")).resolve()
            if not f.is_relative_to(base) or not f.is_file() or f.suffix!=".js":
                self.send_error(404);return
            data=f.read_bytes()
            self.send_response(200);self.send_header("Content-Type","text/javascript; charset=utf-8");self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data);return
        match=re.fullmatch(r"/model/(job-[A-Za-z0-9_-]+)/demo.glb",path)
        if match:
            try: f=project(match[1])/"demo.glb"
            except ValueError:self.send_error(404);return
            if f.is_symlink():self.send_error(404);return
            if not f.is_relative_to(ROOT) or not f.is_file(): self.send_error(404); return
            self.send_response(200); self.send_header("Content-Type","model/gltf-binary"); self.send_header("Cache-Control","no-store"); self.send_header("Content-Length",str(f.stat().st_size)); self.end_headers()
            with f.open("rb") as src:
                import shutil
                shutil.copyfileobj(src,self.wfile)
            return
        if path!="/": self.send_error(404); return
        jobs=sorted((p for p in ROOT.glob("job-*") if p.is_dir() and not p.is_symlink() and not (p/"demo.glb").is_symlink() and (p/"demo.glb").is_file() and p.resolve().is_relative_to(ROOT) and re.fullmatch(r"job-[A-Za-z0-9_-]+",p.name)),key=lambda p:(p/"demo.glb").stat().st_mtime,reverse=True)
        state=parse_qs(urlsplit(self.path).query).get("state",["active"])[0]
        if state not in ("active","saved","trash"):state="active"
        jobs=[p for p in jobs if metadata(p).get("state") == state]
        opts="".join(f'<option data-rev="{(p/"demo.glb").stat().st_mtime_ns}" value="/model/{p.name}/demo.glb">{html.escape(metadata(p).get("name",p.name))} ({p.name})</option>' for p in jobs)
        rows=[]
        for p in jobs:
            m=metadata(p); name=html.escape(m.get("name",p.name),quote=True)
            actions='<button name="action" value="restore">Restaurar</button>' if state=="trash" else '<button name="action" value="archive">Guardar / archivar</button><button name="action" value="trash">Papelera</button><button name="action" value="restore">Activar</button>'
            rows.append(f'<form action="/manage" method="post"><input type="hidden" name="token" value="{TOKEN}"><input type="hidden" name="job" value="{p.name}"><input name="name" maxlength="100" value="{name}"><button name="action" value="rename">Renombrar</button>{actions}</form>')
        manager='<details><summary>Administrar proyectos</summary><a href="/?state=active">Activos</a> · <a href="/?state=saved">Guardados</a> · <a href="/?state=trash">Papelera</a><p>Estado: '+state+' · Los archivos originales se conservan; la papelera solo cambia su estado.</p>'+''.join(rows)+'</details>'
        from integral_view_linux import page
        body=page(opts,manager,TOKEN)
        data=body.encode()
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Cache-Control","no-store"); self.send_header("X-Frame-Options","DENY"); self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob:; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(data)
if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",8788),Handler)
    webbrowser.open("http://127.0.0.1:8788/")
    server.serve_forever()
