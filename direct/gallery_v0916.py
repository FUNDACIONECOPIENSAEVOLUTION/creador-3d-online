"""Read-only local project gallery; serves only generated GLB files."""
import html, pathlib, re, json, webbrowser, secrets, threading, os, struct, hashlib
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
def verified_coordination_report(p,name):
    manifest=p/"coordination_snapshot.json"
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size>16000: raise ValueError("Missing revision snapshot")
    meta=json.loads(manifest.read_text(encoding="utf8"))
    if meta.get("schema")!=1: raise ValueError("Invalid snapshot")
    hashes=meta["sha256"]
    for filename in ("cad_meshes.json","demo.FCStd","demo.glb",name):
        f=p/filename
        if f.is_symlink() or not f.is_file(): raise ValueError("Missing revision file")
        h=hashlib.sha256()
        with f.open("rb") as stream:
            for chunk in iter(lambda:stream.read(1048576),b""):h.update(chunk)
        if h.hexdigest()!=hashes.get(filename): raise ValueError("Revision changed")
    return hashes["cad_meshes.json"]
class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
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
            data=json.dumps({"version":"0.9.16","projects":catalog()},ensure_ascii=False).encode()
            self.send_response(200);self.send_header("Content-Type","application/json; charset=utf-8");self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data);return
        clash=re.fullmatch(r"/api/(clashes|clearance|construction-grid|stair-clashes|stair-headroom)/(job-[A-Za-z0-9_-]+)",path)
        if clash:
            try:
                p=project(clash[2]); filename={"clashes":"mep_host_clashes.json","clearance":"mep_clearance.json","construction-grid":"grid_references.json","stair-clashes":"stair_coordination.json","stair-headroom":"stair_headroom.json"}[clash[1]]; f=p/filename
                if f.is_symlink() or not f.is_file() or f.stat().st_size>2000000: raise ValueError("Report unavailable")
                revision=verified_coordination_report(p,filename)
                report=json.loads(f.read_text(encoding="utf8"))
                report["cad_revision"]=revision
                if report.get("scope")!=({"clashes":"route_envelopes_vs_architectural_solids","clearance":"explicit_route_envelope_pairs_only","construction-grid":"orthogonal_reference_datums","stair-clashes":"solid_stair_envelope_vs_modeled_components","stair-headroom":"explicit_vertical_tread_clearance_envelopes"}[clash[1]]) or report.get("units")!="mm": raise ValueError("Invalid scope")
                data=json.dumps(report,allow_nan=False).encode("utf8")
            except (OSError,ValueError,TypeError,AttributeError,KeyError):
                self.send_error(404);return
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
        body=r"""<!doctype html><html lang="es"><meta charset="utf-8"><title>EcoBlend Studio 0.9.16</title><style>body{background:#101923;color:#e8f1f7;font:16px system-ui;margin:24px}main{display:grid;grid-template-columns:3fr 1fr;gap:20px}#view{height:72vh;background:#1e2b38}aside{background:#1e2b38;padding:16px;overflow:auto}button,select{padding:10px;margin:6px}pre{white-space:pre-wrap}canvas{display:block}</style><h1>EcoBlend | Studio 0.9.16</h1><a href="http://127.0.0.1:8787/">Panel de control</a> MANAGER <p>Vista 3D bajo demanda</p><select id="jobs">OPTIONS</select><label><input type="checkbox" id="follow" checked> Seguir ultimo modelo</label><button id="latest">Ir al ultimo</button><p id="activeModel" role="status"></p><button id="fit">Encuadrar</button><button id="walk">Recorrer vivienda</button><button id="shot">Captura PNG</button><span id="walkhelp"></span><div id="walkpad" hidden style="touch-action:none"><button data-key="KeyW">Avanzar</button><button data-key="KeyA">Izquierda</button><button data-key="KeyS">Retroceder</button><button data-key="KeyD">Derecha</button><button id="lookLeft">Girar izquierda</button><button id="lookRight">Girar derecha</button></div><button id="roof">Cubierta visible</button><button id="tiles">Tejas: visibles</button><button id="wood">Madera: visible</button><button id="opaque">Tejas: transparencia</button><select id="roofFilter"><option value="">Todas las cubiertas</option></select><button id="top">Superior</button><button id="front">Frontal</button><button id="side">Lateral</button><button id="iso">Isometrica</button><a href="http://127.0.0.1:8789/">Reality Painter</a><button id="grid">Cuadricula</button><button id="wire">Malla</button><a href="/" style="color:#8ee">Actualizar proyectos</a><main><div id="view"></div><aside><details id="constructionGridPanel" hidden><summary>Ejes constructivos CAD</summary><label><input type="checkbox" id="constructionGridVisible"> Mostrar ejes</label><p id="constructionGridStatus"></p><pre id="constructionGridList"></pre></details><details id="levelPanel" hidden open><summary>Niveles constructivos</summary><label>Planta <select id="levelFilter"><option value="">Todos los niveles</option></select></label><label><input type="checkbox" id="unassignedLevels" checked> Mostrar componentes sin nivel asignado</label><p>Filtro de inspeccion, no recorrido multinivel.</p></details><details id="disciplinePanel" hidden open><summary>Capas de instalaciones</summary><div id="disciplines"></div><button id="showDisciplines">Mostrar todas</button></details><details id="headroomPanel" hidden open><summary>Altura libre de escaleras</summary><p id="headroomStatus"></p><div id="headroomRows"></div><button id="clearHeadroom">Quitar indicador</button></details><details id="stairClashPanel" hidden open><summary>Coordinacion de escaleras</summary><p id="stairClashStatus"></p><div id="stairClashRows"></div><button id="clearStairClash">Quitar indicador</button></details><details id="clashPanel" hidden open><summary>Interferencias CAD</summary><p id="clashStatus"></p><div id="clashRows"></div><button id="clearClash">Quitar indicador</button></details><details id="sectionPanel" hidden><summary>Cortes e inspeccion</summary><label><input id="sectionEnabled" type="checkbox"> Activar corte visual</label><select id="sectionAxis"><option value="x">Eje X</option><option value="y">Altura Y (visor)</option><option value="z">Eje Z (visor)</option></select><label>Posicion <input id="sectionPosition" type="range" min="0" max="100" value="50"></label><label><input id="sectionReverse" type="checkbox"> Invertir lado</label><label><input id="ghostArchitecture" type="checkbox"> Arquitectura transparente</label><button id="resetSection">Restaurar vista</button><p>Solo inspeccion visual; no modifica CAD ni colisiones.</p></details><details id="clearancePanel" hidden><summary>Separaciones BIM</summary><p id="clearanceStatus"></p><div id="clearanceRows"></div></details><h2>Objetos</h2><div id="objects"></div><h2>Inspector</h2><pre id="info">Selecciona una pieza</pre><label>Correccion solicitada<br><textarea id="review" rows="5" style="width:95%" maxlength="2000"></textarea></label><button id="copyReview">Copiar encargo de revision</button><p id="reviewStatus"></p></aside></main><p>Arrastra para rotar; rueda para acercar; clic sobre una pieza para inspeccionarla. Revision visual; las correcciones se copian a ChatGPT. No modifica el CAD.</p><script type="importmap">{"imports":{"three":"/vendor/three/build/three.module.js","three/addons/":"/vendor/three/examples/jsm/"}}</script><script type="module">
import * as T from 'three';import {OrbitControls} from 'three/addons/controls/OrbitControls.js';import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const el=document.querySelector('#view'),sel=document.querySelector('#jobs'),info=document.querySelector('#info'),list=document.querySelector('#objects');const scene=new T.Scene();scene.background=new T.Color(0x253341);const perspective=new T.PerspectiveCamera(45,1,.001,100000),ortho=new T.OrthographicCamera(-1,1,1,-1,.001,100000);let camera=perspective,orthoSpan=1;const renderer=new T.WebGLRenderer({antialias:false,preserveDrawingBuffer:true,powerPreference:'low-power'});el.append(renderer.domElement);const controls=new OrbitControls(camera,renderer.domElement);scene.add(new T.HemisphereLight(0xffffff,0x657080,1.0));const light=new T.DirectionalLight(0xffffff,1.2);light.position.set(4,8,5);scene.add(light);let grid=new T.GridHelper(10,10);scene.add(grid);let model,meshes=[],helper,seq=0,wire=false,selected=null;
function fit(direction=new T.Vector3(1,.8,1),technical=false){stopWalk();if(!model)return;const b=new T.Box3().setFromObject(model),c=b.getCenter(new T.Vector3()),s=Math.max(b.getSize(new T.Vector3()).length(),.01);camera=technical?ortho:perspective;controls.object=camera;camera.up.set(0,1,0);camera.zoom=1;orthoSpan=s*1.15;updateProjection();controls.target.copy(c);camera.position.copy(c).add((direction.isVector3?direction:new T.Vector3(1,.8,1)).normalize().multiplyScalar(s*1.6));camera.near=s/10000;camera.far=s*100;camera.updateProjectionMatrix();controls.update();grid.scale.setScalar(s/8);draw();}
function select(m){selected=m;if(helper)scene.remove(helper);helper=new T.BoxHelper(m,0xffcc44);scene.add(helper);draw();const b=new T.Box3().setFromObject(m);info.textContent=JSON.stringify({nombre:m.name,sistema:discipline(m),rol:m.userData?.eco_geometry_role??null,nivel:levelData(m),dimensiones:b.getSize(new T.Vector3()).toArray(),posicion:m.getWorldPosition(new T.Vector3()).toArray(),vertices:m.geometry.attributes.position.count,materiales:[m.material].flat().map(x=>x.name)},null,2);}
let loadedCaptureModel=null;
const layerLabels={architecture:"Arquitectura",structure:"Estructura",cold_water:"Agua fria",hot_water:"Agua caliente",sanitary:"Saneamiento",stormwater:"Aguas lluvias",electric:"Electricidad",electric_conduit:"Canalizaciones",electric_conductor:"Conductores",fire_water:"Red contra incendios",fire_alarm:"Alarmas",ventilation:"Ventilacion",smoke_extract:"Extraccion de humo",data:"Comunicaciones",gas:"Gas",grounding:"Puesta a tierra",irrigation:"Riego",emergency_lighting:"Iluminacion de emergencia",sanitary_vent:"Ventilacion sanitaria"};
function discipline(o){for(let p=o;p&&p!==model;p=p.parent){const k=p.userData?.eco_system;if(typeof k==="string"&&Object.hasOwn(layerLabels,k))return k;}return null;}
const disabledDisciplines=new Set();
function levelData(o){for(let p=o;p&&p!==model;p=p.parent){if(typeof p.userData?.eco_level_id==="string")return {id:p.userData.eco_level_id,elevation:p.userData.eco_level_elevation_m};}return null;}
function effectiveVisible(o){for(let p=o;p;p=p.parent){if(!p.visible)return false;if(p===model)break;}return true;}
function applyInspectionFilters(){
 const level=document.querySelector('#levelFilter').value,unassigned=document.querySelector('#unassignedLevels').checked;
 const filter=document.querySelector('#roofFilter').value;
 for(const m of meshes){
  const tile=/^T\d+_[SNWE]_P\d+/.test(m.name),wood=/^T\d+_(?:[SNWE]_W|WMAIN_)\d+/.test(m.name);
  const roofOk=(!tile&&!wood)||((!filter||m.name.startsWith(filter+'_'))&&(tile?tileOn:woodOn));
  const data=levelData(m),levelOk=data?(!level||data.id===level):unassigned;
  m.visible=roofOk&&levelOk&&!disabledDisciplines.has(discipline(m));
 }
 if(helper)helper.visible=!!selected&&effectiveVisible(selected);
 clearClash();draw();
}
function rebuildLevels(){
 const panel=document.querySelector('#levelPanel'),filter=document.querySelector('#levelFilter');
 filter.replaceChildren(new Option('Todos los niveles',''));
 const levels=new Map();for(const m of meshes){const data=levelData(m);if(data)levels.set(data.id,data.elevation);}
 for(const [id,elevation] of [...levels].sort((a,b)=>(a[1]??0)-(b[1]??0)||a[0].localeCompare(b[0])))filter.add(new Option(id+(Number.isFinite(elevation)?' · '+elevation+' m':''),id));
 panel.hidden=!levels.size;document.querySelector('#unassignedLevels').checked=true;
}
document.querySelector('#levelFilter').onchange=()=>{stopWalk();applyInspectionFilters();};
document.querySelector('#unassignedLevels').onchange=()=>{stopWalk();applyInspectionFilters();};
function rebuildDisciplines(){disabledDisciplines.clear();const panel=document.querySelector("#disciplinePanel"),host=document.querySelector("#disciplines");host.replaceChildren();const groups=new Map();for(const m of meshes){const k=discipline(m);if(k){if(!groups.has(k))groups.set(k,[]);groups.get(k).push(m);}}panel.hidden=![...groups.keys()].some(k=>k!=="architecture");if(panel.hidden)return;for(const [k,items] of groups){const label=document.createElement("label"),input=document.createElement("input");input.type="checkbox";input.checked=true;input.onchange=()=>{if(input.checked)disabledDisciplines.delete(k);else disabledDisciplines.add(k);applyInspectionFilters();};label.append(input,document.createTextNode(layerLabels[k]+" ("+items.length+")"));host.append(label,document.createElement("br"));}document.querySelector("#showDisciplines").onclick=()=>{for(const input of host.querySelectorAll("input")){input.checked=true;input.onchange();}};}
const sectionPlane=new T.Plane();
const sectionControls=['sectionEnabled','sectionAxis','sectionPosition','sectionReverse','ghostArchitecture'];
const ghostMaterials=new Map();
function restoreGhost(){
 for(const [mesh,entry] of ghostMaterials){mesh.material=entry.original;for(const mat of entry.copies)mat.dispose();}
 ghostMaterials.clear();
}
function resetSection(){
 renderer.clippingPlanes=[];restoreGhost();
 document.querySelector('#sectionEnabled').checked=false;
 document.querySelector('#sectionReverse').checked=false;
 document.querySelector('#ghostArchitecture').checked=false;
 document.querySelector('#sectionPosition').value='50';
 draw();
}
function updateSection(){
 if(!model||!loadedCaptureModel||loadedCaptureModel.path!==sel.value)return;
 const enabled=document.querySelector('#sectionEnabled').checked,ghost=document.querySelector('#ghostArchitecture').checked;
 const axis=document.querySelector('#sectionAxis').value;
 if(enabled){
  const b=new T.Box3().setFromObject(model),t=Number(document.querySelector('#sectionPosition').value)/100;
  const sign=document.querySelector('#sectionReverse').checked?-1:1;
  const normal=new T.Vector3();normal[axis]=sign;
  sectionPlane.set(normal,-sign*(b.min[axis]+t*(b.max[axis]-b.min[axis])));
  renderer.clippingPlanes=[sectionPlane];
 }else renderer.clippingPlanes=[];
 if(!ghost)restoreGhost();
 else for(const mesh of meshes){
  if(discipline(mesh)!=='architecture'||ghostMaterials.has(mesh))continue;
  const original=mesh.material,copies=[original].flat().map(m=>{const copy=m.clone();copy.transparent=true;copy.opacity=.18;copy.depthWrite=false;return copy;});
  ghostMaterials.set(mesh,{original,copies});mesh.material=Array.isArray(original)?copies:copies[0];
 }
 draw();
}
for(const id of sectionControls)document.querySelector('#'+id).addEventListener('input',updateSection);
document.querySelector('#resetSection').onclick=resetSection;
let clashMarker=null;
function cadPoint(p){return new T.Vector3(p[0]/1000,p[2]/1000,-p[1]/1000);}
function clearClash(){if(clashMarker){scene.remove(clashMarker);clashMarker.geometry.dispose();clashMarker.material.dispose();clashMarker=null;}draw();}
document.querySelector('#clearClash').onclick=clearClash;
function cadId(o){for(let p=o;p&&p!==model;p=p.parent){if(typeof p.userData?.eco_cad_id==='string')return p.userData.eco_cad_id;}return null;}
async function loadClashes(target,n,stairs=false,headroom=false){
 const panel=document.querySelector(headroom?'#headroomPanel':stairs?'#stairClashPanel':'#clashPanel'),status=document.querySelector(headroom?'#headroomStatus':stairs?'#stairClashStatus':'#clashStatus'),rows=document.querySelector(headroom?'#headroomRows':stairs?'#stairClashRows':'#clashRows');
 try{
  const id=target.split('/')[2],res=await fetch((headroom?'/api/stair-headroom/':stairs?'/api/stair-clashes/':'/api/clashes/')+encodeURIComponent(id),{cache:'no-store'});
  if(n!==seq)return;
  if(!res.ok){panel.hidden=false;status.textContent='Informe CAD no disponible; no implica ausencia de conflictos.';return;}
  const report=await res.json();if(n!==seq||loadedCaptureModel?.path!==target)return;
  const revision=report.cad_revision;
  if(typeof revision!=='string'||!meshes.every(m=>{for(let p=m;p&&p!==model;p=p.parent){if(p.userData?.eco_cad_revision===revision)return true;}return false;}))throw Error('Revision CAD incompatible');
  panel.hidden=false;status.textContent=String(report.issue_count)+' incidencias registradas; revision tecnica pendiente. No certifica separaciones ni pasos autorizados.';
  if(!Array.isArray(report.issues))throw Error('Informe invalido');
  if(headroom)status.textContent=String(report.steps_checked)+' peldaños evaluados; '+report.issues.length+' incidencias. Alturas introducidas por el diseñador; no certifica normativa ni circulación.';
  for(const issue of report.issues.slice(0,200)){
   const button=document.createElement('button');button.textContent=(stairs?issue.stair_id:issue.route_id)+' / '+issue.host_id+(headroom?' | Peldaño '+issue.step+' | '+issue.required_mm+' mm':'')+' — '+issue.status;
   button.onclick=()=>{
    if(n!==seq||loadedCaptureModel?.path!==target)return;
    stopWalk();clearClash();
    const route=meshes.find(m=>cadId(m)===(stairs?issue.stair_id:issue.cad_id)),host=meshes.find(m=>cadId(m)===issue.host_id);
    if(!route||!host){info.textContent='Componentes no encontrados en esta exportacion';return;}
    if(effectiveVisible(route))select(route);
    const p=issue.center_mm;
    if(effectiveVisible(route)&&effectiveVisible(host)&&Array.isArray(p)&&p.length===3&&p.every(Number.isFinite)){
     // FreeCAD Z-up millimetres -> Blender glTF Y-up metres.
     const point=cadPoint(p);
     clashMarker=new T.Mesh(new T.SphereGeometry(.06,12,8),new T.MeshBasicMaterial({color:0xff3333,depthTest:false}));clashMarker.position.copy(point);clashMarker.renderOrder=999;scene.add(clashMarker);
     const delta=camera.position.clone().sub(controls.target);controls.target.copy(point);camera.position.copy(point).add(delta);controls.update();
    }
    info.textContent=JSON.stringify(issue,null,2)+(clashMarker?'':'\nSin marcador: revise capas o medicion CAD.');draw();
   };rows.append(button);
  }
  if(report.issues.length>200)status.textContent+=' Se muestran las primeras 200; consulte el informe completo.';
 }catch(e){if(n===seq){panel.hidden=false;status.textContent='No se pudo leer el informe; revision pendiente.';}}
}
async function loadClearance(target,n){
 const panel=document.querySelector('#clearancePanel'),status=document.querySelector('#clearanceStatus'),rows=document.querySelector('#clearanceRows');
 try{
  const response=await fetch('/api/clearance/'+encodeURIComponent(target.split('/')[2]),{cache:'no-store'});
  if(n!==seq)return;
  panel.hidden=false;
  if(!response.ok){status.textContent='Informe de separaciones no disponible o revision incompatible.';return;}
  const report=await response.json();if(n!==seq||loadedCaptureModel?.path!==target)return;
  const revision=report.cad_revision;
  if(typeof revision!=='string'||!meshes.every(m=>{for(let p=m;p&&p!==model;p=p.parent){if(p.userData?.eco_cad_revision===revision)return true;}return false;}))throw Error('Revision incompatible');
  if(!Array.isArray(report.checks))throw Error('Informe invalido');
  status.textContent=report.checks.length+' pares evaluados. Requisitos introducidos, no certificacion normativa.';
  for(const check of report.checks.slice(0,200)){
   const button=document.createElement('button');
   const state=check.status==='below_requirement'?'Insuficiente':check.status==='meets_input_requirement'?'Cumple dato introducido':'Medicion pendiente';
   button.textContent=check.route_a+' / '+check.route_b+' — '+state;
   button.onclick=()=>{
    if(n!==seq||loadedCaptureModel?.path!==target)return;
    stopWalk();clearClash();
    const a=meshes.find(m=>cadId(m)===check.cad_id_a),b=meshes.find(m=>cadId(m)===check.cad_id_b);
    const pts=check.closest_points_mm;
    if(a&&b&&a.visible&&b.visible&&Array.isArray(pts)&&pts.length===2&&pts.every(p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite))&&Number.isFinite(check.distance_mm)&&check.distance_mm>0){
     const [start,end]=pts.map(cadPoint);
     if(Math.abs(start.distanceTo(end)*1000-check.distance_mm)<=.001){
      const geometry=new T.BufferGeometry().setFromPoints([start,end]);
      clashMarker=new T.Line(geometry,new T.LineBasicMaterial({color:check.status==='below_requirement'?0xff3333:0x36b8a0,depthTest:false}));
      clashMarker.renderOrder=999;scene.add(clashMarker);
      const point=start.clone().add(end).multiplyScalar(.5),delta=camera.position.clone().sub(controls.target);
      controls.target.copy(point);camera.position.copy(point).add(delta);controls.update();
     }
    }
    info.textContent=JSON.stringify(check,null,2)+(clashMarker?'':'\nSin linea verificable: compruebe capas, revision y puntos CAD.');draw();
   };
   rows.append(button);
  }
  if(report.checks.length>200)status.textContent+=' Primeros 200; consultar informe completo.';
 }catch(e){if(n===seq){panel.hidden=false;status.textContent='Informe no verificable; revision pendiente.';}}
}
let constructionGrid=null;
function clearConstructionGrid(){
 if(constructionGrid){scene.remove(constructionGrid);constructionGrid.geometry.dispose();constructionGrid.material.dispose();constructionGrid=null;}
 document.querySelector('#constructionGridPanel').hidden=true;
 document.querySelector('#constructionGridVisible').checked=false;
 document.querySelector('#constructionGridList').textContent='';
}
document.querySelector('#constructionGridVisible').onchange=()=>{if(constructionGrid)constructionGrid.visible=document.querySelector('#constructionGridVisible').checked;draw();};
async function loadConstructionGrid(target,n){
 try{
  const response=await fetch('/api/construction-grid/'+encodeURIComponent(target.split('/')[2]),{cache:'no-store'});
  if(!response.ok||n!==seq)return;
  const report=await response.json();
  if(n!==seq||loadedCaptureModel?.path!==target)return;
  if(typeof report.cad_revision!=='string'||!meshes.length||!meshes.every(m=>{for(let p=m;p&&p!==model;p=p.parent){if(p.userData?.eco_cad_revision===report.cad_revision)return true;}return false;}))throw Error('Revision incompatible');
  if(!Array.isArray(report.grids)||!report.grids.length||report.grids.length>2000)throw Error('Ejes invalidos');
  const bounds=new T.Box3().setFromObject(model),size=bounds.getSize(new T.Vector3()),margin=Math.max(.25,Math.max(size.x,size.z)*.05),height=bounds.min.y;
  const points=[],labels=[];
  for(const axis of report.grids){
   if(typeof axis.id!=='string'||!['X','Y'].includes(axis.axis)||!Number.isFinite(axis.coordinate_mm))throw Error('Eje invalido');
   const c=axis.coordinate_mm/1000;
   if(axis.axis==='X')points.push(new T.Vector3(c,height,bounds.min.z-margin),new T.Vector3(c,height,bounds.max.z+margin));
   else points.push(new T.Vector3(bounds.min.x-margin,height,-c),new T.Vector3(bounds.max.x+margin,height,-c));
   labels.push(axis.id+' | '+axis.axis+' = '+axis.coordinate_mm+' mm');
  }
  constructionGrid=new T.LineSegments(new T.BufferGeometry().setFromPoints(points),new T.LineBasicMaterial({color:0x36b8a0,depthTest:false}));
  constructionGrid.visible=false;constructionGrid.renderOrder=998;scene.add(constructionGrid);
  document.querySelector('#constructionGridPanel').hidden=false;
  document.querySelector('#constructionGridStatus').textContent='Referencias CAD proyectadas en la base del modelo; no son elementos fisicos ni cotas de replanteo.';
  document.querySelector('#constructionGridList').textContent=labels.join('\n');draw();
 }catch(e){if(n===seq){clearConstructionGrid();document.querySelector('#constructionGridPanel').hidden=false;document.querySelector('#constructionGridStatus').textContent='Referencias no verificables.';}}
}
document.querySelector('#clearStairClash').onclick=clearClash;
document.querySelector('#clearHeadroom').onclick=clearClash;
function load(){document.querySelector('#headroomPanel').hidden=true;document.querySelector('#headroomRows').replaceChildren();document.querySelector('#stairClashPanel').hidden=true;document.querySelector('#stairClashRows').replaceChildren();clearConstructionGrid();document.querySelector("#levelPanel").hidden=true;document.querySelector('#clearancePanel').hidden=true;document.querySelector('#clearanceRows').replaceChildren();resetSection();document.querySelector("#sectionPanel").hidden=true;clearClash();document.querySelector('#clashPanel').hidden=true;document.querySelector('#clashRows').replaceChildren();loadedCaptureModel=null;selected=null;stopWalk();const n=++seq;if(!sel.value){info.textContent='No hay GLB disponibles';return;}const target=sel.value;document.querySelector('#activeModel').textContent='Cargando '+sel.selectedOptions[0].textContent;new GLTFLoader().load(target,g=>{if(n!==seq)return;if(model){scene.remove(model);model.traverse(o=>{if(o.isMesh){o.geometry.dispose();[o.material].flat().forEach(m=>{for(const v of Object.values(m))if(v&&v.isTexture)v.dispose();m.dispose();});}});}if(helper)scene.remove(helper);model=g.scene;scene.add(model);loadedCaptureModel={path:target,revision:lastRevision};document.querySelector('#roof').textContent='Cubierta visible';meshes=[];list.replaceChildren();document.querySelector('#roofFilter').replaceChildren(new Option('Todas las cubiertas',''));model.traverse(o=>{if(o.isMesh){meshes.push(o);const btn=document.createElement('button');btn.textContent=o.name||'Pieza '+meshes.length;btn.onclick=()=>{if(effectiveVisible(o))select(o);};list.append(btn);}});const ids=[...new Set(meshes.map(m=>m.name.match(/^T\d+_/ )?.[0].slice(0,-1)).filter(Boolean))].sort();ids.forEach(id=>document.querySelector('#roofFilter').add(new Option(id,id)));tileOn=true;woodOn=true;opaque=false;rebuildLevels();rebuildDisciplines();applyRoofLayers();loadConstructionGrid(target,n);if(meshes.some(m=>{for(let p=m;p&&p!==model;p=p.parent){if(p.userData?.eco_geometry_role==='stair_envelope')return true;}return false;})){loadClashes(target,n,true);loadClashes(target,n,true,true);}document.querySelector("#sectionPanel").hidden=!meshes.some(m=>discipline(m)==="architecture");if(meshes.some(m=>discipline(m)&&!["architecture","structure"].includes(discipline(m)))){loadClashes(target,n);loadClearance(target,n);}info.textContent=meshes.length+' mallas';document.querySelector('#activeModel').textContent='Mostrando '+sel.selectedOptions[0].textContent+' | '+meshes.length+' mallas';fit();},undefined,e=>{if(n!==seq)return;info.textContent='Error cargando GLB: '+e;document.querySelector('#activeModel').textContent='No se cargo '+target+'; se conserva la vista anterior.';lastRevision=null;});}
let tileOn=true,woodOn=true,opaque=false;
function applyRoofLayers(){const filter=document.querySelector('#roofFilter').value;for(const m of meshes){const tile=/^T\d+_[SNWE]_P\d+/.test(m.name),wood=/^T\d+_(?:[SNWE]_W|WMAIN_)\d+/.test(m.name);if(!tile&&!wood)continue;if(tile){for(const mat of [m.material].flat()){mat.transparent=!opaque;mat.opacity=opaque?1:.52;mat.depthWrite=opaque;mat.needsUpdate=true;}}}document.querySelector('#tiles').textContent='Tejas: '+(tileOn?'visibles':'ocultas');document.querySelector('#wood').textContent='Madera: '+(woodOn?'visible':'oculta');document.querySelector('#opaque').textContent=opaque?'Tejas: opacas':'Tejas: transparencia';applyInspectionFilters();}
document.querySelector('#tiles').onclick=()=>{tileOn=!tileOn;applyRoofLayers();};
document.querySelector('#wood').onclick=()=>{woodOn=!woodOn;applyRoofLayers();};
document.querySelector('#opaque').onclick=()=>{opaque=!opaque;applyRoofLayers();};
document.querySelector('#roofFilter').onchange=applyRoofLayers;
document.querySelector('#roof').onclick=()=>{if(!model)return;const roof=[];model.traverse(o=>{if(/^C01($|[_.-])/.test(o.name))roof.push(o);});if(!roof.length){info.textContent='Este proyecto no tiene cubierta identificada';return;}const visible=!roof[0].visible;roof.forEach(o=>o.visible=visible);document.querySelector('#roof').textContent=visible?'Cubierta visible':'Cubierta oculta';draw();};
document.querySelector('#top').onclick=()=>fit(new T.Vector3(0,1,.000001),true);document.querySelector('#front').onclick=()=>fit(new T.Vector3(0,0,1),true);document.querySelector('#side').onclick=()=>fit(new T.Vector3(1,0,0),true);document.querySelector('#iso').onclick=()=>fit(new T.Vector3(1,1,1),true);

let walking=false, keys=new Set(), walls=[], last=0, walkSeq=0, bounds=null;
const canvas=renderer.domElement, help=document.querySelector('#walkhelp');
function stopWalk(){if(!walking)return;walking=false;walkSeq++;keys.clear();document.querySelector('#walkpad').hidden=true;controls.enabled=true;help.textContent='';document.querySelector('#walk').textContent='Recorrer vivienda';if(document.pointerLockElement===canvas)document.exitPointerLock();}
// Conservative single-storey collision: circular footprint, wall AABBs, bounded substeps.
const WALK_RADIUS=.22;
function blocked(x,z){
  if(!bounds||!Number.isFinite(x)||!Number.isFinite(z)||x<bounds.min.x+WALK_RADIUS||x>bounds.max.x-WALK_RADIUS||z<bounds.min.z+WALK_RADIUS||z>bounds.max.z-WALK_RADIUS)return true;
  return walls.some(b=>{
    const dx=x-Math.max(b.min.x,Math.min(b.max.x,x)),dz=z-Math.max(b.min.z,Math.min(b.max.z,z));
    return dx*dx+dz*dz<=WALK_RADIUS*WALK_RADIUS;
  });
}
function move(dx,dz){
  if(!Number.isFinite(dx)||!Number.isFinite(dz))return;
  const n=Math.max(1,Math.ceil(Math.hypot(dx,dz)/.05));
  if(n>100)return;
  const p=camera.position;
  for(let i=0;i<n;i++){if(!blocked(p.x+dx/n,p.z))p.x+=dx/n;if(!blocked(p.x,p.z+dz/n))p.z+=dz/n;}
}
function frame(now,token){if(!walking||token!==walkSeq)return;const dt=Math.min(.04,(now-last)/1000);last=now;
  const forward=new T.Vector3();camera.getWorldDirection(forward);forward.y=0;forward.normalize();const right=new T.Vector3(-forward.z,0,forward.x);
  const v=new T.Vector3();if(keys.has('KeyW')||keys.has('ArrowUp'))v.add(forward);if(keys.has('KeyS')||keys.has('ArrowDown'))v.sub(forward);if(keys.has('KeyD')||keys.has('ArrowRight'))v.add(right);if(keys.has('KeyA')||keys.has('ArrowLeft'))v.sub(right);
  if(v.lengthSq()){v.normalize().multiplyScalar(dt*1.8);move(v.x,v.z);draw();}requestAnimationFrame(t=>frame(t,token));}
document.querySelector('#walk').onclick=()=>{
 if(walking){fit();return;}resetSection();if(!model||!loadedCaptureModel||loadedCaptureModel.path!==sel.value){info.textContent='Espere la carga del modelo seleccionado';return;}
 const boxes=[];let floor=null;
 model.updateMatrixWorld(true);
 model.traverse(o=>{if(o.isMesh){const b=new T.Box3().setFromObject(o);let p=o, id='';while(p&&p!==model){if(/^(F0[1-4]|M\d{2,4}|P01|Floor|WallFront|WallBack|WallLeft|WallRight|Partition)(?:$|[_.-])/.test(p.name)){id=p.name;break;}p=p.parent;}if(/^(P01|Floor)(?:$|[_.-])/.test(id))floor=b;if(/^(F0[1-4]|M\d{2,4}|WallFront|WallBack|WallLeft|WallRight|Partition)(?:$|[_.-])/.test(id))boxes.push(b);}});
 if(!floor||!boxes.length){info.textContent='Recorrido disponible solo en arquitectura EcoBlend con identificadores de piso y muros.';return;}
 const ground=floor.max.y;bounds=floor;walls=boxes.filter(b=>b.min.y<ground+1.75&&b.max.y>ground+.12);
 const c=floor.getCenter(new T.Vector3());let start=null;
 for(let x=floor.min.x+.5;x<floor.max.x-.4&&!start;x+=.4)for(let z=floor.min.z+.5;z<floor.max.z-.4;z+=.4)if(!blocked(x,z)){start=new T.Vector3(x,ground+1.65,z);break;}
 if(!start){info.textContent='No se encontro posicion libre';return;}
 if(helper){scene.remove(helper);helper.geometry.dispose();helper.material.dispose();helper=null;}
 camera=perspective;controls.object=camera;updateProjection();controls.enabled=false;camera.position.copy(start);camera.rotation.order='YXZ';camera.lookAt(c.x,ground+1.65,c.z);camera.near=.03;camera.far=300;camera.updateProjectionMatrix();walking=true;document.querySelector('#walkpad').hidden=false;last=performance.now();keys.clear();document.querySelector('#walk').textContent='Salir del recorrido';help.textContent='WASD o flechas · clic en visor para mirar · Esc para salir';draw();const token=++walkSeq;requestAnimationFrame(t=>frame(t,token));
};
for(const b of document.querySelectorAll('#walkpad [data-key]')){
 const release=()=>keys.delete(b.dataset.key);
 b.addEventListener('pointerdown',e=>{if(!walking)return;e.preventDefault();b.setPointerCapture(e.pointerId);keys.add(b.dataset.key);});
 for(const ev of ['pointerup','pointercancel','lostpointercapture'])b.addEventListener(ev,release);
}
for(const [id,angle] of [['lookLeft',.25],['lookRight',-.25]])document.querySelector('#'+id).onclick=()=>{if(walking){camera.rotation.y+=angle;draw();}};
canvas.addEventListener('click',()=>{if(walking&&document.pointerLockElement!==canvas){try{const p=canvas.requestPointerLock();if(p&&p.catch)p.catch(()=>{help.textContent='No se pudo capturar el raton; vuelva a hacer clic.';});}catch(e){help.textContent='Captura de raton no disponible';}}});
document.addEventListener('mousemove',e=>{if(!walking||document.pointerLockElement!==canvas)return;camera.rotation.y-=e.movementX*.002;camera.rotation.x=Math.max(-1.45,Math.min(1.45,camera.rotation.x-e.movementY*.002));draw();});
document.addEventListener('keydown',e=>{if(!walking)return;if(e.code==='Escape'){fit();return;}if(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(e.code)){e.preventDefault();keys.add(e.code);}});
document.addEventListener('keyup',e=>keys.delete(e.code));window.addEventListener('blur',()=>keys.clear());document.addEventListener('pointerlockchange',()=>{if(walking&&document.pointerLockElement!==canvas)fit();});
document.querySelector('#shot').onclick=()=>{
 const loaded=loadedCaptureModel;
 const match=loaded&&loaded.path===sel.value&&/^\/model\/(job-[A-Za-z0-9_-]+)\/demo\.glb$/.exec(loaded.path);
 if(!match){document.querySelector('#reviewStatus').textContent='Captura bloqueada: espere la carga del modelo seleccionado.';return;}
 const revision=String(loaded.revision??'sin-revision').replace(/[^A-Za-z0-9_-]/g,'_').slice(0,80);
 const stamp=new Date().toISOString().replace(/[:.]/g,'-');
 draw();canvas.toBlob(blob=>{if(!blob||loadedCaptureModel!==loaded||sel.value!==loaded.path)return;const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=match[1]+'-'+revision+'-'+stamp+'.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);},'image/png');
};

document.querySelector('#copyReview').onclick=async()=>{const status=document.querySelector('#reviewStatus');const note=document.querySelector('#review').value.trim();if(!selected||!note){status.textContent='Selecciona una pieza y escribe el cambio.';return;}const payload={action:'review_request',project:sel.value.split('/')[2],piece:selected.name,request:note,units:'m',bounds:new T.Box3().setFromObject(selected).getSize(new T.Vector3()).toArray()};try{await navigator.clipboard.writeText(JSON.stringify(payload,null,2));status.textContent='Copiado. Pegalo en ChatGPT para preparar una revision CAD.';}catch(e){status.textContent='No se pudo copiar; copia el texto manualmente.';document.querySelector('#review').value=JSON.stringify(payload,null,2);}};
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
if(activeCatalog)setInterval(()=>{if(!document.hidden&&follow.checked&&!walking)refreshProjects();},3000);document.querySelector('#fit').onclick=fit;document.querySelector('#grid').onclick=()=>{grid.visible=!grid.visible;draw();};document.querySelector('#wire').onclick=()=>{wire=!wire;meshes.forEach(m=>[m.material].flat().forEach(x=>x.wireframe=wire));draw();};renderer.domElement.addEventListener('dblclick',e=>{const r=renderer.domElement.getBoundingClientRect(),p=new T.Vector2((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1),ray=new T.Raycaster();ray.setFromCamera(p,camera);const h=ray.intersectObjects(meshes,false);if(h.length&&!walking){const hit=h.find(v=>effectiveVisible(v.object));if(hit)select(hit.object)};});function updateProjection(){const aspect=Math.max(1,el.clientWidth)/Math.max(1,el.clientHeight);if(camera.isOrthographicCamera){const half=orthoSpan/2*Math.max(1,1/aspect);camera.left=-half*aspect;camera.right=half*aspect;camera.top=half;camera.bottom=-half;}else camera.aspect=aspect;camera.updateProjectionMatrix();}function draw(){const w=el.clientWidth,h=el.clientHeight;if(w<1||h<1)return;if(renderer.domElement.width!==w||renderer.domElement.height!==h){renderer.setSize(w,h);updateProjection();}renderer.render(scene,camera);}controls.addEventListener("change",draw);new ResizeObserver(draw).observe(el);if(activeCatalog&&follow.checked)refreshProjects();else load();draw();
</script></html>""".replace("OPTIONS",opts).replace("MANAGER",manager)
        data=body.encode()
        self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Cache-Control","no-store"); self.send_header("X-Frame-Options","DENY"); self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(data)
if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",8788),Handler)
    webbrowser.open("http://127.0.0.1:8788/")
    server.serve_forever()
