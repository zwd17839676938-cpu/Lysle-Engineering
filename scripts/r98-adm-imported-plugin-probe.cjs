'use strict';
// Actual original application import in a disposable synthetic storage directory.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),http=require('node:http'),assert=require('node:assert/strict'),{createRequire}=require('node:module');
const root='/app/server',r=createRequire(root+'/package.json'),Zip=r('adm-zip');
assert.equal(r('adm-zip/package.json').version,'0.6.1');assert.equal(r('yaml/package.json').version,'2.8.3');
const storage=fs.mkdtempSync(path.join(os.tmpdir(),'lysle-adm-joint-'));
process.env.STORAGE_DIR=storage;process.env.NODE_ENV='production';
// Original EncryptionManager supports preassigned SIG_KEY/SIG_SALT.
// Keep the original root filesystem read-only, no .env write and no test bypass.
const crypto=require('node:crypto');
assert(!process.env.JEST_WORKER_ID,'test persistence bypass forbidden');
process.env.SIG_KEY=crypto.randomBytes(32).toString('hex');
process.env.SIG_SALT=crypto.randomBytes(32).toString('hex');
assert.notEqual(process.env.SIG_KEY,process.env.SIG_SALT);
const envFile=path.join(root,'.env');
const envBefore=fs.existsSync(envFile)?crypto.createHash('sha256').update(fs.readFileSync(envFile)).digest('hex'):null;
const Imported=r('./utils/agents/imported.js');
const {EncryptionManager}=r('./utils/EncryptionManager');
const manager=new EncryptionManager();
const plaintext='Lysle disposable encryption fixture';
const ciphertext=manager.encrypt(plaintext);
assert(ciphertext&&ciphertext!==plaintext);
assert.equal(manager.decrypt(ciphertext),plaintext);
assert.equal(fs.existsSync(envFile)?crypto.createHash('sha256').update(fs.readFileSync(envFile)).digest('hex'):null,envBefore,'original .env changed');
assert.equal(process.getuid(),1000);
const status=fs.readFileSync('/proc/self/status','utf8');
assert(/^CapEff:\s+0+$/m.test(status)&&/^NoNewPrivs:\s+1$/m.test(status),'process security controls');
const mountinfo=fs.readFileSync('/proc/self/mountinfo','utf8').split('\n').map(l=>l.split(' '));
assert(mountinfo.some(l=>l[4]==='/'&&l[5].split(',').includes('ro')),'root filesystem must remain read-only');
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
  assert.equal(fs.existsSync(envFile)?crypto.createHash('sha256').update(fs.readFileSync(envFile)).digest('hex'):null,envBefore,'original .env changed after import');
  console.log(JSON.stringify({preassigned_ephemeral_encryption:true,encryption_roundtrip:true,env_file_unchanged:true,read_only_root:true,nonroot_capabilityless:true,version:'0.6.1',yaml42_retained:true,actual_imported_plugin_flow:true,synthetic_loopback_only:true,import_default_inactive:true,missing_manifest_denied:true,archive_removed:true,plugin_deleted:true,formal_repair:false}));
 }finally{await new Promise(ok=>server.close(ok));fs.rmSync(storage,{recursive:true,force:true})}
})().catch(e=>{console.error(e.name);process.exitCode=1});
