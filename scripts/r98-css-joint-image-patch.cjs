'use strict';
// Separate disposable image layer; verify original publisher bytes before patch.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=path.resolve(process.argv[2]),ctx=path.resolve(process.argv[3]),target=path.join(root,'node_modules/css-what'),lock=path.join(root,'yarn.lock'),local=path.join(root,'r98-local');
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const proof=JSON.parse(fs.readFileSync(path.join(ctx,'proof.json')));
const parents=proof.local_parents.map(x=>({...x,dir:path.join(root,'node_modules',x.name)}));
const excluded=new Set([target,lock,local,...parents.map(x=>path.join(x.dir,'package.json'))]);
function files(dir){
  const r=new Map();
  function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
    const q=path.join(d,e.name);if(d===dir&&e.name==='node_modules')continue;
    assert(!e.isSymbolicLink(),'publisher symlink');if(e.isDirectory())walk(q);else{assert(e.isFile());r.set(path.relative(dir,q),{sha256:sha(q),mode:fs.statSync(q).mode&0o777})}
  }}walk(dir);return r
}
function bytesEqual(a,b){assert.deepEqual([...a].map(([n,x])=>[n,x.sha256]),[...b].map(([n,x])=>[n,x.sha256]))}
function snapshot(){
  const h=crypto.createHash('sha256');let entries=0;
  function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
    const q=path.join(d,e.name);if(excluded.has(q))continue;
    const st=fs.lstatSync(q),kind=e.isDirectory()?'dir':e.isFile()?'file':e.isSymbolicLink()?'link':'other';
    assert(kind!=='other');h.update(JSON.stringify([path.relative(root,q),st.mode,st.uid,st.gid,kind,e.isFile()?sha(q):e.isSymbolicLink()?fs.readlinkSync(q):null])+'\n');entries++;
    if(e.isDirectory())walk(q)
  }}walk(root);return {entries,sha256:h.digest('hex')}
}
assert.equal(sha(lock),proof.original_lock_sha256);
assert.equal(sha(path.join(ctx,'candidate.lock')),proof.candidate_lock_sha256);
assert(!fs.existsSync(local));
const rootManifest=sha(path.join(root,'package.json'));
const old=files(path.join(ctx,'old-target')),next=files(path.join(ctx,'new-target'));
assert.equal(old.size,27);assert.equal(next.size,28);bytesEqual(files(target),old);
for(const x of parents){bytesEqual(files(x.dir),files(path.join(ctx,x.name)));assert.equal(sha(path.join(x.dir,'package.json')),x.original_manifest_sha256)}
const before=snapshot(),st=fs.statSync(target);
assert(!fs.existsSync(path.join(target,'node_modules')),'unexpected nested target dependencies');
fs.rmSync(target,{recursive:true});fs.mkdirSync(target,{mode:st.mode&0o777});fs.chownSync(target,st.uid,st.gid);
for(const [n,meta] of next){
  const q=path.join(target,n);fs.mkdirSync(path.dirname(q),{recursive:true});fs.copyFileSync(path.join(ctx,'new-target',n),q);fs.chmodSync(q,meta.mode);fs.chownSync(q,st.uid,st.gid);assert.equal(sha(q),meta.sha256)
}
assert.deepEqual(files(target),next);
fs.mkdirSync(local,{mode:0o755});
for(const x of parents){
  const dst=path.join(x.dir,'package.json');fs.copyFileSync(path.join(ctx,x.name+'.manifest.json'),dst);
  assert.equal(sha(dst),x.candidate_manifest_sha256);
  const old=files(path.join(ctx,x.name)),now=files(x.dir);old.delete('package.json');now.delete('package.json');bytesEqual(old,now);
  const tar=path.join(root,x.local_archive);fs.copyFileSync(path.join(ctx,path.basename(tar)),tar);assert.equal(sha(tar),x.local_sha256);
}
fs.copyFileSync(path.join(ctx,'candidate.lock'),lock);assert.equal(sha(lock),proof.candidate_lock_sha256);
assert.equal(sha(path.join(root,'package.json')),rootManifest);
assert.equal(JSON.parse(fs.readFileSync(path.join(root,'node_modules/yaml/package.json'))).version,'2.8.3');
assert.equal(JSON.parse(fs.readFileSync(path.join(root,'node_modules/adm-zip/package.json'))).version,'0.6.1');
assert.equal(JSON.parse(fs.readFileSync(path.join(root,'node_modules/diff/package.json'))).version,'8.0.4');
assert.deepEqual(before,snapshot(),'non-target application bytes or metadata changed');
console.log(JSON.stringify({publisher_bytes_verified:true,old_target_files:old.size,new_target_files:next.size,local_parent_manifests:parents.length,non_target_tree:before,non_target_bytes_and_metadata_equal:true,original_root_manifest_unchanged:true,candidate_lock_sha256:sha(lock),formal_repair:false}));
