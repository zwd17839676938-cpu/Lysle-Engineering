const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=path.resolve('source/anythingllm/server'),base=path.join(root,'node_modules'),candidate=path.resolve(process.env.RUNNER_TEMP,'r98-official-parser-fixture','node_modules');
const manifest=p=>JSON.parse(fs.readFileSync(path.join(p,'package.json'),'utf8'));
const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
function list(dir){const out=[];function scan(d){if(!fs.existsSync(d))return;for(const e of fs.readdirSync(d,{withFileTypes:true})){if(e.name.startsWith('.'))continue;assert(!e.isSymbolicLink());if(!e.isDirectory())continue;const q=path.join(d,e.name);if(e.name.startsWith('@')){for(const t of fs.readdirSync(q,{withFileTypes:true})){assert(!t.isSymbolicLink());if(t.isDirectory())visit(path.join(q,t.name))}}else visit(q)}}function visit(p){assert(fs.existsSync(path.join(p,'package.json')));out.push(p);scan(path.join(p,'node_modules'))}scan(dir);return out}
const proof=JSON.parse(fs.readFileSync('publisher-input/target-lock-proof.json','utf8'));
const oldRoots=list(base).filter(p=>{const m=manifest(p);return m.name===proof.only_target&&m.version===proof.before});
const newRoots=list(candidate).filter(p=>{const m=manifest(p);return m.name===proof.only_target&&m.version===proof.after});
assert(oldRoots.length>0&&newRoots.length>0);
const fresh=newRoots[0];
function resolveFrom(p,n){let d=p;while(d===candidate||d.startsWith(candidate+path.sep)){const q=path.join(d,'node_modules',n);if(fs.existsSync(path.join(q,'package.json')))return q;d=path.dirname(d)}
  const q=path.join(candidate,n);assert(fs.existsSync(path.join(q,'package.json')),n);return q}
const paths=[];
function closure(p,stack=[]){const m=manifest(p),id=m.name+'@'+m.version;assert(!stack.includes(id),'cycle requires separate topology proof');
  const deps={...(m.dependencies||{}),...(m.optionalDependencies||{})};return {source:p,name:m.name,version:m.version,children:Object.keys(deps).sort().map(n=>closure(resolveFrom(p,n),[...stack,id]))}}
const tree=closure(fresh);
const prior=JSON.parse(fs.readFileSync('publisher-input/isolated-topology-proof.json','utf8'));
const expectedIds=new Set([...prior.copied_package_roots,...prior.reused_exact_closure_roots].map(r=>r.name+'@'+r.version));
// Every retained reused root has descendants; compare the full closure against the
// original frozen selector map separately in the fixture verification step.
const actualIds=new Set();function ids(t){actualIds.add(t.name+'@'+t.version);t.children.forEach(ids)}ids(tree);
assert([...expectedIds].every(x=>actualIds.has(x)));
for(const row of prior.copied_package_roots){
  const found=[];function find(t){if(t.name===row.name&&t.version===row.version)found.push(t);t.children.forEach(find)}find(tree);
  assert(found.length&&found.every(t=>hash(path.join(t.source,'package.json'))===row.manifest_sha256));
}

function treeIdentity(t){return [t.name,t.version,t.children.map(treeIdentity)]}
for(const n of newRoots)assert.deepEqual(treeIdentity(closure(n)),treeIdentity(tree));
function snapshot(){const h=crypto.createHash('sha256');let count=0;function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){const q=path.join(d,e.name);if(oldRoots.some(r=>q===r||q.startsWith(r+path.sep)))continue;if(e.isDirectory())walk(q);else{const st=fs.lstatSync(q);h.update(JSON.stringify([path.relative(base,q),st.mode,st.size,e.isSymbolicLink()?fs.readlinkSync(q):e.isFile()?hash(q):'special'])+'\n');count++}}}walk(base);return {files:count,sha256:h.digest('hex')}}
function resolveBase(p,n){let d=p;while(d===root||d.startsWith(root+path.sep)){const q=path.join(d,'node_modules',n);if(fs.existsSync(path.join(q,'package.json')))return q;d=path.dirname(d)}return null}
function packageBytes(p){const h=crypto.createHash('sha256');function walk(d){for(const e of fs.readdirSync(d,{withFileTypes:true}).sort((a,b)=>a.name.localeCompare(b.name))){if(e.name==='node_modules')continue;const q=path.join(d,e.name);assert(!e.isSymbolicLink());if(e.isDirectory())walk(q);else{assert(e.isFile());h.update(JSON.stringify([path.relative(p,q),fs.statSync(q).mode&0o777,hash(q)])+'\n')}}}walk(p);return h.digest('hex')}
const byteCache=new Map();const bytes=p=>{if(!byteCache.has(p))byteCache.set(p,packageBytes(p));return byteCache.get(p)};
function equivalent(t,d,stack=[]){if(!d)return false;const m=manifest(d);if(m.name!==t.name||m.version!==t.version||bytes(t.source)!==bytes(d))return false;
  const key=d+'|'+t.source;assert(!stack.includes(key),'cycle requires separate proof');
  return t.children.every(c=>equivalent(c,resolveBase(d,c.name),[...stack,key]))}
