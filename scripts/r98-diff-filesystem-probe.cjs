'use strict';
// Actual original filesystem consumer with synthetic local files only.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto'),assert=require('node:assert/strict'),{createRequire}=require('node:module');
const root='/app/server',r=createRequire(root+'/package.json');
assert.equal(r('diff/package.json').version,'8.0.4');assert.equal(r('yaml/package.json').version,'2.8.3');assert.equal(r('adm-zip/package.json').version,'0.6.1');
const temp=fs.mkdtempSync(path.join(os.tmpdir(),'lysle-diff-joint-'));
process.env.STORAGE_DIR=path.join(temp,'storage');process.env.NODE_ENV='production';process.env.ANYTHING_LLM_RUNTIME='docker';
assert(!process.env.JEST_WORKER_ID);
process.env.SIG_KEY=crypto.randomBytes(32).toString('hex');process.env.SIG_SALT=crypto.randomBytes(32).toString('hex');
const env=path.join(root,'.env'),digest=()=>fs.existsSync(env)?crypto.createHash('sha256').update(fs.readFileSync(env)).digest('hex'):null,beforeEnv=digest();
assert.equal(process.getuid(),1000);
const status=fs.readFileSync('/proc/self/status','utf8');assert(/^CapEff:\s+0+$/m.test(status)&&/^NoNewPrivs:\s+1$/m.test(status));
assert(fs.readFileSync('/proc/self/mountinfo','utf8').split('\n').map(l=>l.split(' ')).some(l=>l[4]==='/'&&l[5].split(',').includes('ro')));
const manager=r('./utils/agents/aibitat/plugins/filesystem/lib.js'),diff=r('diff');
(async()=>{
 try{
  assert(manager.isToolAvailable());await manager.ensureInitialized();
  const allowed=path.join(process.env.STORAGE_DIR,'anythingllm-fs');assert.deepEqual(manager.getAllowedDirectories(),[allowed]);
  const file=await manager.validatePath('fixture.txt'),outside=path.join(temp,'outside.txt');
  const a='alpha\r\nbeta\r\n',b='alpha\r\ngamma\r\n';
  await manager.writeFileContent(file,a);fs.writeFileSync(outside,'outside synthetic fixture');
  const edits=[{oldText:'beta',newText:'gamma'}];
  const preview=await manager.applyFileEdits(await manager.validatePath(file),edits,true);
  assert.equal(fs.readFileSync(file,'utf8'),a);
  assert(preview.includes('-beta\n')&&preview.includes('+gamma\n'));
  const patch=preview.slice(preview.indexOf('\n')+1,preview.lastIndexOf('```'));
  assert.equal(diff.applyPatch(a.replaceAll('\r\n','\n'),patch),b.replaceAll('\r\n','\n'));
  const actual=await manager.applyFileEdits(await manager.validatePath(file),edits,false);
  assert.equal(actual,preview);assert.equal(fs.readFileSync(file,'utf8'),b);
  await assert.rejects(manager.applyFileEdits(await manager.validatePath(file),[{oldText:'not-present',newText:'bad'}],false),/Could not find exact match/);
  assert.equal(fs.readFileSync(file,'utf8'),b);
  await assert.rejects(manager.validatePath(outside),/Access denied/);
  const link=path.join(allowed,'outside-link');fs.symlinkSync(outside,link);
  await assert.rejects(manager.validatePath(link),/Access denied/);
  assert.equal(fs.readFileSync(outside,'utf8'),'outside synthetic fixture');assert.equal(digest(),beforeEnv);
  assert(!fs.readdirSync(allowed).some(x=>x.endsWith('.tmp')));
  console.log(JSON.stringify({version:'8.0.4',actual_filesystem_consumer:true,dry_run_unchanged:true,unified_diff_roundtrip:true,actual_edit_crlf_preserved:true,missing_edit_denied:true,outside_path_denied:true,outside_symlink_denied:true,outside_fixture_unchanged:true,temporary_files_cleaned:true,read_only_root:true,nonroot_capabilityless:true,env_file_unchanged:true,yaml42_retained:true,adm43_retained:true,formal_repair:false}));
 }finally{fs.rmSync(temp,{recursive:true,force:true})}
})().catch(e=>{console.error(e.name,e.message);process.exitCode=1});
