// Revisión local del último GLB de EcoBlend. Sin perfiles personales ni envíos.
import {createRequire} from 'node:module';
import {homedir} from 'node:os';
import {join} from 'node:path';
import {mkdir,mkdtemp,chmod,writeFile,existsSync} from 'node:fs';
import {promisify} from 'node:util';
const base='http://127.0.0.1:8788';
export function allowed(url,method,project=null){
 try{
  const u=new URL(url);
  if(method!=='GET'||u.origin!==base||u.username||u.password||u.hash)return false;
  if(u.pathname==='/')return !u.search||/^\?review=ortho(?:&job=job-[\w-]{1,120})?$/.test(u.search);
  if(u.search)return false;
  return u.pathname==='/api/projects'||(/^\/model\/job-[\w-]+\/demo\.glb$/.test(u.pathname)&&(!project||u.pathname==='/model/'+project+'/demo.glb'))||/^\/vendor\/three\/(?:[\w-]+\/)*[\w.-]+\.js$/.test(u.pathname);
 }catch{return false}
}
export function checkedRevision(rows,job){
 const matches=Array.isArray(rows)?rows.filter(x=>x.id===job):[];
 if(matches.length!==1||typeof matches[0].revision!=='string'||!/^\d{1,30}$/.test(matches[0].revision))throw Error('Revision no verificable');
 return matches[0].revision;
}
async function catalog(){
 const r=await fetch(base+'/api/projects',{redirect:'error',signal:AbortSignal.timeout(8000)});
 if(!r.ok)throw Error('Catalogo HTTP '+r.status);
 const d=await r.json();
 if(!Array.isArray(d.projects))throw Error('Catalogo inesperado');
 return d.projects;
}
export async function preflight(){
  for(const path of ['/','/api/projects','/vendor/three/build/three.module.js','/vendor/three/examples/jsm/controls/OrbitControls.js','/vendor/three/examples/jsm/loaders/GLTFLoader.js']){
    let res;
    try{res=await fetch(base+path,{redirect:'error',signal:AbortSignal.timeout(8000)});}
    catch(e){throw Error('Local 8788 '+path+' '+(e.cause?.code||e.name));}
    console.log(path,'HTTP',res.status);
    if(!res.ok)throw Error('Local 8788 '+path+' HTTP '+res.status);
    if(path==='/'){
      const html=await res.text();
      if(!html.includes('<title>EcoBlend')||!html.includes('id="jobs"'))throw Error('Local 8788: visor no reconocido');
    }else if(path==='/api/projects'){
      const data=await res.json();
      if(!Array.isArray(data.projects))throw Error('Local 8788: catálogo inesperado');
      console.log('Proyectos disponibles:',data.projects.length);
      if(!data.projects.length)throw Error('Sin GLB disponible');
    }else await res.body?.cancel();
  }
}
export async function inspect(chromium,exe){
  const browser=await chromium.launch({headless:true,...(exe?{executablePath:exe}:{})});
  let stage='inicio';
  const errors=[];
  try{
    const before=await catalog();
    const requested=process.env.ECOBLEND_REVIEW_JOB||before[0]?.id||'';
    if(!/^job-[\w-]{1,120}$/.test(requested))throw Error();
    const revision=checkedRevision(before,requested);
    const ctx=await browser.newContext({serviceWorkers:'block',acceptDownloads:false,viewport:{width:1100,height:760}});
    await ctx.route('**/*',async route=>{
      if(!allowed(route.request().url(),route.request().method(),requested))return route.abort();
      try{
        const response=await route.fetch({maxRedirects:0,timeout:25000});
        if(response.status()>=300&&response.status()<400)return route.abort();
        return await route.fulfill({response});
      }catch{return route.abort()}
    });
    await ctx.routeWebSocket('**/*',ws=>ws.close());
    const page=await ctx.newPage();
    page.setDefaultTimeout(25000);
    page.on('response',r=>{if(r.status()>=400) console.log('HTTP',r.status(),new URL(r.url()).pathname.startsWith('/vendor/')?'Three.js':'visor');});
    page.on('pageerror',e=>{errors.push('pageerror');console.log('JS:',/webgl/i.test(e.message)?'WebGL':e.name)});
    stage='navegación 8788';
    const res=await page.goto(base+'/?review=ortho'+(requested?'&job='+requested:''),{waitUntil:'domcontentloaded'});
    stage='respuesta 8788 HTTP '+(res?.status()??'ausente');
    if(!res?.ok())throw Error();
    stage='título del visor';
    if(!(await page.title()).includes('EcoBlend'))throw Error();
    stage='Three.js o WebGL';
    const canvas=page.locator('#view canvas');
    await canvas.waitFor();
    if(!await page.locator('select option[value^="/model/"]').count())throw Error('SIN_GLB');
    stage='carga GLB';
    await page.locator('#activeModel').filter({hasText:/^Mostrando /}).waitFor();
    stage='fijar modelo';
    await page.locator('#follow').evaluate(el=>{el.checked=false;});
    const label=await page.locator('#activeModel').innerText();
    const job=label.match(/\((job-[\w-]+)\) \|/)?.[1];
    const meshes=await page.locator('#objects button').count();
    if(!job||!meshes)throw Error();
    stage='proyecto solicitado no disponible';
    if(requested!==job||checkedRevision(await catalog(),job)!==revision)throw Error();
    const ortho=await page.locator('#view').getAttribute('data-projection')==='ortho';
    if(!ortho){
      console.log('Visor anterior: perspectiva sin cuadrícula. Reinicia EcoBlend para activar ortográfica.');
      await page.locator('#grid').click();
    }
    const root=join(homedir(),'.local/state/ecoblend/reviews');
    await promisify(mkdir)(root,{recursive:true,mode:0o700});
    const out=await promisify(mkdtemp)(join(root,'review-'));
    await promisify(chmod)(out,0o700);
    const views=['front','side','top','iso'];
    const names=await page.locator('#objects button').allTextContents();
    if(names.some(n=>/^C01($|[_.-])/.test(n)))views.push('top_open','iso_open');
    for(const view of views){
      stage=view;
      if(view==='top_open'){
        const roof=page.locator('#roof');
        await roof.click();
        if((await roof.innerText()).trim()!=='Cubierta oculta')throw Error();
      }
      await page.locator('#'+view.replace('_open','')).click();
      await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))));
      await canvas.screenshot({path:join(out,view+'.png')});
      if(await page.locator('#activeModel').innerText()!==label||checkedRevision(await catalog(),job)!==revision)throw Error();
    }
    if(errors.length)throw Error('Errores JavaScript; capturas no validadas');
    await promisify(writeFile)(join(out,'report.json'),JSON.stringify({job,revision,meshes,views,projection:ortho?'orthographic':'perspective'},null,2));
    console.log('Proyección:',ortho?'ortográfica':'perspectiva');console.log('Capturas locales:',job,meshes,'mallas',out);
  }catch(e){
    throw Error(e.message==='SIN_GLB'?'Sin GLB disponible':'Revisar '+stage+' ('+(e.message?.match(/net::ERR_[A-Z_]+/)?.[0]||e.name)+')');
  }finally{await browser.close();}
}
async function main(){
  await preflight();
  const req=createRequire(join(homedir(),'ECOAGENT/ECOAGENT-Open-Source-Browser-Automation/package.json'));
  process.env.PLAYWRIGHT_BROWSERS_PATH ||= join(homedir(),'.cache/ecoagent/browsers');
  const {chromium}=req('playwright');
  const exe=[chromium.executablePath(),'/usr/bin/brave-browser','/usr/bin/chromium','/usr/bin/chromium-browser','/usr/bin/google-chrome'].find(p=>existsSync(p));
  if(!exe)throw Error('Falta Chromium o Brave');
  await inspect(chromium,exe);
}
if(process.argv[1] && import.meta.url===new URL('file://'+process.argv[1]).href)
  main().catch(e=>{console.error(/^(Local 8788|Falta Chromium|Sin GLB|Revisar )/.test(e.message)?e.message:'Revisar Playwright e inicio de Chromium');process.exitCode=1;});