const reused=[];let forceNames=new Set();
function copyPackage(t,d,chain=[]){assert(!fs.existsSync(d));fs.mkdirSync(d,{recursive:true});
  function copy(src,dst){for(const e of fs.readdirSync(src,{withFileTypes:true})){if(e.name==='node_modules')continue;assert(!e.isSymbolicLink());const a=path.join(src,e.name),b=path.join(dst,e.name);if(e.isDirectory()){fs.mkdirSync(b);copy(a,b)}else{assert(e.isFile());fs.copyFileSync(a,b);fs.chmodSync(b,fs.statSync(a).mode&0o777);assert.equal(hash(a),hash(b))}}}copy(t.source,d);
  const m=manifest(d);assert.equal(m.name,t.name);assert.equal(m.version,t.version);paths.push({path:path.relative(base,d),name:m.name,version:m.version,manifest_sha256:hash(path.join(d,'package.json'))});
  for(const c of t.children){const childChain=[...chain,c.name];const key=JSON.stringify(childChain);const force=[...forceNames].some(k=>{const p=JSON.parse(k);return childChain.every((n,i)=>p[i]===n)});const found=resolveBase(d,c.name);if(!force&&equivalent(c,found)){reused.push({parent:path.relative(base,d),path:path.relative(base,found),name:c.name,version:c.version});continue}
    copyPackage(c,path.join(d,'node_modules',c.name),childChain)}
}
assert(proof.only_target==='body-parser'&&proof.before==='1.20.4'&&proof.after==='1.20.9');
const inTarget=p=>oldRoots.some(r=>p===r||p.startsWith(r+path.sep));
function edgeSnapshot(){
  const rows=[];
  for(const p of [root,...list(base)].filter(p=>!inTarget(p)).sort()){
    const m=manifest(p);
    for(const field of ['dependencies','optionalDependencies','peerDependencies']){
      for(const [name,range] of Object.entries(m[field]||{}).sort((a,b)=>a[0].localeCompare(b[0]))){
        const q=resolveBase(p,name);
        if(q&&inTarget(q)){
          // A direct reference to the precise changed physical target is expected.
          // No other dependency in an outside package can be hidden by this category.
          const t=manifest(q);assert(oldRoots.includes(q)&&name===proof.only_target&&t.name===proof.only_target);
          rows.push({parent:path.relative(root,p),field,name,range,resolved:path.relative(root,q),targetReference:true,version:t.version,manifest_sha256:hash(path.join(q,'package.json'))});
        }else{
          const t=q?manifest(q):null;
          rows.push({parent:path.relative(root,p),field,name,range,resolved:q?path.relative(root,q):null,targetReference:false,version:t?t.version:null,manifest_sha256:q?hash(path.join(q,'package.json')):null});
        }
      }
    }
  }
  return rows;
}
const edgesBefore=edgeSnapshot();
const before=snapshot();
const cp=require('node:child_process');
function graph(raw){const out=new Map();function walk(x,chain=[]){assert(!x.invalid&&!x.problems);for(const [n,c] of Object.entries(x.dependencies||{})){const k=[...chain,n];out.set(JSON.stringify(k),c.version);walk(c,k)}}walk(JSON.parse(raw));return out}
const originalGraph=graph(fs.readFileSync('latest/actual-npm.json','utf8'));
const targetPaths=[...originalGraph].filter(([k,v])=>JSON.parse(k).at(-1)===proof.only_target&&v===proof.before).map(([k])=>JSON.parse(k));
assert(targetPaths.length);
function inLogicalTarget(k){const q=JSON.parse(k);return targetPaths.some(r=>r.every((n,i)=>q[i]===n))}
const oldOut=new Map([...originalGraph].filter(([k])=>!inLogicalTarget(k)));
function place(names){forceNames=new Set(names);paths.length=0;reused.length=0;byteCache.clear();for(const r of oldRoots){fs.rmSync(r,{recursive:true});copyPackage(tree,r)}for(const r of oldRoots)assert(equivalent(tree,r));}
// Search target-local physical layouts only; never modify the original raw graph gate.
const closureNames=new Set();
function collect(t,chain=[]){for(const c of t.children){const p=[...chain,c.name];closureNames.add(JSON.stringify(p));collect(c,p)}}
collect(tree);
const names=[...closureNames].sort((a,b)=>{const score=x=>JSON.parse(x).some(n=>n==='qs'||n.startsWith('side-channel'))?0:1;return score(a)-score(b)||JSON.parse(b).length-JSON.parse(a).length||a.localeCompare(b)});
const cap=16, trials=[], seen=new Set();let best=null;
function trial(selected){
  const keys=[...new Set(selected)].sort(),key=JSON.stringify(keys);
  if(seen.has(key)||trials.length>=cap||(best&&best.exact_raw_gate_passed))return;
  seen.add(key);place(keys);
  const raw=cp.execFileSync('npm',['ls','--all','--omit=dev','--json'],{cwd:root,encoding:'utf8',maxBuffer:32*1024*1024});
  const g=graph(raw);const next=new Map([...g].filter(([k])=>!inLogicalTarget(k)));
  const changes=[...new Set([...oldOut.keys(),...next.keys()])].filter(k=>oldOut.get(k)!==next.get(k));
  const row={forced_target_local_copy_paths:keys,actual_paths:g.size,outside_target_changed_paths:changes.length,exact_raw_gate_passed:changes.length===0,copied_roots:paths.length,reused_roots:reused.length,raw_differences:changes.map(k=>({path:JSON.parse(k),before:oldOut.get(k)||null,after:next.get(k)||null}))};
  trials.push(row);console.log(JSON.stringify({...row,raw_differences:undefined}));
  if(!best||row.outside_target_changed_paths<best.outside_target_changed_paths)best=row;
}
trial([]);
for(const n of names)trial([n]);
// Expand the best measured single layouts with other publisher closure dependencies.
const seeds=trials.slice().sort((a,b)=>a.outside_target_changed_paths-b.outside_target_changed_paths||a.copied_roots-b.copied_roots).slice(0,5);
for(const n of names)for(const seed of seeds)trial([...seed.forced_target_local_copy_paths,n]);
const nextSeeds=trials.slice().sort((a,b)=>a.outside_target_changed_paths-b.outside_target_changed_paths||a.copied_roots-b.copied_roots).slice(0,5);
for(const seed of nextSeeds)for(const n of names)trial([...seed.forced_target_local_copy_paths,n]);
assert(best);place(best.forced_target_local_copy_paths);
fs.writeFileSync('evidence/latest-publisher-placement-trials.json',JSON.stringify({trials,selected:best,search_cap:cap,closure_names:names,bounded_not_exhaustive:true,original_strict_gate_still_required:true,candidate_promotion:false},null,2));
console.log(JSON.stringify({selected:best.forced_target_local_copy_paths,actual_trials:trials.length,outside_target_changed_paths:best.outside_target_changed_paths,raw_gate_passed:best.exact_raw_gate_passed,raw_differences:best.raw_differences}));
const edgesAfter=edgeSnapshot();
const edgeKey=r=>JSON.stringify([r.parent,r.field,r.name,r.range]);
const oldEdges=new Map(edgesBefore.map(r=>[edgeKey(r),r])),newEdges=new Map(edgesAfter.map(r=>[edgeKey(r),r]));
assert(oldEdges.size===edgesBefore.length&&newEdges.size===edgesAfter.length);
const differences=[];
for(const k of [...new Set([...oldEdges.keys(),...newEdges.keys()])].sort()){
  const a=oldEdges.get(k),b=newEdges.get(k);if(JSON.stringify(a)===JSON.stringify(b))continue;
  const targetOnly=!!(a&&b&&a.targetReference&&b.targetReference&&a.resolved===b.resolved&&a.version===proof.before&&b.version===proof.after);
  differences.push({before:a||null,after:b||null,expectedTargetOnly:targetOnly});
}
const unexpected=differences.filter(r=>!r.expectedTargetOnly);
fs.writeFileSync('evidence/latest-publisher-physical-resolution-before.json',JSON.stringify(edgesBefore,null,2));
fs.writeFileSync('evidence/latest-publisher-physical-resolution-after.json',JSON.stringify(edgesAfter,null,2));
fs.writeFileSync('evidence/latest-publisher-physical-resolution-delta.json',JSON.stringify(differences,null,2));
const edgeSummary={non_target_edges_before:edgesBefore.length,non_target_edges_after:edgesAfter.length,expected_target_edge_changes:differences.length-unexpected.length,unexpected_non_target_resolution_changes:unexpected.length,original_strict_npm_graph_gate_still_required:true,candidate_promotion:false};
fs.writeFileSync('evidence/latest-publisher-physical-resolution-summary.json',JSON.stringify(edgeSummary,null,2));console.log(JSON.stringify(edgeSummary));

for(const r of oldRoots)assert(equivalent(tree,r),'actual dependency closure differs');
const after=snapshot();assert.deepEqual(before,after);
fs.writeFileSync('evidence/latest-publisher-isolated-topology-proof.json',JSON.stringify({target_roots:oldRoots.map(x=>path.relative(base,x)),copied_package_roots:paths,reused_exact_closure_roots:reused,non_target_file_tree_before:before,non_target_file_tree_after:after,standard_yarn_reinstall_equivalence_proven:false,explicit_native_topology_patch:true},null,2));
console.log(JSON.stringify({physical_target_roots:oldRoots.length,copied_package_roots:paths.length,reused_exact_closure_roots:reused.length,non_target_bytes_equal:true}));
assert(unexpected.length===0,'unexpected non-target physical dependency resolution changes');
