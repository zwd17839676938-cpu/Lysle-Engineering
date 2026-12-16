// Real benign consumer operations on original and candidate authenticated closures.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import path from 'node:path';
const req=createRequire(path.join(process.cwd(),'package.json'));
let assertions=0;function eq(a,b){assert.deepEqual(a,b);assertions++}
const names=['exceljs','@azure/msal-node','uuid-apikey'],versions=[],outputs=[];
const sample='123e4567-e89b-42d3-a456-426614174000';
for(const n of names){
  const r=createRequire(req.resolve(n+'/package.json')),u=r('uuid');
  versions.push(r('uuid/package.json').version);
  eq(typeof u.v4,'function');eq(typeof u.v1,'function');eq(typeof u.v3,'function');eq(typeof u.v5,'function');
  eq(u.validate(sample),true);eq(u.version(sample),4);
  eq(u.stringify(u.parse(sample)),sample);eq(u.validate('invalid'),false);
  eq(u.v3('hello',u.v3.DNS),'0bacede4-4014-3f9d-b720-173f68a1c933');
  eq(u.v5('hello',u.v5.DNS),'9342d47a-1bab-5709-9869-c840b2eac501');
  const buf=new Uint8Array(16);const ret=u.v4({random:new Uint8Array(16).fill(7)},buf);
  eq(ret,buf);eq(u.stringify(buf),'07070707-0707-4707-8707-070707070707');
  // Resolve the real ESM condition from a parent URL inside the UUID package,
  // without writing probe source into the installed image. Requires Node's
  // explicit parentURL support (--experimental-import-meta-resolve).
  const {pathToFileURL,fileURLToPath}=req('node:url'),fs=req('node:fs');
  const manifest=r('uuid/package.json'),dir=path.dirname(r.resolve('uuid/package.json'));
  const parent=pathToFileURL(path.join(dir,'r98-esm-probe.mjs')).href;
  const url=import.meta.resolve('uuid',parent);
  // UUID8 uses a root wrapper, whereas UUID11 uses dist/esm. Bind both
  // CJS and ESM to exact authenticated exports and the intended nested root.
  const entry={'8.3.2':'./wrapper.mjs','11.1.1':'./dist/esm/index.js'}[manifest.version];
  const cjs={'8.3.2':'./dist/index.js','11.1.1':'./dist/cjs/index.js'}[manifest.version];
  assert(entry&&cjs,'unexpected nested UUID version');
  eq([dir,manifest.exports['.'].node.import,manifest.exports['.'].node.require,fileURLToPath(url),r.resolve('uuid'),fs.realpathSync(fileURLToPath(url))],
     [path.join(process.cwd(),'node_modules',n,'node_modules/uuid'),entry,cjs,path.resolve(dir,entry),path.resolve(dir,cjs),path.resolve(dir,entry)]);
  const esm=await import(url);
  const result=[esm.validate(sample),esm.stringify(esm.parse(sample)),typeof esm.v4];
  eq(result,[true,sample,'function']);
  outputs.push({name:n,roundtrip:u.stringify(u.parse(sample)),version:u.version(sample),v3:u.v3('hello',u.v3.DNS),v5:u.v5('hello',u.v5.DNS),esm:result});
}
const excel=req('exceljs'),wb=new excel.Workbook();const ws=wb.addWorksheet('UUID evidence');ws.addRow(['identity',sample]);ws.addRow(['value',42]);
const bytes=await wb.xlsx.writeBuffer();eq(Buffer.isBuffer(bytes),true);const reread=new excel.Workbook();await reread.xlsx.load(bytes);
eq(reread.getWorksheet('UUID evidence').getCell('B1').value,sample);eq(reread.getWorksheet('UUID evidence').getCell('B2').value,42);
const api=req('uuid-apikey'),key=api.toAPIKey(sample);eq(api.toUUID(key).toLowerCase(),sample);eq(api.isAPIKey(key),true);eq(api.isUUID(sample),true);
const generated=api.create();eq(api.isUUID(generated.uuid),true);eq(api.isAPIKey(generated.apiKey),true);eq(api.toUUID(generated.apiKey).toLowerCase(),generated.uuid.toLowerCase());
const msal=req('@azure/msal-node');
const client=new msal.PublicClientApplication({auth:{clientId:'00000000-0000-4000-8000-000000000001',authority:'https://login.microsoftonline.com/common'},system:{loggerOptions:{loggerCallback:()=>{},piiLoggingEnabled:false}}});
eq(typeof client.getTokenCache,'function');eq(await client.getTokenCache().getAllAccounts(),[]);
const crypto=new msal.CryptoProvider();const correlation=crypto.createNewGuid();eq(req('node:module').createRequire(req.resolve('@azure/msal-node/package.json'))('uuid').validate(correlation),true);
console.log(JSON.stringify({versions,assertions,node:process.version,outputs,excel_roundtrip:[sample,42],api_roundtrip:api.toUUID(key).toLowerCase(),msal_empty_accounts:true,msal_guid_valid:true}));
