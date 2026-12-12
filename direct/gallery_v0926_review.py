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
            f=(ROOT/match[1]/"demo.glb").resolve()
            if not f.is_relative_to(ROOT) or not f.is_file(): self.send_error(404); return
            self.send_response(200); self.send_header("Content-Type","model/gltf-binary"); self.send_header("Cache-Control","no-store"); self.send_header("Content-Length",str(f.stat().st_size)); self.end_headers()
            with f.open("rb") as src:
                import shutil
                shutil.copyfileobj(src,self.wfile)
            return
        if path!="/": self.send_error(404); return
        jobs=sorted((p for p in ROOT.glob("job-*") if p.is_dir() and (p/"demo.glb").is_file() and p.resolve().is_relative_to(ROOT) and re.fullmatch(r"job-[A-Za-z0-9_-]+",p.name)),key=lambda p:(p/"demo.glb").stat().st_mtime,reverse=True)
        state=parse_qs(urlsplit(self.path).query).get("state",["active"])[0]
        if state not in ("active","saved","trash"):state="active"
        jobs=[p for p in jobs if metadata(p).get("state") == state]
        opts="".join(f'<option value="/model/{p.name}/demo.glb">{html.escape(metadata(p).get("name",p.name))} ({p.name})</option>' for p in jobs)
        rows=[]
        for p in jobs:
            m=metadata(p); name=html.escape(m.get("name",p.name),quote=True)
            actions='<button name="action" value="restore">Restaurar</button>' if state=="trash" else '<button name="action" value="archive">Guardar / archivar</button><button name="action" value="trash">Papelera</button><button name="action" value="restore">Activar</button>'
            rows.append(f'<form action="/manage" method="post"><input type="hidden" name="token" value="{TOKEN}"><input type="hidden" name="job" value="{p.name}"><input name="name" maxlength="100" value="{name}"><button name="action" value="rename">Renombrar</button>{actions}</form>')
        manager='<details><summary>Administrar proyectos</summary><a href="/?state=active">Activos</a> · <a href="/?state=saved">Guardados</a> · <a href="/?state=trash">Papelera</a><p>Estado: '+state+' · Los archivos originales se conservan; la papelera solo cambia su estado.</p>'+''.join(rows)+'</details>'
        body=r"""<!doctype html><html lang="es"><meta charset="utf-8"><title>EcoBlend Studio 0.9.26-review</title><style>body{background:#101923;color:#e8f1f7;font:16px system-ui;margin:24px}main{display:grid;grid-template-columns:3fr 1fr;gap:20px}#view{height:72vh;background:#1e2b38}aside{background:#1e2b38;padding:16px;overflow:auto}button,select{padding:10px;margin:6px}pre{white-space:pre-wrap}canvas{display:block}</style><h1>EcoBlend | Studio 0.9.26-review</h1><a href="http://127.0.0.1:8787/">Panel de control</a> MANAGER <p>Vista 3D bajo demanda</p><select id="jobs">OPTIONS</select><label><input type="checkbox" id="follow" checked> Seguir ultimo modelo</label><button id="latest">Ir al ultimo</button><p id="activeModel" role="status"></p><button id="fit">Encuadrar</button><button id="walk">Recorrer vivienda</button><button id="shot">Captura PNG</button><span id="walkhelp"></span><button id="roof">Cubierta visible</button><button id="tiles">Tejas: visibles</button><button id="wood">Madera: visible</button><button id="opaque">Tejas: transparencia</button><select id="roofFilter"><option value="">Todas las cubiertas</option></select><button id="top">Superior</button><button id="front">Frontal</button><button id="side">Lateral</button><button id="iso">Isometrica</button><a href="http://127.0.0.1:8789/">Reality Painter</a><button id="grid">Cuadricula</button><button id="wire">Malla</button><a href="/" style="color:#8ee">Actualizar proyectos</a><main><div id="view"></div><aside><h2>Objetos</h2><div id="objects"></div><h2>Inspector</h2><pre id="info">Selecciona una pieza</pre><label>Correccion solicitada<br><textarea id="review" rows="5" style="width:95%" maxlength="2000"></textarea></label><button id="copyReview">Copiar encargo de revision</button><button id="sendReview">Guardar encargo local</button><p>El envio remoto a ChatGPT aun no esta conectado.</p><p id="reviewStatus"></p></aside></main><p>Arrastra para rotar; rueda para acercar; clic sobre una pieza para inspeccionarla. Revision visual; las correcciones se copian a ChatGPT. No modifica el CAD.</p><script type="importmap">{"imports":{"three":"/vendor/three/build/three.module.js","three/addons/":"/vendor/three/examples/jsm/"}}</script><script type="module">
import * as T from 'three';import {OrbitControls} from 'three/addons/controls/OrbitControls.js';import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const el=document.querySelector('#view'),sel=document.querySelector('#jobs'),info=document.querySelector('#info'),list=document.querySelector('#objects');const scene=new T.Scene();scene.background=new T.Color(0x253341);const reviewMode=new URLSearchParams(location.search).get('review')==='ortho';
let reviewCamera=null;
const camera=new T.PerspectiveCamera(45,1,.001,100000);const renderer=new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true,powerPreference:'low-power'});el.append(renderer.domElement);const controls=new OrbitControls(camera,renderer.domElement);scene.add(new T.HemisphereLight(0xffffff,0x657080,1.0));const light=new T.DirectionalLight(0xffffff,1.2);light.position.set(4,8,5);scene.add(light);let grid=new T.GridHelper(10,10);scene.add(grid);let model,meshes=[],helper,seq=0,wire=false,selected=null;
function reviewFrame(b,c,s,dir){
  const d=dir.clone().normalize();
  if(d.y>.9999)d.set(0,1,0);
  const cam=new T.OrthographicCamera(-1,1,1,-1,s/10000,s*5);
  if(d.y===1)cam.up.set(0,0,-1);
  cam.position.copy(c).addScaledVector(d,2*s);
  cam.lookAt(c);
  cam.updateMatrixWorld(true);
  const extent=new T.Box3();
  for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){
    extent.expandByPoint(new T.Vector3(x,y,z).applyMatrix4(cam.matrixWorldInverse));
  }
  const size=extent.getSize(new T.Vector3());
  const ratio=el.clientWidth/Math.max(el.clientHeight,1);
  const h=.56*Math.max(size.y,size.x/ratio,.0001);
  cam.left=-h*ratio;cam.right=h*ratio;cam.top=h;cam.bottom=-h;
  cam.updateProjectionMatrix();
  grid.visible=false;
  reviewCamera=cam;
  el.dataset.projection='ortho';
}
function fit(direction=new T.Vector3(1,.8,1)){stopWalk();if(!model)return;const b=new T.Box3().setFromObject(model),c=b.getCenter(new T.Vector3()),s=Math.max(b.getSize(new T.Vector3()).length(),.01);if(reviewMode)reviewFrame(b,c,s,direction.isVector3?direction:new T.Vector3(1,1,1));controls.target.copy(c);camera.position.copy(c).add((direction.isVector3?direction:new T.Vector3(1,.8,1)).normalize().multiplyScalar(s*1.6));camera.near=s/10000;camera.far=s*100;camera.updateProjectionMatrix();controls.update();grid.scale.setScalar(s/8);draw();}
function select(m){selected=m;if(helper)scene.remove(helper);helper=new T.BoxHelper(m,0xffcc44);scene.add(helper);draw();const b=new T.Box3().setFromObject(m);info.textContent=JSON.stringify({nombre:m.name,dimensiones:b.getSize(new T.Vector3()).toArray(),posicion:m.getWorldPosition(new T.Vector3()).toArray(),vertices:m.geometry.attributes.position.count,materiales:[m.material].flat().map(x=>x.name)},null,2);}
function load(){selected=null;stopWalk();const n=++seq;if(!sel.value){info.textContent='No hay GLB disponibles';return;}const target=sel.value;document.querySelector('#activeModel').textContent='Cargando '+sel.selectedOptions[0].textContent;new GLTFLoader().load(target,g=>{if(n!==seq)return;if(model){scene.remove(model);model.traverse(o=>{if(o.isMesh){o.geometry.dispose();[o.material].flat().forEach(m=>{for(const v of Object.values(m))if(v&&v.isTexture)v.dispose();m.dispose();});}});}if(helper)scene.remove(helper);model=g.scene;scene.add(model);document.querySelector('#roof').textContent='Cubierta visible';meshes=[];list.replaceChildren();document.querySelector('#roofFilter').replaceChildren(new Option('Todas las cubiertas',''));model.traverse(o=>{if(o.isMesh){meshes.push(o);const btn=document.createElement('button');btn.textContent=o.name||'Pieza '+meshes.length;btn.onclick=()=>select(o);list.append(btn);}});const ids=[...new Set(meshes.map(m=>m.name.match(/^T\d+_/ )?.[0].slice(0,-1)).filter(Boolean))].sort();ids.forEach(id=>document.querySelector('#roofFilter').add(new Option(id,id)));tileOn=true;woodOn=true;opaque=false;applyRoofLayers();info.textContent=meshes.length+' mallas';document.querySelector('#activeModel').textContent='Mostrando '+sel.selectedOptions[0].textContent+' | '+meshes.length+' mallas';fit();},undefined,e=>{if(n!==seq)return;info.textContent='Error cargando GLB: '+e;document.querySelector('#activeModel').textContent='No se cargo '+target+'; se conserva la vista anterior.';lastRevision=null;});}
let tileOn=true,woodOn=true,opaque=false;
function applyRoofLayers(){const filter=document.querySelector('#roofFilter').value;for(const m of meshes){const tile=/^T\d+_[SNWE]_P\d+/.test(m.name),wood=/^T\d+_(?:[SNWE]_W|WMAIN_)\d+/.test(m.name);if(!tile&&!wood)continue;m.visible=(!filter||m.name.startsWith(filter+'_'))&&(tile?tileOn:woodOn);if(tile){for(const mat of [m.material].flat()){mat.transparent=!opaque;mat.opacity=opaque?1:.52;mat.depthWrite=opaque;mat.needsUpdate=true;}}}document.querySelector('#tiles').textContent='Tejas: '+(tileOn?'visibles':'ocultas');document.querySelector('#wood').textContent='Madera: '+(woodOn?'visible':'oculta');document.querySelector('#opaque').textContent=opaque?'Tejas: opacas':'Tejas: transparencia';draw();}
document.querySelector('#tiles').onclick=()=>{tileOn=!tileOn;applyRoofLayers();};
document.querySelector('#wood').onclick=()=>{woodOn=!woodOn;applyRoofLayers();};
document.querySelector('#opaque').onclick=()=>{opaque=!opaque;applyRoofLayers();};
document.querySelector('#roofFilter').onchange=applyRoofLayers;
document.querySelector('#roof').onclick=()=>{if(!model)return;const roof=[];model.traverse(o=>{if(/^C01($|[_.-])/.test(o.name))roof.push(o);});if(!roof.length){info.textContent='Este proyecto no tiene cubierta identificada';return;}const visible=!roof[0].visible;roof.forEach(o=>o.visible=visible);document.querySelector('#roof').textContent=visible?'Cubierta visible':'Cubierta oculta';draw();};
document.querySelector('#top').onclick=()=>fit(new T.Vector3(0,1,.001));document.querySelector('#front').onclick=()=>fit(new T.Vector3(0,0,1));document.querySelector('#side').onclick=()=>fit(new T.Vector3(1,0,0));document.querySelector('#iso').onclick=()=>fit();

let walking=false, keys=new Set(), walls=[], last=0, walkSeq=0, bounds=null;
const canvas=renderer.domElement, help=document.querySelector('#walkhelp');
function stopWalk(){if(!walking)return;walking=false;walkSeq++;keys.clear();controls.enabled=true;help.textContent='';document.querySelector('#walk').textContent='Recorrer vivienda';if(document.pointerLockElement===canvas)document.exitPointerLock();}
function blocked(x,z){
  if(!bounds||x<bounds.min.x-3||x>bounds.max.x+3||z<bounds.min.z-3||z>bounds.max.z+3)return true;
  return walls.some(b=>x>b.min.x-.22&&x<b.max.x+.22&&z>b.min.z-.22&&z<b.max.z+.22);
}
function move(dx,dz){let p=camera.position;if(!blocked(p.x+dx,p.z))p.x+=dx;if(!blocked(p.x,p.z+dz))p.z+=dz;}
function frame(now,token){if(!walking||token!==walkSeq)return;const dt=Math.min(.04,(now-last)/1000);last=now;
  const forward=new T.Vector3();camera.getWorldDirection(forward);forward.y=0;forward.normalize();const right=new T.Vector3(-forward.z,0,forward.x);
  const v=new T.Vector3();if(keys.has('KeyW')||keys.has('ArrowUp'))v.add(forward);if(keys.has('KeyS')||keys.has('ArrowDown'))v.sub(forward);if(keys.has('KeyD')||keys.has('ArrowRight'))v.add(right);if(keys.has('KeyA')||keys.has('ArrowLeft'))v.sub(right);
  if(v.lengthSq()){v.normalize().multiplyScalar(dt*1.8);move(v.x,v.z);draw();}requestAnimationFrame(t=>frame(t,token));}
document.querySelector('#walk').onclick=()=>{
 if(walking){fit();return;}if(!model)return;
 const boxes=[];let floor=null;
 model.updateMatrixWorld(true);
 model.traverse(o=>{if(o.isMesh){const b=new T.Box3().setFromObject(o);let p=o, id='';while(p&&p!==model){if(/^(F0[1-4]|M\d{2,4}|P01)(?:$|[_.-])/.test(p.name)){id=p.name;break;}p=p.parent;}if(/^P01(?:$|[_.-])/.test(id))floor=b;if(/^(F0[1-4]|M\d{2,4})/.test(id))boxes.push(b);}});
 if(!floor||!boxes.length){info.textContent='Recorrido disponible solo en arquitectura EcoBlend con identificadores de piso y muros.';return;}
 const ground=floor.max.y;bounds=floor;walls=boxes.filter(b=>b.min.y<ground+1.75&&b.max.y>ground+.12);
 const c=floor.getCenter(new T.Vector3());let start=null;
 for(let x=floor.min.x+.5;x<floor.max.x-.4&&!start;x+=.4)for(let z=floor.min.z+.5;z<floor.max.z-.4;z+=.4)if(!blocked(x,z)){start=new T.Vector3(x,ground+1.65,z);break;}
 if(!start){info.textContent='No se encontro posicion libre';return;}
 if(helper){scene.remove(helper);helper.geometry.dispose();helper.material.dispose();helper=null;}
 controls.enabled=false;camera.position.copy(start);camera.rotation.order='YXZ';camera.lookAt(c.x,ground+1.65,c.z);camera.near=.03;camera.far=300;camera.updateProjectionMatrix();walking=true;last=performance.now();keys.clear();document.querySelector('#walk').textContent='Salir del recorrido';help.textContent='WASD o flechas · clic en visor para mirar · Esc para salir';draw();const token=++walkSeq;requestAnimationFrame(t=>frame(t,token));
};
canvas.addEventListener('click',()=>{if(walking&&document.pointerLockElement!==canvas){try{const p=canvas.requestPointerLock();if(p&&p.catch)p.catch(()=>{help.textContent='No se pudo capturar el raton; vuelva a hacer clic.';});}catch(e){help.textContent='Captura de raton no disponible';}}});
document.addEventListener('mousemove',e=>{if(!walking||document.pointerLockElement!==canvas)return;camera.rotation.y-=e.movementX*.002;camera.rotation.x=Math.max(-1.45,Math.min(1.45,camera.rotation.x-e.movementY*.002));draw();});
document.addEventListener('keydown',e=>{if(!walking)return;if(e.code==='Escape'){fit();return;}if(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(e.code)){e.preventDefault();keys.add(e.code);}});
document.addEventListener('keyup',e=>keys.delete(e.code));window.addEventListener('blur',()=>keys.clear());document.addEventListener('pointerlockchange',()=>{if(walking&&document.pointerLockElement!==canvas)fit();});
document.querySelector('#shot').onclick=()=>{draw();canvas.toBlob(blob=>{if(!blob)return;const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='ecoblend-captura.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);},'image/png');};

document.querySelector('#copyReview').onclick=async()=>{const status=document.querySelector('#reviewStatus');const note=document.querySelector('#review').value.trim();if(!selected||!note){status.textContent='Selecciona una pieza y escribe el cambio.';return;}const payload={action:'review_request',project:sel.value.split('/')[2],piece:selected.name,request:note,units:'m',bounds:new T.Box3().setFromObject(selected).getSize(new T.Vector3()).toArray()};try{await navigator.clipboard.writeText(JSON.stringify(payload,null,2));status.textContent='Copiado. Pegalo en ChatGPT para preparar una revision CAD.';}catch(e){status.textContent='No se pudo copiar; copia el texto manualmente.';document.querySelector('#review').value=JSON.stringify(payload,null,2);}};
document.querySelector('#sendReview').onclick=async()=>{const status=document.querySelector('#reviewStatus'),button=document.querySelector('#sendReview'),note=document.querySelector('#review').value.trim();if(!model||!note||!sel.value){status.textContent='Carga un modelo y escribe el cambio.';return;}button.disabled=true;try{const project=sel.value.split('/')[2],data=await (await fetch('/api/projects',{cache:'no-store'})).json(),row=data.projects.find(r=>r.id===project);if(!row||row.revision!==lastRevision)throw Error('Modelo sin revision confirmada; recarga el visor');const res=await fetch('/api/reviews',{method:'POST',headers:{'Content-Type':'application/json','X-Review-Token':'REVIEW_TOKEN'},body:JSON.stringify({project,revision:lastRevision,piece:selected?selected.name:'__MODEL__',request:note})});if(!res.ok)throw Error('No registrado');const result=await res.json();status.textContent='Guardado localmente: '+result.id+' | Pendiente de ChatGPT';}catch(e){status.textContent=e.message;}finally{button.disabled=false;}};
const query=new URLSearchParams(location.search),wanted=query.get('job'),follow=document.querySelector('#follow');let lastRevision=null,polling=false;
const activeCatalog=!query.get('state')||query.get('state')==='active';
if(wanted||!activeCatalog)follow.checked=false;
if(wanted&&[...sel.options].some(o=>o.value==='/model/'+wanted+'/demo.glb'))sel.value='/model/'+wanted+'/demo.glb';
async function refreshProjects(force=false){
 if(polling||!activeCatalog)return;polling=true;
 try{
  const res=await fetch('/api/projects',{cache:'no-store'});if(!res.ok)throw Error('catalogo');
  const data=await res.json(),rows=data.projects,previous=sel.value;
  const chosen=(follow.checked||force)?rows[0]:rows.find(r=>'/model/'+r.id+'/demo.glb'===previous);
  const draft=document.querySelector('#review').value.trim();
  if((follow.checked||force)&&draft&&!force){follow.checked=false;document.querySelector('#reviewStatus').textContent='Seguimiento pausado: hay una revision escrita.';return;}
  sel.replaceChildren(...rows.map(r=>new Option(r.name+' ('+r.id+')','/model/'+r.id+'/demo.glb')));
  if(!chosen){sel.selectedIndex=-1;return;}
  sel.value='/model/'+chosen.id+'/demo.glb';
  if(sel.value!==previous||chosen.revision!==lastRevision){lastRevision=chosen.revision;load();}
 }catch(e){document.querySelector('#activeModel').textContent='No se pudo consultar el catalogo; se conserva el modelo.';}finally{polling=false;}
}
document.querySelector('#latest').onclick=()=>{follow.checked=true;refreshProjects(true);};
follow.onchange=()=>{if(follow.checked)refreshProjects();};
sel.onchange=()=>{follow.checked=false;lastRevision=null;load();};
if(activeCatalog)setInterval(()=>{if(!document.hidden&&follow.checked&&!walking)refreshProjects();},3000);document.querySelector('#fit').onclick=fit;document.querySelector('#grid').onclick=()=>{grid.visible=!grid.visible;draw();};document.querySelector('#wire').onclick=()=>{wire=!wire;meshes.forEach(m=>[m.material].flat().forEach(x=>x.wireframe=wire));draw();};renderer.domElement.addEventListener('dblclick',e=>{const r=renderer.domElement.getBoundingClientRect(),p=new T.Vector2((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1),ray=new T.Raycaster();ray.setFromCamera(p,camera);const h=ray.intersectObjects(meshes,false);if(h.length&&!walking){const hit=h.find(v=>v.object.visible);if(hit)select(hit.object)};});function draw(){const w=el.clientWidth,h=el.clientHeight;if(renderer.domElement.width!==w||renderer.domElement.height!==h){renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();}renderer.render(scene,reviewCamera||camera);}controls.addEventListener("change",draw);new ResizeObserver(draw).observe(el);if(activeCatalog&&follow.checked)refreshProjects();else load();draw();
</script></html>""".replace("OPTIONS",opts).replace("MANAGER",manager).replace("REVIEW_TOKEN",TOKEN)
        data=body.encode()
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Cache-Control","no-store"); self.send_header("X-Frame-Options","DENY"); self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(data)
if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",8788),Handler)
    webbrowser.open("http://127.0.0.1:8788/")
    server.serve_forever()
