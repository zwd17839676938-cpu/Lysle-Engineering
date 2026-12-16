'use strict';
// Separate disposable image layer, exact publisher payloads and only six manifests.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=path.resolve(process.argv[2]),ctx=path.resolve(process.argv[3]),lock=path.join(root,'yarn.lock'),local=path.join(root,'r98-local');
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const proof=JSON.parse(fs.readFileSync(path.join(ctx,'proof.json')));
const names=['exceljs','@azure/msal-node','uuid-apikey'],targets=names.map(n=>path.join(root,'node_modules',n,'node_modules/uuid'));
assert.deepEqual([...proof.target_paths].sort(),targets.map(p=>path.relative(root,p)).sort());
assert.deepEqual(proof.parent_edits.map(x=>x.parent).sort(),[...names].sort());
const parents=proof.parent_edits.map((x,i)=>({...x,i,dir:path.join(root,'node_modules',x.parent)}));
const excluded=new Set([lock,...targets,...parents.map(x=>path.join(x.dir,'package.json')),...parents.map(x=>path.join(local,x.local_archive)),...proof.target_cli_links.map(x=>path.join(root,x.path))]);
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
assert(fs.statSync(local).isDirectory());
const rootManifest=sha(path.join(root,'package.json')),old=files(path.join(ctx,'old-target')),next=files(path.join(ctx,'new-target'));
assert.equal(old.size,66);assert.equal(next.size,190);
for(const t of targets){assert(!fs.existsSync(path.join(t,'node_modules')));bytesEqual(files(t),old)}
for(const x of parents){bytesEqual(files(x.dir),files(path.join(ctx,'parent-'+x.i)));assert.equal(sha(path.join(x.dir,'package.json')),x.original_manifest_sha256);assert(!fs.existsSync(path.join(local,x.local_archive)))}
const before=snapshot();
for(const t of targets){
 const st=fs.statSync(t);fs.rmSync(t,{recursive:true});fs.mkdirSync(t,{mode:st.mode&0o777});fs.chownSync(t,st.uid,st.gid);
 for(const [n,meta] of next){const q=path.join(t,n);fs.mkdirSync(path.dirname(q),{recursive:true});fs.copyFileSync(path.join(ctx,'new-target',n),q);fs.chmodSync(q,meta.mode);fs.chownSync(q,st.uid,st.gid);assert.equal(sha(q),meta.sha256)}
 assert.deepEqual(files(t),next)
}
for(const x of parents){
 const dst=path.join(x.dir,'package.json');fs.copyFileSync(path.join(ctx,'parent-'+x.i+'.json'),dst);
 assert.equal(sha(dst),x.candidate_manifest_sha256);
 const a=files(path.join(ctx,'parent-'+x.i)),b=files(x.dir);a.delete('package.json');b.delete('package.json');bytesEqual(a,b);
 const tar=path.join(local,x.local_archive);fs.copyFileSync(path.join(ctx,x.local_archive),tar);assert.equal(sha(tar),x.local_sha256)
}
assert.equal(proof.target_cli_links.length,3);
for(const l of proof.target_cli_links){const q=path.join(root,l.path);assert.equal(fs.readlinkSync(q),l.before);const st=fs.lstatSync(q);fs.unlinkSync(q);fs.symlinkSync(l.after,q);fs.lchownSync(q,st.uid,st.gid);assert(fs.statSync(q).isFile());fs.accessSync(q,fs.constants.X_OK)}
fs.copyFileSync(path.join(ctx,'candidate.lock'),lock);assert.equal(sha(lock),proof.candidate_lock_sha256);
assert.equal(sha(path.join(root,'package.json')),rootManifest);
assert.equal(JSON.parse(fs.readFileSync(path.join(root,'node_modules/uuid/package.json'))).version,'9.0.1');
assert.deepEqual(before,snapshot(),'non-target image file bytes or metadata changed');
console.log(JSON.stringify({publisher_bytes_verified:true,old_target_files:old.size,new_target_files:next.size,target_roots:3,local_parent_manifests:3,non_target_tree:before,non_target_bytes_and_metadata_equal:true,original_root_manifest_unchanged:true,candidate_lock_sha256:sha(lock),formal_repair:false}));
