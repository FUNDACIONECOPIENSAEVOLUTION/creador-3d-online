// Optional, local-only Khronos GLB validation. No upload or external resource resolution.
import {createRequire} from 'node:module';
import {readFile,writeFile,lstat} from 'node:fs/promises';
import {resolve,extname,basename} from 'node:path';
import {homedir} from 'node:os';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
const PIN='2.0.0-dev.3.10';
const MAX=128*1024*1024;
export async function validateFile(input,output,validator){
 if(extname(input).toLowerCase()!=='.glb'||extname(output).toLowerCase()!=='.json'||resolve(input)===resolve(output))throw Error('Require distinct GLB and JSON paths');
 const st=await lstat(input);if(!st.isFile()||st.isSymbolicLink()||st.size<20||st.size>MAX)throw Error('GLB outside local validation limits');
 const bytes=await readFile(input);
 if(bytes.length!==st.size||bytes.toString('ascii',0,4)!=='glTF'||bytes.readUInt32LE(4)!==2||bytes.readUInt32LE(8)!==bytes.length)throw Error('Invalid GLB header');
 const report=await validator.validateBytes(new Uint8Array(bytes),{format:'glb',uri:basename(input),maxIssues:200,externalResourceFunction:async()=>{throw Error('External resources disabled')}});
 const n=report?.issues?.numErrors,w=report?.issues?.numWarnings;
 if(!Number.isInteger(n)||n<0||!Number.isInteger(w)||w<0)throw Error('Invalid validator report');
 const result={validatorVersion:validator.version(),sha256:createHash('sha256').update(bytes).digest('hex'),bytes:bytes.length,ok:n===0,errors:n,warnings:w,report};
 await writeFile(output,JSON.stringify(result,null,2)+'\n',{flag:'wx',mode:0o600});
 return result;
}
async function main(){
 const [input,output,...rest]=process.argv.slice(2);
 if(!input||!output||rest.length)throw Error('Usage: node direct/studio_glb_validate.mjs model.glb report.json');
 const base=resolve(homedir(),'.local','share','ecoblend','gltf-validator');
 const require=createRequire(resolve(base,'package.json'));
 const manifest=require('gltf-validator/package.json');
 if(manifest.version!==PIN)throw Error('Expected pinned gltf-validator '+PIN);
 const validator=require('gltf-validator');
 const r=await validateFile(input,output,validator);
 console.log(JSON.stringify({ok:r.ok,errors:r.errors,warnings:r.warnings,sha256:r.sha256,validatorVersion:r.validatorVersion}));
 process.exitCode=r.ok?0:2;
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url))main().catch(e=>{console.error(e.message);process.exitCode=1});
