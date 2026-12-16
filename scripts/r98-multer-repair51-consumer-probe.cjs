// Real Multer middleware over disconnected local HTTP; no external service.
const assert=require("node:assert/strict"), http=require("node:http"), fs=require("node:fs"), os=require("node:os"), path=require("node:path");
const multer=require(path.join(process.cwd(),"node_modules/multer"));
const version=require(path.join(process.cwd(),"node_modules/multer/package.json")).version;
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),"lysle-multer51-"));
let assertions=0; const eq=(x,y)=>{assert.deepStrictEqual(x,y);assertions++};
const boundary="lysle-r98-test-boundary-51";
const mk=(parts)=>Buffer.concat([...parts.map(p=>Buffer.concat([Buffer.from("--"+boundary+"\r\nContent-Disposition: form-data; name=\""+p.name+"\""+(p.file?"; filename=\""+p.file+"\"":"")+"\r\n"+(p.file?"Content-Type: "+(p.type||"application/octet-stream")+"\r\n":"")+"\r\n"),Buffer.from(p.data),Buffer.from("\r\n")])),Buffer.from("--"+boundary+"--\r\n")]);
const memory=multer({storage:multer.memoryStorage()});
const disk=multer({storage:multer.diskStorage({destination:(q,f,cb)=>cb(null,tmp),filename:(q,f,cb)=>cb(null,"fixture-upload.bin")})});
const routes={
 "/single":memory.single("upload"), "/array":memory.array("upload",2),
 "/fields":memory.fields([{name:"avatar",maxCount:1},{name:"document",maxCount:1}]),
 "/none":memory.none(), "/disk":disk.single("upload"),
 "/limit":multer({storage:multer.memoryStorage(),limits:{fileSize:5}}).single("upload"),
 "/filter":multer({storage:multer.memoryStorage(),fileFilter:(q,f,cb)=>cb(null,f.mimetype==="text/plain")}).single("upload")
};
const describe=f=>f?{name:f.fieldname,filename:f.originalname,type:f.mimetype,size:f.size,content:(f.buffer||fs.readFileSync(f.path)).toString("hex")}:null;
const server=http.createServer((req,res)=>{
 let fn=routes[req.url];if(!fn){res.writeHead(404);res.end();return}
 fn(req,res,err=>{
  res.setHeader("content-type","application/json");
  if(err){res.statusCode=400;res.end(JSON.stringify({error:err.code||"PARSE_ERROR",field:err.field||null}));return}
  let files=Array.isArray(req.files)?req.files.map(describe):req.files?Object.fromEntries(Object.entries(req.files).map(([k,v])=>[k,v.map(describe)])):null;
  res.end(JSON.stringify({body:req.body||{},file:describe(req.file),files}));
 });
});
async function main(){
 await new Promise((ok,bad)=>{server.once("error",bad);server.listen(0,"127.0.0.1",ok)});
 const port=server.address().port;
 const call=(route,parts,ctype="multipart/form-data; boundary="+boundary)=>new Promise((ok,bad)=>{
  const data=mk(parts);
  let req=http.request({hostname:"127.0.0.1",port,path:route,method:"POST",headers:{"content-type":ctype,"content-length":data.length}},res=>{
    let b=[];res.on("data",x=>b.push(x));res.on("end",()=>{try{ok({status:res.statusCode,data:JSON.parse(Buffer.concat(b).toString())})}catch(e){bad(e)}});
  });
  req.setTimeout(5000,()=>req.destroy(new Error("loopback timeout")));req.on("error",bad);req.end(data);
 });
 const text={name:"title",data:"Lysle R98"},file={name:"upload",file:"a.bin",data:Buffer.from([0,1,2,255])};
 let r=await call("/single",[text,file]);eq(r.status,200);eq(r.data.body.title,"Lysle R98");eq(r.data.file.name,"upload");eq(r.data.file.filename,"a.bin");eq(r.data.file.type,"application/octet-stream");eq(r.data.file.size,4);eq(r.data.file.content,"000102ff");eq(r.data.files,null);
 r=await call("/array",[file,{...file,file:"b.bin",data:"second"}]);eq(r.status,200);eq(r.data.files.length,2);eq(r.data.files[0].content,"000102ff");eq(r.data.files[1].filename,"b.bin");eq(r.data.files[1].size,6);
 r=await call("/fields",[{...file,name:"avatar"},{...file,name:"document",file:"doc.txt",data:"doc"}]);eq(r.status,200);eq(Object.keys(r.data.files).sort(),["avatar","document"]);eq(r.data.files.avatar[0].size,4);eq(r.data.files.document[0].content,"646f63");
 r=await call("/none",[text,{name:"title",data:"second"}]);eq(r.status,200);eq(r.data.body.title,["Lysle R98","second"]);eq(r.data.file,null);
 r=await call("/none",[file]);eq(r.status,400);eq(r.data.error,"LIMIT_UNEXPECTED_FILE");eq(r.data.field,"upload");
 r=await call("/disk",[text,file]);eq(r.status,200);eq(r.data.file.content,"000102ff");eq(r.data.file.size,4);eq(fs.readFileSync(path.join(tmp,"fixture-upload.bin")).toString("hex"),"000102ff");fs.unlinkSync(path.join(tmp,"fixture-upload.bin"));
 r=await call("/limit",[{...file,data:"too long"}]);eq(r.status,400);eq(r.data.error,"LIMIT_FILE_SIZE");eq(r.data.field,"upload");
 r=await call("/filter",[file]);eq(r.status,200);eq(r.data.file,null);
 r=await call("/filter",[{...file,type:"text/plain",data:"abc"}]);eq(r.status,200);eq(r.data.file.type,"text/plain");eq(r.data.file.content,"616263");
 r=await call("/single",[file],"multipart/form-data");eq(r.status,400);eq(r.data.error,"PARSE_ERROR");
 r=await call("/single",[file]);eq(r.status,200);eq(r.data.file.content,"000102ff");eq(fs.readdirSync(tmp),[]);
 console.log(JSON.stringify({version,assertions,memory_upload:true,disk_upload:true,multiple_files:true,named_fields:true,field_only:true,unexpected_file_denied:true,file_size_limit:true,filter:true,missing_boundary_rejected:true,post_error_recovery:true,disconnected_loopback:true,full_application_tested:false,formal_repair:false}));
}
main().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>{server.close();fs.rmSync(tmp,{recursive:true,force:true})});
