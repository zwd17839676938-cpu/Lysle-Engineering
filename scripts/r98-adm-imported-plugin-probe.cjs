'use strict';
// Actual original application import in a disposable synthetic storage directory.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),http=require('node:http'),assert=require('node:assert/strict'),{createRequire}=require('node:module');
const root='/app/server',r=createRequire(root+'/package.json'),Zip=r('adm-zip');
assert.equal(r('adm-zip/package.json').version,'0.6.1');assert.equal(r('yaml/package.json').version,'2.8.3');
const storage=fs.mkdtempSync(path.join(os.tmpdir(),'lysle-adm-joint-'));
process.env.STORAGE_DIR=storage;process.env.NODE_ENV='production';
const Imported=r('./utils/agents/imported.js');
const z=new Zip(),cfg={hubId:'untrusted-fixture-id',active:true,name:'Lysle benign fixture',entrypoint:{params:{}}};
z.addFile('plugin.json',Buffer.from(JSON.stringify(cfg)));z.addFile('handler.js',Buffer.from('module.exports = {};\n'));z.addFile('notes/readme.txt',Buffer.from('Synthetic local fixture\n'));
const data=z.toBuffer();
const server=http.createServer((req,res)=>{if(req.url!=='/fixture.zip'){res.writeHead(404);res.end();return}res.writeHead(200,{'Content-Type':'application/zip','Content-Length':data.length});res.end(data)});
(async()=>{
 try{
  await new Promise((ok,fail)=>{server.once('error',fail);server.listen(0,'127.0.0.1',ok)});
  const url='http://127.0.0.1:'+server.address().port+'/fixture.zip',id='r98-disposable-fixture';
  const absent=await Imported.importCommunityItemFromUrl(url,{id,manifest:{files:[]}});
  assert.equal(absent.success,false);
  const result=await Imported.importCommunityItemFromUrl(url,{id,manifest:{files:[{name:'plugin.json'}]}});
  assert.equal(result.success,true);assert.equal(result.error,null);
  const folder=path.join(storage,'plugins','agent-skills',id);
  const actual=JSON.parse(fs.readFileSync(path.join(folder,'plugin.json'),'utf8'));
  assert.equal(actual.hubId,id);assert.equal(actual.active,false);
  assert.equal(fs.readFileSync(path.join(folder,'handler.js'),'utf8'),'module.exports = {};\n');
  assert.equal(fs.readFileSync(path.join(folder,'notes/readme.txt'),'utf8'),'Synthetic local fixture\n');
  assert(!fs.existsSync(path.join(storage,'plugins','agent-skills',id+'.zip')));
  assert.equal(Imported.listImportedPlugins().length,1);assert.equal(Imported.deletePlugin(id),true);
  assert(!fs.existsSync(folder));
  console.log(JSON.stringify({version:'0.6.1',yaml42_retained:true,actual_imported_plugin_flow:true,synthetic_loopback_only:true,import_default_inactive:true,missing_manifest_denied:true,archive_removed:true,plugin_deleted:true,formal_repair:false}));
 }finally{await new Promise(ok=>server.close(ok));fs.rmSync(storage,{recursive:true,force:true})}
})().catch(e=>{console.error(e.name);process.exitCode=1});
