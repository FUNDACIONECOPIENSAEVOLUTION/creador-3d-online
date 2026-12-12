import test from 'node:test';
import assert from 'node:assert/strict';
import {allowed,checkedRevision} from './ecoagent_views_linux.mjs';
const root='http://127.0.0.1:8788';
test('only the existing viewer, exact project route and local static assets',()=>{
 for(const p of ['/','/?review=ortho&job=job-test','/?review=ortho','/api/projects','/model/job-test/demo.glb','/vendor/three/build/three.module.js'])assert.equal(allowed(root+p,'GET'),true,p);
 for(const p of ['/manage','/api/reviews','/?state=trash','/?review=ortho&job=job-test&state=trash','/api/projects?x=1','/api/projects#x','/vendor/three/%2e%2e/private.js'])assert.equal(allowed(root+p,'GET'),false,p);
 for(const u of ['http://localhost:8788/','http://127.0.0.1:8787/','http://127.0.0.1:8789/','https://example.com/','not a url'])assert.equal(allowed(u,'GET'),false,u);
 assert.equal(allowed(root+'/api/reviews','POST'),false);
});
test('revision must be unique and an exact string',()=>{
 const row={id:'job-test',revision:'1797000000000000000'};
 assert.equal(checkedRevision([row],row.id),row.revision);
 for(const rows of [[],[row,row],[{...row,revision:123}],[{...row,revision:null}]])assert.throws(()=>checkedRevision(rows,row.id));
});

test('review can load only its pinned project GLB',()=>{
 assert.equal(allowed(root+'/model/job-test/demo.glb','GET','job-test'),true);
 assert.equal(allowed(root+'/model/job-other/demo.glb','GET','job-test'),false);
});
