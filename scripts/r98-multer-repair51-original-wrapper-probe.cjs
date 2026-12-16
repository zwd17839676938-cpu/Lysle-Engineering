#!/usr/bin/env node
// Real unchanged upstream middleware exports, with a disposable Express loopback
// harness. This is not a production route/authentication or external model test.
"use strict";
const assert=require("node:assert/strict"),fs=require("node:fs"),path=require("node:path"),os=require("node:os"),crypto=require("node:crypto"),{createRequire}=require("node:module"),cp=require("node:child_process");
const root=fs.realpathSync(process.argv[2]);
const requireAt=createRequire(path.join(root,"package.json"));
const source=path.join(root,"utils/files/multer.js");
assert.equal(crypto.createHash("sha256").update(fs.readFileSync(source)).digest("hex"),"60778bacdfb86e6a95c2953f0d53e229d5539841a4d3f0980caffa3a913a153d");
const version=requireAt("multer/package.json").version;assert.ok(["2.0.0","2.5.0"].includes(version));
assert.notEqual(process.getuid(),0);
assert.deepEqual(JSON.parse(cp.execFileSync("ip",["-json","link","show"])).map(x=>x.ifname),["lo"]);
assert.equal(JSON.parse(cp.execFileSync("ip",["-json","route","show","default"])).length,0);
const temp=fs.mkdtempSync(path.join(os.tmpdir(),"r98-original-multer-wrapper-"));
let server;
async function main(){
  const storage=path.join(temp,"app","server","storage"),hot=path.resolve(storage,"../../collector/hotdir");
  fs.mkdirSync(storage,{recursive:true});fs.mkdirSync(hot,{recursive:true});
  Object.assign(process.env,{NODE_ENV:"production",ANYTHING_LLM_RUNTIME:"docker",STORAGE_DIR:storage,CHECKPOINT_DISABLE:"1",PRISMA_HIDE_UPDATE_MESSAGE:"true",DISABLE_TELEMETRY:"true",LLM_PROVIDER:"ollama",OLLAMA_BASE_PATH:"http://127.0.0.1:9",EMBEDDING_ENGINE:"ollama",EMBEDDING_BASE_PATH:"http://127.0.0.1:9",EMBEDDING_MODEL_PREF:"nomic-embed-text",VECTOR_DB:"lancedb",SIG_KEY:crypto.randomBytes(32).toString("hex"),SIG_SALT:crypto.randomBytes(32).toString("hex"),JWT_SECRET:crypto.randomBytes(32).toString("hex")});
  const wrappers=requireAt(source),express=requireAt("express");
  const names=["handleFileUpload","handleAPIFileUpload","handleAssetUpload","handlePfpUpload","handleAudioUpload","handleImageGenUpload"];
  assert.deepEqual(Object.keys(wrappers).sort(),[...names].sort());
  const app=express(),results={};let count=0;
  function check(k,ok){assert.ok(ok,k);assert.ok(!(k in results),"duplicate assertion");results[k]=true;count++}
  function digest(b){return crypto.createHash("sha256").update(b).digest("hex")}
  const fixture=Buffer.from("r98-original-multer-fixture");
  function safeFile(f,base){
    const q=fs.realpathSync(f.path);assert.ok(q.startsWith(fs.realpathSync(base)+path.sep));return fs.readFileSync(q);
  }
  for(const name of names)app.post("/"+name,wrappers[name],(req,res,next)=>{
    try{
      const files=req.files||[req.file];assert.ok(files.every(Boolean));
      res.json({files:files.map(f=>({originalname:f.originalname,fieldname:f.fieldname,mimetype:f.mimetype,size:f.size,digest:digest(f.buffer||safeFile(f,name==="handleAssetUpload"?path.join(storage,"assets"):name==="handlePfpUpload"?path.join(storage,"assets/pfp"):hot)),filename:f.filename||null,memory:Buffer.isBuffer(f.buffer),randomMatches:!!f.filename&&req.randomFileName===f.filename}))});
    }catch(e){next(e)}
  });
  app.use((err,req,res,next)=>res.status(500).json({success:false,error:"unexpected wrapper harness error"}));
  await new Promise((ok,bad)=>{server=app.listen(0,"127.0.0.1",ok);server.once("error",bad)});
  const base="http://127.0.0.1:"+server.address().port;
  async function send(route,items){
    const form=new FormData();
    for(const [field,name,type,data] of items)form.append(field,new Blob([data||fixture],{type}),name);
    const r=await fetch(base+"/"+route,{method:"POST",body:form,signal:AbortSignal.timeout(20000)});
    return {status:r.status,body:await r.json()};
  }
  function success(route,r,n=1){check(route+":status",r.status===200);check(route+":count",r.body.files.length===n);check(route+":bytes",r.body.files.every(f=>f.size===fixture.length&&f.digest===digest(fixture)))}
  function failure(k,r,prefix){check(k+":status",r.status===500);check(k+":error",r.body.success===false&&typeof r.body.error==="string"&&r.body.error.startsWith(prefix))}
  for(const route of ["handleFileUpload","handleAPIFileUpload"]){
    const r=await send(route,[["file","report.txt","text/plain"]]);success(route,r);
    check(route+":disk-name",/^[0-9a-f]{8}-report\.txt$/.test(r.body.files[0].filename)&&!r.body.files[0].memory);
    failure(route+":wrong-field",await send(route,[["wrong","report.txt","text/plain"]]),"Invalid file upload.");
  }
  let r=await send("handleAssetUpload",[["logo","logo.png","image/png"]]);success("handleAssetUpload",r);
  check("asset:disk-name",r.body.files[0].filename==="logo.png"&&!r.body.files[0].memory);
  failure("asset:wrong-field",await send("handleAssetUpload",[["wrong","logo.png","image/png"]]),"Invalid file upload.");
  r=await send("handlePfpUpload",[["file","profile.png","image/png"]]);success("handlePfpUpload",r);
  check("pfp:random-name",/^[0-9a-f-]{36}\.png$/.test(r.body.files[0].filename)&&r.body.files[0].randomMatches&&!r.body.files[0].memory);
  failure("pfp:wrong-field",await send("handlePfpUpload",[["wrong","profile.png","image/png"]]),"Invalid file upload.");
  function diskInventory(){return fs.readdirSync(temp,{recursive:true}).sort().join("\n")}
  const diskBefore=diskInventory();
  r=await send("handleAudioUpload",[["audio","sample.wav","audio/wav"]]);success("handleAudioUpload",r);check("audio:memory",r.body.files[0].memory&&r.body.files[0].filename===null);
  failure("audio:wrong-mime",await send("handleAudioUpload",[["audio","sample.txt","text/plain"]]),"Invalid audio upload.");
  failure("audio:limit",await send("handleAudioUpload",[["audio","large.wav","audio/wav",Buffer.alloc(25*1024*1024+1)]]),"Invalid audio upload.");
  r=await send("handleImageGenUpload",[["image_references","a.png","image/png"],["image_references","b.png","image/png"]]);success("handleImageGenUpload",r,2);check("image:memory",r.body.files.every(f=>f.memory&&f.filename===null));
  failure("image:wrong-mime",await send("handleImageGenUpload",[["image_references","a.txt","text/plain"]]),"Invalid image upload.");
  failure("image:count-limit",await send("handleImageGenUpload",Array.from({length:11},(_,i)=>["image_references",i+".png","image/png"])),"Invalid image upload.");
  failure("image:size-limit",await send("handleImageGenUpload",[["image_references","large.png","image/png",Buffer.alloc(25*1024*1024+1)]]),"Invalid image upload.");
  r=await send("handleImageGenUpload",[["image_references","recover.png","image/png"]]);success("image:recovery",r);
  check("audio-image:no-disk-persistence",diskInventory()===diskBefore);
  fs.writeFileSync(process.argv[3],JSON.stringify({version,original_source_sha256:"60778bacdfb86e6a95c2953f0d53e229d5539841a4d3f0980caffa3a913a153d",actual_wrapper_exports:6,assertions:count,results,disconnected_loopback:true,production_routes_verified:false,formal_repair:false})+"\n",{flag:"wx",mode:0o600});
}
main().catch(e=>{console.error("wrapper probe failed:",e.name,e.message);process.exitCode=1}).finally(async()=>{if(server){server.closeAllConnections();await new Promise(ok=>server.close(ok))}fs.rmSync(temp,{recursive:true,force:true});process.exit(process.exitCode||0)});
