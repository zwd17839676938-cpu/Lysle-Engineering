"use strict";
// Apply only the authenticated Multer target, root selector, lock and seven
// demonstrably orphaned physical roots to a separate disposable image layer.
const fs=require("node:fs"),path=require("node:path"),crypto=require("node:crypto"),assert=require("node:assert/strict"),{createRequire}=require("node:module");
const root=path.resolve(process.argv[2]),ctx=path.resolve(process.argv[3]),proof=JSON.parse(fs.readFileSync(path.join(ctx,"proof.json")));
const sha=p=>crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const target=path.join(root,proof.target),orphans=proof.orphans.map(x=>path.join(root,x));
assert.equal(proof.target,"node_modules/multer");assert.deepEqual(proof.orphans,["node_modules/buffer-from","node_modules/concat-stream","node_modules/typedarray"]);
const excluded=new Set([target,...orphans,path.join(root,"package.json"),path.join(root,"yarn.lock")]);
function inside(p,dirs){return dirs.some(q=>p===q||p.startsWith(q+path.sep))}
function files(dir){const r={};function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
 const q=path.join(d,e.name);if(d===dir&&e.name==="node_modules")continue;
 assert(!e.isSymbolicLink(),"publisher symlink "+q);if(e.isDirectory())walk(q);else{assert(e.isFile());r[path.relative(dir,q)]={sha256:sha(q),mode:fs.statSync(q).mode&0o777}}
}}walk(dir);return r}
function byteMap(o){return Object.fromEntries(Object.entries(o).map(([k,v])=>[k,v.sha256]))}
function snapshot(base,skip=new Set()){if(!fs.existsSync(base))return {exists:false};const h=crypto.createHash("sha256");let entries=0;function walk(d){
 for(const e of fs.readdirSync(d,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){
 const q=path.join(d,e.name);if(skip.has(q))continue;const s=fs.lstatSync(q),kind=e.isDirectory()?"dir":e.isFile()?"file":e.isSymbolicLink()?"link":"other";assert(kind!=="other");
 h.update(JSON.stringify([path.relative(base,q),s.mode,s.uid,s.gid,kind,e.isFile()?sha(q):e.isSymbolicLink()?fs.readlinkSync(q):null])+"\n");entries++;if(e.isDirectory())walk(q)
 }}walk(base);let s=fs.lstatSync(base);return {exists:true,entries,sha256:h.digest("hex"),mode:s.mode,uid:s.uid,gid:s.gid}}
function chain(names){let parent=path.join(root,"package.json");return names.map(name=>{
 const manifest=JSON.parse(fs.readFileSync(parent));const declaration=manifest.dependencies?.[name];assert.equal(typeof declaration,"string");
 const child=fs.realpathSync(createRequire(parent).resolve(name+"/package.json"));assert(child.startsWith(root+path.sep));
 const m=JSON.parse(fs.readFileSync(child));assert.equal(m.name,name);const row={parent:path.relative(root,parent),name,selector:declaration,path:path.relative(root,path.dirname(child)),version:m.version,manifest_sha256:sha(child)};parent=child;return row
})}
function resolution(old){const r={retained:chain(["exceljs","unzipper","fstream","mkdirp","minimist"])};if(old)r.old_target=chain(["multer","mkdirp","minimist"]);return r}
const oldResolution=resolution(true);assert.deepEqual(oldResolution,proof.original_resolution);
assert.equal(sha(path.join(root,"package.json")),proof.original_root_sha256);
assert.equal(sha(path.join(root,"yarn.lock")),proof.original_lock_sha256);
assert.equal(sha(path.join(ctx,"candidate-joint-package.json")),proof.candidate_root_sha256);
assert.equal(sha(path.join(ctx,"candidate.lock")),proof.candidate_lock_sha256);
assert.equal(Object.keys(proof.closure).length,23);
for(const [k,v] of Object.entries(proof.closure))assert.deepEqual(byteMap(files(path.join(root,k))),byteMap(files(path.join(ctx,v))),"exact original publisher "+k);
const removed=new Set(proof.removed_paths);assert.equal(removed.size,7);
const physical=new Set(proof.control_paths);
function resolve(p,n){let q=p;while(true){const k=path.posix.join(q,"node_modules",n);if(physical.has(k))return k;if(!q||q===".")return null;q=path.posix.dirname(q);if(q===".")q=""}}
const incoming=[],blocked=[];for(const k of physical){const m=JSON.parse(fs.readFileSync(path.join(root,k,"package.json")));for(const f of ["dependencies","optionalDependencies","peerDependencies"])for(const [n,selector] of Object.entries(m[f]||{})){
 const r=resolve(k,n);if(removed.has(r)){incoming.push({parent:k,field:f,name:n,selector,resolved:r});if(!removed.has(k)&&!(k===proof.target&&!["append-field","busboy","type-is"].includes(n)))blocked.push(r)}
}}assert.deepEqual(blocked,[]);
const direct=[],links=[],consumers=[];const exclusion=[target,...orphans];
const rx=/(?:require\s*\(\s*|import\s*\(\s*|from\s+|import\s+)['"](?:concat-stream|buffer-from|typedarray)(?:\/[^'"]*)?['"]/;
const mx=/(?:require\s*\(\s*|import\s*\(\s*|from\s+|import\s+)['"]multer(?:\/[^'"]*)?['"]/;
function scan(d){for(const e of fs.readdirSync(d,{withFileTypes:true})){const p=path.join(d,e.name);if(inside(p,exclusion))continue;const k=path.relative(root,p);if(e.isSymbolicLink()){
 const target=path.resolve(path.dirname(p),fs.readlinkSync(p));if(inside(target,exclusion)||(fs.existsSync(p)&&inside(fs.realpathSync(p),exclusion)))links.push(k);continue
 }if(e.isDirectory())scan(p);else if(e.isFile()&&/\.(?:js|cjs|mjs|ts|cts|mts)$/.test(e.name)&&!e.name.endsWith(".d.ts")){
 const s=fs.readFileSync(p,"utf8");if(rx.test(s))direct.push(k);if(!inside(p,[path.join(root,"node_modules")])&&mx.test(s))consumers.push({path:k,sha256:sha(p)})
 }}}
scan(root);assert.deepEqual(direct,[]);assert.deepEqual(links,[]);assert.deepEqual(consumers.sort((a,b)=>a.path.localeCompare(b.path)),proof.source_reference.actual_application_multer_importers);
const before=snapshot(root,excluded),nested=path.join(target,"node_modules"),nestedBefore=snapshot(nested),st=fs.lstatSync(target);
assert(!proof.control_paths.some(k=>k.startsWith(proof.target+"/")));
for(const p of orphans){assert(fs.lstatSync(p).isDirectory()&&!fs.lstatSync(p).isSymbolicLink());fs.rmSync(p,{recursive:true})}
for(const e of fs.readdirSync(target)){if(e!=="node_modules")fs.rmSync(path.join(target,e),{recursive:true})}
const next=files(path.join(ctx,"new-target"));assert.equal(Object.keys(next).length,12);
for(const [k,v] of Object.entries(next)){const p=path.join(target,k);fs.mkdirSync(path.dirname(p),{recursive:true});fs.copyFileSync(path.join(ctx,"new-target",k),p);fs.chmodSync(p,v.mode);fs.chownSync(p,st.uid,st.gid);assert.equal(sha(p),v.sha256)}
assert.deepEqual(files(target),next);assert.deepEqual(nestedBefore,snapshot(nested));
fs.copyFileSync(path.join(ctx,"candidate-joint-package.json"),path.join(root,"package.json"));
fs.copyFileSync(path.join(ctx,"candidate.lock"),path.join(root,"yarn.lock"));
assert.equal(sha(path.join(root,"package.json")),proof.candidate_root_sha256);assert.equal(sha(path.join(root,"yarn.lock")),proof.candidate_lock_sha256);
for(const [k,v] of Object.entries(proof.closure))if(k!==proof.target&&!removed.has(k))assert.deepEqual(byteMap(files(path.join(root,k))),byteMap(files(path.join(ctx,v))),"retained official publisher "+k);
assert.deepEqual(before,snapshot(root,excluded));const candidateResolution=resolution(false);assert.deepEqual(candidateResolution,proof.candidate_resolution);
console.log(JSON.stringify({publisher_bytes_verified:true,publisher_closure_roots:23,actual_target_publisher_files:12,removed_physical_roots:proof.removed_paths,removed_subtrees:proof.orphans,actual_orphan_incoming:incoming,non_target_tree:before,non_target_bytes_and_metadata_equal:true,nested_before:nestedBefore,nested_preserved:true,actual_root_selector_only_changed:true,candidate_lock_exact:true,original_resolution:oldResolution,candidate_resolution:candidateResolution,formal_repair:false}));
