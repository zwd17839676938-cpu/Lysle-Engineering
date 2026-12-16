'use strict';
// A separate disposable image layer. Authenticate all publisher closure bytes;
// only the target AJV directory, the proven orphan and the lock may change.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=path.resolve(process.argv[2]),ctx=path.resolve(process.argv[3]),proof=JSON.parse(fs.readFileSync(path.join(ctx,'proof.json')));
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const lock=path.join(root,'yarn.lock'),target=path.join(root,proof.target),orphan=path.join(root,proof.orphan);
assert.equal(proof.target,'node_modules/@pinecone-database/pinecone/node_modules/ajv');assert.equal(proof.orphan,'node_modules/uri-js');
const excluded=new Set([lock,target,orphan]);
function files(dir){
  const r={};
  function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
    const q=path.join(d,e.name);if(d===dir&&e.name==='node_modules')continue;
    assert(!e.isSymbolicLink(),'publisher symlink');if(e.isDirectory())walk(q);else{assert(e.isFile());r[path.relative(dir,q)]={sha256:sha(q),mode:fs.statSync(q).mode&0o777}}
  }}walk(dir);return r
}
function bytesEqual(a,b){assert.deepEqual(Object.fromEntries(Object.entries(a).map(([k,v])=>[k,v.sha256])),Object.fromEntries(Object.entries(b).map(([k,v])=>[k,v.sha256])))}
function snapshot(){
  const h=crypto.createHash('sha256');let entries=0;
  function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
    const q=path.join(d,e.name);if(excluded.has(q))continue;
    const st=fs.lstatSync(q),kind=e.isDirectory()?'dir':e.isFile()?'file':e.isSymbolicLink()?'link':'other';
    assert(kind!=='other');h.update(JSON.stringify([path.relative(root,q),st.mode,st.uid,st.gid,kind,e.isFile()?sha(q):e.isSymbolicLink()?fs.readlinkSync(q):null])+'\n');entries++;
    if(e.isDirectory())walk(q)
  }}walk(root);return {entries,sha256:h.digest('hex')}
}
function within(a,b){return a===b||a.startsWith(b+path.sep)}
const mf=path.join(root,'package.json'),parent=path.join(path.dirname(path.dirname(target)),'package.json');
assert.equal(sha(mf),proof.root_sha256);const parentHash=sha(parent);
assert.equal(sha(lock),proof.original_lock_sha256);assert.equal(sha(path.join(ctx,'candidate.lock')),proof.candidate_lock_sha256);
assert.equal(Object.keys(proof.closure).length,18);
for(const [k,v] of Object.entries(proof.closure))bytesEqual(files(path.join(root,k)),files(path.join(ctx,v)));
const old=files(target),next=files(path.join(ctx,'new-target'));assert.equal(Object.keys(old).length,466);assert.equal(Object.keys(next).length,466);
assert(!fs.existsSync(path.join(target,'node_modules'))&&!fs.existsSync(path.join(orphan,'node_modules')));
const declarations=[];
for(const k of proof.control_paths){
 const m=JSON.parse(fs.readFileSync(path.join(root,k,'package.json')));
 for(const f of ['dependencies','optionalDependencies','peerDependencies'])if(m[f]&&Object.hasOwn(m[f],'uri-js'))declarations.push([k,f,m[f]['uri-js']]);
}
assert.deepEqual(declarations,[[proof.target,'dependencies','^4.4.1']]);
const uri=/(?:require\s*\(\s*|import\s*\(\s*|from\s+|import\s+)['"]uri-js(?:\/[^'"]*)?['"]/;
const bench=/(?:require\s*\(\s*|import\s*\(\s*|from\s+|import\s+)['"](?:fast-uri\/benchmark(?:\/[^'"]*)?|(?:\.\/|\.\.\/)benchmark\/benchmark(?:\.mjs)?)['"]/;
const refs=[],benchRefs=[];
function scan(d){for(const e of fs.readdirSync(d,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
 const p=path.join(d,e.name);if(e.isSymbolicLink()){
  const lexical=path.resolve(path.dirname(p),fs.readlinkSync(p));assert(!within(lexical,target)&&!within(lexical,orphan),'unexpected target symlink '+p);
  if(fs.existsSync(p)){const real=fs.realpathSync(p);assert(!within(real,target)&&!within(real,orphan),'unexpected target resolved link '+p)}continue
 }
 if(p===target||p===orphan)continue;
 if(e.isDirectory())scan(p);
 else if(e.isFile()&&/\.(?:js|cjs|mjs|ts|cts|mts)$/.test(e.name)&&!e.name.endsWith('.d.ts')){
  const s=fs.readFileSync(p,'utf8');if(uri.test(s))refs.push(path.relative(root,p));if(bench.test(s))benchRefs.push(path.relative(root,p))
 }
}}
scan(root);
assert.deepEqual(refs,[proof.benchmark.exact_publisher_script]);assert.deepEqual(benchRefs,[]);
assert.equal(sha(path.join(root,proof.benchmark.exact_publisher_script)),proof.benchmark.script_sha256);
assert.equal(sha(path.join(root,'node_modules/fast-uri/package.json')),proof.benchmark.manifest_sha256);
assert.equal(sha(path.join(root,'node_modules/fast-uri/index.js')),proof.benchmark.runtime_entry_sha256);
const before=snapshot(),st=fs.statSync(target);
fs.rmSync(orphan,{recursive:true});fs.rmSync(target,{recursive:true});fs.mkdirSync(target,{mode:st.mode&0o777});fs.chownSync(target,st.uid,st.gid);
for(const [k,v] of Object.entries(next)){const p=path.join(target,k);fs.mkdirSync(path.dirname(p),{recursive:true});fs.copyFileSync(path.join(ctx,'new-target',k),p);fs.chmodSync(p,v.mode);fs.chownSync(p,st.uid,st.gid);assert.equal(sha(p),v.sha256)}
assert.deepEqual(files(target),next);
fs.copyFileSync(path.join(ctx,'candidate.lock'),lock);assert.equal(sha(lock),proof.candidate_lock_sha256);
assert.equal(sha(mf),proof.root_sha256);assert.equal(sha(parent),parentHash);assert(!fs.existsSync(orphan));
for(const [k,v] of Object.entries(proof.closure))if(k!==proof.target&&k!==proof.orphan)bytesEqual(files(path.join(root,k)),files(path.join(ctx,v)));
assert.deepEqual(before,snapshot(),'non-target image file bytes or metadata changed');
console.log(JSON.stringify({publisher_bytes_verified:true,publisher_closure_roots:18,old_target_files:Object.keys(old).length,new_target_files:Object.keys(next).length,target_roots:1,orphan_roots_removed:1,root_and_parent_unchanged:true,non_target_tree:before,non_target_bytes_and_metadata_equal:true,shared_punycode_retained:true,retained_standalone_benchmark:refs[0],other_uri_references:[],benchmark_importers:benchRefs,benchmark_execution_accepted:false,candidate_lock_sha256:sha(lock),formal_repair:false}));
