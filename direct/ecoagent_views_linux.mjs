// Revisión local del último GLB de EcoBlend. Sin perfiles personales ni envíos.
import {createRequire} from 'node:module';
import {homedir} from 'node:os';
import {join} from 'node:path';
import {mkdir,mkdtemp,chmod,writeFile,existsSync} from 'node:fs';
import {promisify} from 'node:util';
const base='http://127.0.0.1:8788';
export function allowed(url,method){
  const u=new URL(url);
  return method==='GET' && u.origin===base && !u.username && !u.password &&
    (/^\/(?:api\/projects|vendor\/three\/[\w./-]+\.js|model\/job-[\w-]+\/demo\.glb)?$/.test(u.pathname));
}
export async function inspect(chromium,exe){
  const browser=await chromium.launch({headless:true,...(exe?{executablePath:exe}:{})});
  let stage='inicio';
  try{
    const ctx=await browser.newContext({serviceWorkers:'block',viewport:{width:1100,height:760}});
    await ctx.route('**/*',route=>allowed(route.request().url(),route.request().method())?route.continue():route.abort());
    await ctx.routeWebSocket('**/*',ws=>ws.close());
    const page=await ctx.newPage();
    page.setDefaultTimeout(25000);
    page.on('response',r=>{if(r.status()>=400) console.log('HTTP',r.status(),new URL(r.url()).pathname.startsWith('/vendor/')?'Three.js':'visor');});
    stage='visor 8788';
    const res=await page.goto(base+'/',{waitUntil:'domcontentloaded'});
    if(!res.ok()||!(await page.title()).includes('EcoBlend'))throw Error();
    await page.locator('#follow').uncheck();
    stage='Three.js o WebGL';
    const canvas=page.locator('#view canvas');
    await canvas.waitFor();
    if(!await page.locator('select option[value^="/model/"]').count())throw Error('SIN_GLB');
    stage='carga GLB';
    await page.locator('#activeModel').filter({hasText:/^Mostrando /}).waitFor();
    const label=await page.locator('#activeModel').innerText();
    const job=label.match(/\((job-[\w-]+)\) \|/)?.[1];
    const meshes=await page.locator('#objects button').count();
    if(!job||!meshes)throw Error();
    const root=join(homedir(),'.local/state/ecoblend/reviews');
    await promisify(mkdir)(root,{recursive:true,mode:0o700});
    const out=await promisify(mkdtemp)(join(root,'review-'));
    await promisify(chmod)(out,0o700);
    const views=['front','side','top','iso'];
    for(const view of views){
      stage=view;
      await page.locator('#'+view).click();
      await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))));
      await canvas.screenshot({path:join(out,view+'.png')});
      if(await page.locator('#activeModel').innerText()!==label)throw Error();
    }
    await promisify(writeFile)(join(out,'report.json'),JSON.stringify({job,meshes,views},null,2));
    console.log('Capturas locales:',job,meshes,'mallas',out);
  }catch(e){
    throw Error(e.message==='SIN_GLB'?'Sin GLB disponible':'Revisar '+stage+' ('+e.name+')');
  }finally{await browser.close();}
}
async function main(){
  const req=createRequire(join(homedir(),'ECOAGENT/ECOAGENT-Open-Source-Browser-Automation/package.json'));
  process.env.PLAYWRIGHT_BROWSERS_PATH ||= join(homedir(),'.cache/ecoagent/browsers');
  const {chromium}=req('playwright');
  const exe=[chromium.executablePath(),'/usr/bin/brave-browser','/usr/bin/chromium','/usr/bin/chromium-browser','/usr/bin/google-chrome'].find(p=>existsSync(p));
  if(!exe)throw Error('Falta Chromium o Brave');
  await inspect(chromium,exe);
}
if(process.argv[1] && import.meta.url===new URL('file://'+process.argv[1]).href)
  main().catch(e=>{console.error(/^(Falta Chromium|Sin GLB|Revisar )/.test(e.message)?e.message:'Revisar Playwright e inicio de Chromium');process.exitCode=1;});
