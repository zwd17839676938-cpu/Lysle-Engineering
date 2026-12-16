// Real offline consumer operations on the installed root UUID closure.
// Chroma transport is an explicit in-memory sink; no claim of external database acceptance.
import assert from 'node:assert/strict';
import path from 'node:path';
import fs from 'node:fs';
import {createRequire} from 'node:module';
import {pathToFileURL,fileURLToPath} from 'node:url';
const root=process.cwd(),req=createRequire(path.join(root,'package.json'));
const names=['@langchain/community','@langchain/core','langchain','langsmith','weaviate-client'];
let count=0;function eq(a,b){assert.deepEqual(a,b);count++}
const sample='123e4567-e89b-42d3-a456-426614174000';
const ver=req('uuid/package.json').version;
assert(['9.0.1','11.1.1'].includes(ver));
const dir=path.join(root,'node_modules/uuid'),entry=ver==='9.0.1'?'./wrapper.mjs':'./dist/esm/index.js',cjs=ver==='9.0.1'?'./dist/index.js':'./dist/cjs/index.js';
const consumers=[];
for(const n of ['root',...names]){
 const p=n==='root'?path.join(root,'package.json'):path.join(root,'node_modules',n,'package.json');
 const r=createRequire(p),u=r('uuid'),manifest=r('uuid/package.json');
 const url=import.meta.resolve('uuid',pathToFileURL(p).href);
 eq([manifest.version,r.resolve('uuid/package.json'),manifest.exports['.'].node.import,manifest.exports['.'].node.require,r.resolve('uuid'),fileURLToPath(url),fs.realpathSync(fileURLToPath(url))],
 [ver,path.join(dir,'package.json'),entry,cjs,path.resolve(dir,cjs),path.resolve(dir,entry),path.resolve(dir,entry)]);
 eq(u.validate(sample),true);eq(u.version(sample),4);eq(u.stringify(u.parse(sample)),sample);eq(u.validate('invalid'),false);
 eq(u.v3('hello',u.v3.DNS),'0bacede4-4014-3f9d-b720-173f68a1c933');
 eq(u.v5('hello',u.v5.DNS),'9342d47a-1bab-5709-9869-c840b2eac501');
 const b=new Uint8Array(16);eq(u.v4({random:new Uint8Array(16).fill(7)},b),b);eq(u.stringify(b),'07070707-0707-4707-8707-070707070707');
 const esm=await import(url);eq([esm.validate(sample),esm.stringify(esm.parse(sample)),typeof esm.v4],[true,sample,'function']);
 consumers.push(n);
}
const u=req('uuid');
const load=(n,p)=>req(path.join(root,'node_modules',n,p));
const loadE=(n,p)=>import(pathToFileURL(path.join(root,'node_modules',n,p)).href);
const results={};
for(const [label,ext] of [['cjs','cjs'],['esm','js']]){
 const take=label==='cjs'?load:loadE;
 const {Graph}=await take('@langchain/core','dist/runnables/graph.'+ext);
 const g=new Graph(),a=g.addNode({name:'input',schema:req('zod').z.string()}),b=g.addNode({name:'output',schema:req('zod').z.string()},'out');
 eq(u.validate(a.id),true);eq(u.version(a.id),4);eq(b.id,'out');g.addEdge(a,b,'value');eq(g.firstNode().id,a.id);eq(g.lastNode().id,'out');
 const gj=g.toJSON();eq(gj.nodes.map(x=>x.id),[0,'out']);eq(gj.edges,[{source:0,target:'out',data:'value'}]);
 g.removeNode(a);eq(Object.keys(g.nodes),['out']);eq(g.edges,[]);
 const {RunTree}=await take('langsmith','dist/run_trees.'+ext);
 const run=new RunTree({name:'local',project_name:'fixture',client:{},start_time:1700000000000}),child=run.createChild({name:'child',start_time:1700000000001});
 eq(u.validate(run.id),true);eq(u.validate(child.id),true);eq(run.trace_id,run.id);eq(child.trace_id,run.id);eq(child.parent_run,run);eq(run.child_runs.length,1);eq(child.dotted_order.startsWith(run.dotted_order+'.'),true);
 await child.end({ok:true},undefined,1700000000002);eq(child.outputs,{ok:true});eq(child.end_time,1700000000002);
 const {_HashedDocument,_deduplicateInOrder}=await take('langchain','dist/indexes/indexing.'+ext);
 const d={pageContent:'Lysle R98 UUID evidence',metadata:{source:'fixture',n:42}};
 const h=_HashedDocument.fromDocument(d),h2=_HashedDocument.fromDocument(d),h3=_HashedDocument.fromDocument({...d,pageContent:'other'});
 for(const k of ['contentHash','metadataHash','hash_','uid']){eq(u.validate(h[k]),true);eq(u.version(h[k]),5);eq(h[k],h2[k])}
 eq(h.hash_!==h3.hash_,true);eq(_deduplicateInOrder([h,h2,h3]).map(x=>x.hash_),[h.hash_,h3.hash_]);
 const {Chroma}=await take('@langchain/community','dist/vectorstores/chroma.'+ext);
 const calls=[],index={getOrCreateCollection:async q=>{calls.push(q);return {upsert:async p=>calls.push(p)}}};
 const chroma=new Chroma({}, {index,numDimensions:2});
 eq(chroma.collectionName.startsWith('langchain-'),true);eq(u.validate(chroma.collectionName.slice(10)),true);
 const ids=await chroma.addVectors([[1,2],[3,4]],[{pageContent:'a',metadata:{source:'x'}},{pageContent:'b',metadata:{source:'y'}}]);
 eq(ids.length,2);eq(ids.every(x=>u.validate(x)&&u.version(x)===1),true);eq(ids[0]!==ids[1],true);eq(calls[0].name,chroma.collectionName);eq(calls[1].ids,ids);eq(calls[1].embeddings,[[1,2],[3,4]]);eq(calls[1].documents,['a','b']);
 const w=await take('weaviate-client','dist/node/'+label+'/utils/uuid.js');
 const wv=w.generateUuid5('hello');eq(wv,'9342d47a-1bab-5709-9869-c840b2eac501');eq(w.generateUuid5('hello','other'),u.v5('helloother',u.v5.DNS));eq(w.generateUuid5('hello','other')!==wv,true);
 results[label]={graph:gj,hashes:[h.contentHash,h.metadataHash,h.hash_,h.uid,h3.hash_],weaviate:wv,langsmith:true,chroma_transport_fixture:true};
}
eq(results.cjs,results.esm);
console.log(JSON.stringify({version:ver,node:process.version,assertions:count,consumers,results,actual_five_parent_modules_executed:true,external_chroma_service_tested:false,formal_repair:false}));
