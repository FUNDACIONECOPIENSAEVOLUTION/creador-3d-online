import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,writeFile,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {validateFile} from './studio_glb_validate.mjs';
test('adapter preserves model, forbids external resources and refuses overwriting report',async()=>{
 const dir=await mkdtemp(join(tmpdir(),'ecoblend-validator-'));
 try{
  const input=join(dir,'demo.glb'),output=join(dir,'qa.json');
  const b=Buffer.alloc(24);b.write('glTF');b.writeUInt32LE(2,4);b.writeUInt32LE(24,8);
  await writeFile(input,b);
  const fake={version:()=> 'test-double',validateBytes:async(bytes,opts)=>{assert.equal(bytes.length,24);await assert.rejects(opts.externalResourceFunction('file:///tmp/test'));return {issues:{numErrors:1,numWarnings:2}}}};
  const r=await validateFile(input,output,fake);
  assert.equal(r.ok,false);assert.equal(r.errors,1);assert.equal(r.warnings,2);
  assert.deepEqual(await readFile(input),b);
  assert.equal(JSON.parse(await readFile(output,'utf8')).sha256,r.sha256);
  await assert.rejects(validateFile(input,output,fake),/EEXIST/);
  await writeFile(input,Buffer.alloc(24));
  await assert.rejects(validateFile(input,join(dir,'bad.json'),fake),/header/);
 }finally{await rm(dir,{recursive:true,force:true})}
});
