// Gallery and offline tours use the same component IDs, GLB and navigation.
const $=id=>document.getElementById(id);
const fixedRevision=query.get('rev');
const offline=!!$('embeddedModel');
if(offline)follow.checked=false;
const pin={job:'',revision:''};
const identity=m=>m.userData.component_id||m.name;
const group=m=>m.userData.layer||(/^C01/.test(m.name)?'roof':/^(F0[1-4]|M\d\d)_/.test(m.name)?'wall':'');
const tourLights=[];
const sky=scene.children.find(x=>x.isHemisphereLight);
const looks={day:[0xcadce3,0xffffff,2,2.35,.1],evening:[0xd99a76,0xffb276,1.1,1.35,1.8],night:[0x122234,0x95bdfb,.26,.45,4.8]};
function relight(){
 const [bg,sun,ambient,power,lamps]=looks[$('daylight').value];
 scene.background.set(bg);light.color.set(sun);light.intensity=power;sky.intensity=ambient;
 light.position.set(...($('daylight').value==='evening'?[-7,2,3]:[4,8,5]));
 tourLights.forEach(l=>l.intensity=lamps);draw();
}
function measure(){
 const core=meshes.filter(m=>['floor','wall','roof'].includes(group(m)));
 if(!core.length)return new T.Box3().setFromObject(model);
 const b=new T.Box3();for(const m of core)b.expandByObject(m);
 return b;
}
function initTour(job,rev){
 pin.job=job;pin.revision=rev;
 el.dataset.revision=rev;
 for(const l of tourLights)scene.remove(l);
 tourLights.length=0;
 const floor=meshes.find(m=>identity(m)==='P01');
 for(const k of ['wall','services'])$(k).checked=k==='wall';
 $('daylight').value='day';
 $('views').replaceChildren(new Option('Cámaras',''));
 let config=offline?JSON.parse($('tourConfig').textContent):floor?.userData?.views;
 try{if(!config&&model.userData.revision_design)config=JSON.parse(model.userData.revision_design).cameras}catch{}
 let cameras={};
 try{cameras=typeof config==='string'?JSON.parse(config):config||{}}catch{}
 for(const [name,c] of Object.entries(cameras)){
  if(![c.position,c.target].every(v=>Array.isArray(v)&&v.length===3&&v.every(Number.isFinite)))continue;
  $('views').add(new Option(name,JSON.stringify(c)));
 }
 if(floor&&group(floor)==='floor'&&model.userData.ecoblend_assembled){
  for(const [x,y] of [[6,2],[2,1.8],[5.8,4.8],[2.7,4.5]]){
   const l=new T.PointLight(0xffcc99,1,5);
   l.position.set(x,2.4,-y);scene.add(l);tourLights.push(l);
  }
 }
 for(const m of meshes)if(group(m)==='services')m.visible=false;
 if(!reviewMode)grid.visible=!floor;
 $('walk').textContent='Recorrer vivienda';
 relight();
}
$('views').onchange=()=>{
 if(!$('views').value||reviewMode)return;
 stopWalk();
 const c=JSON.parse($('views').value),toThree=v=>new T.Vector3(v[0],v[2],-v[1]);
 camera.position.copy(toThree(c.position));controls.target.copy(toThree(c.target));
 camera.near=.025;camera.fov=60;camera.updateProjectionMatrix();controls.update();draw();
};
$('daylight').onchange=relight;
for(const name of ['wall','services'])$(name).onchange=()=>{
 meshes.filter(m=>group(m)===name).forEach(m=>m.visible=$(name).checked);draw();
};
$('paint').onclick=()=>{
 if(!selected){info.textContent='Selecciona una pieza.';return}
 if(!selected.userData.previewPaint){
  selected.material=Array.isArray(selected.material)?selected.material.map(m=>m.clone()):selected.material.clone();
  selected.userData.previewPaint=true;
 }
 const mat=[selected.material].flat()[0];
 mat.map=null;mat.color.set($('tint').value);mat.needsUpdate=true;draw();
 info.textContent='Vista previa · '+identity(selected)+' · '+$('tint').value;
};
$('prepare').onclick=()=>{
 if(!selected||!currentView()||offline)return;
 const data={protocol:'ecoblend.linux/1',id:'paint-'+crypto.randomUUID(),project:pin.job,
  revision:pin.revision,device:$('prepare').dataset.device,action:'recolor',
  piece:identity(selected),color:$('tint').value.slice(1)};
 const fragment=btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(data)))).replaceAll('+','-').replaceAll('/','_');
 window.open('http://127.0.0.1:8787/private-import#'+fragment,'ecoblend_private','noopener');
};
if(offline){
 for(const id of ['prepare','sendReview','copyReview','review','follow','jobs','latest'])$(id).disabled=true;
}
function currentView(){
 if(!pin.revision||!model||sel.value.split('/')[2]!==pin.job)return false;
 return true;
}
$('shot').onclick=()=>{
 if(!currentView())return;
 const id=pin.job+'-'+pin.revision+'-'+$('daylight').value;
 draw();canvas.toBlob(blob=>{
  if(!blob)return;
  const a=document.createElement('a'),url=URL.createObjectURL(blob);
  a.href=url;a.download=id+'.png';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 },'image/png');
};
for(const btn of document.querySelectorAll('[data-move]')){
 const key=btn.dataset.move;
 btn.onpointerdown=e=>{if(walking){btn.setPointerCapture(e.pointerId);keys.add(key)}};
 btn.onlostpointercapture=()=>keys.delete(key);
}
canvas.addEventListener('pointermove',e=>{
 if(walking&&e.pointerType==='touch'&&e.buttons){
  camera.rotation.y-=e.movementX*.006;
  camera.rotation.x=T.MathUtils.clamp(camera.rotation.x-e.movementY*.006,-1.45,1.45);
  draw();
 }
});
