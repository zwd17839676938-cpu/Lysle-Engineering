'use strict';
// A separate disposable image layer, no registry access or lifecycle scripts.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=path.resolve(process.argv[2]),ctx=path.resolve(process.argv[3]),target=path.join(root,'node_modules/diff'),lock=path.join(root,'yarn.lock');
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const manifest=p=>JSON.parse(fs.readFileSync(path.join(p,'package.json'),'utf8'));
function files(dir){
  const r=new Map();
  function visit(d){for(const e of fs.readdirSync(d,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
    const q=path.join(d,e.name);assert(!e.isSymbolicLink(),'package symlink');
    if(e.isDirectory())visit(q);else{assert(e.isFile());r.set(path.relative(dir,q),{sha256:sha(q),mode:fs.statSync(q).mode&0o777})}
  }}visit(dir);return r
}
function snapshot(){
  const h=crypto.createHash('sha256');let entries=0;
  function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
    const q=path.join(d,e.name);if(q===target||q===lock||q===path.join(root,'package.json'))continue;
    const st=fs.lstatSync(q),kind=e.isDirectory()?'dir':e.isFile()?'file':e.isSymbolicLink()?'link':'other';
    assert(kind!=='other','unsupported application node');
    h.update(JSON.stringify([path.relative(root,q),st.mode,st.uid,st.gid,kind,e.isFile()?sha(q):e.isSymbolicLink()?fs.readlinkSync(q):null])+'\n');entries++;
    if(e.isDirectory())walk(q)
  }}walk(root);return {entries,sha256:h.digest('hex')}
}
assert(fs.lstatSync(target).isDirectory()&&!fs.lstatSync(target).isSymbolicLink());
assert(fs.lstatSync(lock).isFile());assert.equal(sha(lock),sha(path.join(ctx,'original.lock')));
const old=path.join(ctx,'old'),next=path.join(ctx,'new');
assert.equal(manifest(target).version,'7.0.0');assert.equal(manifest(old).version,'7.0.0');assert.equal(manifest(next).version,'8.0.4');
const a=files(old),b=files(next),actual=files(target);
assert.equal(a.size,31);assert.equal(b.size,136);
assert.deepEqual([...actual].map(([n,x])=>[n,x.sha256]),[...a].map(([n,x])=>[n,x.sha256]));
const rootManifest=path.join(root,'package.json');assert.equal(sha(rootManifest),sha(path.join(ctx,'original.package.json')));
const before=snapshot(),oldRoot=sha(rootManifest),targetMode=fs.statSync(target).mode&0o777;
fs.rmSync(target,{recursive:true});fs.mkdirSync(target,{mode:targetMode});
for(const [n,meta] of b){const q=path.join(target,n);fs.mkdirSync(path.dirname(q),{recursive:true});fs.copyFileSync(path.join(next,n),q);fs.chmodSync(q,meta.mode);assert.equal(sha(q),meta.sha256)}
fs.copyFileSync(path.join(ctx,'candidate.lock'),lock);assert.equal(sha(lock),sha(path.join(ctx,'candidate.lock')));
assert.deepEqual(files(target),b);fs.copyFileSync(path.join(ctx,'candidate.package.json'),rootManifest);assert.equal(sha(rootManifest),sha(path.join(ctx,'candidate.package.json')));
assert.equal(JSON.parse(fs.readFileSync(path.join(root,'node_modules/yaml/package.json'))).version,'2.8.3');
assert.equal(manifest(path.join(root,'node_modules/adm-zip')).version,'0.6.1');
const after=snapshot();assert.deepEqual(before,after,'non-target application tree differs');
console.log(JSON.stringify({publisher_bytes_verified:true,old_files:a.size,new_files:b.size,non_target_tree:after,non_target_bytes_and_metadata_equal:true,original_root_manifest_sha256:oldRoot,candidate_root_manifest_sha256:sha(rootManifest),accepted_yaml_retained:true,accepted_adm_zip_retained:true,candidate_lock_sha256:sha(lock),formal_repair:false}));
