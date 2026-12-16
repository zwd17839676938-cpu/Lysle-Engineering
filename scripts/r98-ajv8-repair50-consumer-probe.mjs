// Genuine installed Pinecone validator and command execution, with explicit
// in-memory transport boundaries. No external Pinecone service is claimed.
import assert from 'node:assert/strict';
import path from 'node:path';
import {createRequire} from 'node:module';
const root=process.cwd(),parent=path.join(root,'node_modules/@pinecone-database/pinecone'),r=createRequire(path.join(parent,'package.json'));
assert(!process.env.PINECONE_DISABLE_RUNTIME_VALIDATIONS && typeof globalThis.EdgeRuntime==='undefined');
let count=0;const eq=(a,b)=>{assert.deepEqual(a,b);count++};
const version=r('ajv/package.json').version;
assert(['8.13.0','8.18.0'].includes(version));
const target=path.join(parent,'node_modules/ajv');
eq(r.resolve('ajv/package.json'),path.join(target,'package.json'));
eq(createRequire(path.join(root,'package.json'))('ajv/package.json').version,'8.18.0');
const ar=createRequire(path.join(target,'package.json')),dep=version==='8.13.0'?'uri-js':'fast-uri';
eq(ar(dep+'/package.json').version,version==='8.13.0'?'4.4.1':'3.1.9');
eq(ar.resolve(dep+'/package.json'),path.join(root,'node_modules',dep,'package.json'));
const Ajv=r('ajv'),ajv=new Ajv({allErrors:true});
const schema={$id:'https://fixture.invalid/schemas/root.json',type:'object',properties:{name:{type:'string',minLength:1},count:{$ref:'#/$defs/count'}},required:['name','count'],additionalProperties:false,$defs:{count:{type:'integer',minimum:1,maximum:5}}};
const check=ajv.compile(schema);const data=[{name:'ok',count:3},{name:'',count:2},{name:'ok',count:0},{name:'ok',count:6},{name:'ok',count:1.5},{name:'ok'},{name:'ok',count:1,extra:true},null,[]];
const expected=[true,false,false,false,false,false,false,false,false],codes=[];
for(let i=0;i<data.length;i++){eq(check(data[i]),expected[i]);codes.push((check.errors||[]).map(x=>[x.keyword,x.instancePath]));}
eq(codes[1],[['minLength','/name']]);eq(codes[2],[['minimum','/count']]);eq(codes[3],[['maximum','/count']]);eq(codes[4],[['type','/count']]);eq(codes[5],[['required','']]);eq(codes[6],[['additionalProperties','']]);
ajv.addSchema({$id:'https://fixture.invalid/schemas/number.json',type:'integer',minimum:2});const ref=ajv.compile({$id:'https://fixture.invalid/schemas/use.json',$ref:'number.json'});eq(ref(2),true);eq(ref(1),false);eq(ref('2'),false);
const {buildValidator,buildConfigValidator}=r('./dist/validator.js');const validate=buildValidator('Fixture',schema);eq(validate(data[0]),data[0]);
const rejected=[];function rejectedSync(fn,input,knownEmpty=false){try{fn(input);assert.fail('accepted invalid input')}catch(e){eq(e.name,'PineconeArgumentError');eq(e.message.length===0,knownEmpty);rejected.push(e.message);}}
// The original Pinecone 2.2.0 error formatter returns an empty message for
// precisely three nested $ref validation cases. Both versions must reject
// these requests and the prior presentation defect must remain visible.
for(let i=1;i<data.length;i++)rejectedSync(validate,data[i],[2,3,4].includes(i));
const cfg=buildConfigValidator({type:'object',properties:{apiKey:{type:'string',minLength:1}},required:['apiKey'],additionalProperties:false},'fixture');eq(cfg({apiKey:'fixture-only'}),{apiKey:'fixture-only'});rejectedSync(cfg,{});rejectedSync(cfg,{apiKey:''});
const calls=[];const {createIndex}=r('./dist/control/createIndex.js');const create=createIndex({createIndex:async x=>{calls.push(x);return {name:x.createIndexRequest.name,status:{ready:true}}}});
const spec={name:'fixture-index',dimension:3,spec:{serverless:{cloud:'aws',region:'us-east-1'}}};const result=await create(structuredClone(spec));eq(result,{name:'fixture-index',status:{ready:true}});eq(calls,[{createIndexRequest:{...spec,metric:'cosine'}}]);
const asyncErrors=[];async function rejectAsync(fn,input){try{await fn(input);assert.fail('accepted invalid request')}catch(e){eq(e.name,'PineconeArgumentError');assert(e.message.length>0);count++;asyncErrors.push(e.message);}}
for(const x of [{...spec,dimension:0},{...spec,dimension:'3'},{...spec,name:''},{...spec,unexpected:true},{...spec,spec:{serverless:{cloud:'invalid',region:'us-east-1'}}}])await rejectAsync(create,x);eq(calls.length,1);
const {UpsertCommand}=r('./dist/data/upsert.js');const writes=[];let provides=0;const up=new UpsertCommand({provide:async()=>{provides++;return {upsert:async x=>writes.push(x)}}},'fixture');
const vectors=[{id:'one',values:[1,2,3],metadata:{tag:'fixture'}}];await up.run(vectors);eq(writes,[{upsertRequest:{vectors,namespace:'fixture'}}]);eq(provides,1);
for(const x of [[{id:'',values:[1]}],[{id:'one',values:['bad']}],[{values:[1,2]}]])await rejectAsync(x=>up.run(x),x);eq(writes.length,1);eq(provides,1);
console.log(JSON.stringify({version,node:process.version,assertions:count,actual_pinecone_validator:true,actual_create_index:true,actual_upsert:true,external_pinecone_service_tested:false,codes,rejected,asyncErrors,calls,writes,provides,formal_repair:false}));
