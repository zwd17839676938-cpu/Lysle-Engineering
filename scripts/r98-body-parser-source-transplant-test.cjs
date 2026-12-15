#!/usr/bin/env node
// Small bounded native positive/negative controls adapted from upstream parser tests.
// No real service, credentials, or external network access.
'use strict';
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict'),zlib=require('node:zlib');
const {createRequire}=require('node:module');
const root=path.resolve(process.argv[2]),out=path.resolve(process.argv[3]);
const proof=JSON.parse(fs.readFileSync(path.join(out,'source-transplant.json')));
(async()=>{
  const results=[];
  for(const entry of new Set(proof.changes.map(x=>x.package_root))){
    const dir=path.join(root,entry),r=createRequire(path.join(dir,'package.json')),p=require(dir);
    assert.equal(r('./package.json').version,'1.20.4');
    assert.match(r('qs/package.json').version,/^6\.14\./);
    let count=0;
    for(const kind of ['json','raw','text','urlencoded']){
      for(const value of ['invalid-limit',NaN,true,false,{}]){
        assert.throws(()=>p[kind]({extended:true,limit:value}),/option limit.*invalid/);count++;
      }
      for(const value of [null,undefined,'1kb',128]){
        assert.equal(typeof p[kind]({extended:true,limit:value}),'function');count++;
      }
    }
    const handler=p.json({limit:128,verify:()=>{}});
    const srv=http.createServer((req,res)=>handler(req,res,err=>{
      if(err){res.statusCode=err.status||500;res.end(String(err.type));return;}
      res.setHeader('content-type','application/json');res.end(JSON.stringify(req.body));
    }));
    try{
      await new Promise((resolve,reject)=>{srv.once('error',reject);srv.listen(0,'127.0.0.1',resolve)});
      const url='http://127.0.0.1:'+srv.address().port;
      const send=(body,type,encoding)=>fetch(url,{method:'POST',headers:{'content-type':type,...(encoding?{'content-encoding':encoding}:{})},body,signal:AbortSignal.timeout(5000)});
      let response=await send('{"ok":true}','application/json');
      assert.equal(response.status,200);assert.deepEqual(await response.json(),{ok:true});count++;
      response=await send(JSON.stringify({x:'a'.repeat(160)}),'application/json');
      assert.equal(response.status,413);await response.text();count++;
      response=await send(zlib.gzipSync('{"ok":true}'),'application/json','gzip');
      assert.equal(response.status,200);assert.deepEqual(await response.json(),{ok:true});count++;
      response=await send(zlib.gzipSync('{"ok":true}'),'application/json; charset=utf-unknown','gzip');
      assert.equal(response.status,415);await response.text();count++;
      response=await send('{"ok":true}','application/json');
      assert.equal(response.status,200);assert.deepEqual(await response.json(),{ok:true});count++;
    }finally{await new Promise(resolve=>srv.close(resolve));}
    results.push({package_root:entry,base_version:'1.20.4',qs:r('qs/package.json').version,assertions:count});
  }
  assert.equal(results.length,proof.physical_roots);
  fs.writeFileSync(path.join(out,'native-source-tests.json'),JSON.stringify({results,all_passed:true,formal_repair:false},null,2)+'\n');
  console.log(JSON.stringify({physical_roots:results.length,assertions:results.reduce((a,x)=>a+x.assertions,0),all_passed:true,formal_repair:false}));
})().catch(err=>{console.error(err.name,err.message);process.exitCode=1;});
