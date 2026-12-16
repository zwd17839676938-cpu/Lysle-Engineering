#!/usr/bin/env python3
"""Recover only the public R25 AnythingLLM source input from the exact pinned
parent and two submodules. Verify every path, mode and file byte against the
canonical tree digest independently calculated from the private original.
This does not restore the outer R25 ZIP, other source archives, or formal delivery."""
import hashlib,io,json,pathlib,subprocess,tarfile,sys,gzip,os
PINS=(
 ("anythingllm","Mintplex-Labs/anything-llm","6addb45d6659a573e35d7b33794d2e9e81c7e0ba"),
 ("anythingllm/browser-extension","Mintplex-Labs/anythingllm-extension","385d36c0807221e6674d1325ef06505746c49ceb"),
 ("anythingllm/embed","Mintplex-Labs/anythingllm-embed","35769a6d055f8c4844f359b1504cf40c24cf503a"),
)
ORIGINAL_ZIP="96eb782381276cf19e49f022a3b626424ff357cdb78c32925c5b78c3e8d1a16a"
ORIGINAL_TAR="de81f03e5f3fdb03517b4c1c59f7299bb953a0d45ab344aa8b920a0348abaeec"
TREE="4641e1b945780935556178ca0235f0e47a5584eee2063ad7ff3e37f92f73e903"
MULTER="60778bacdfb86e6a95c2953f0d53e229d5539841a4d3f0980caffa3a913a153d"
def require(v,label):
    if not v:raise RuntimeError(label)
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n")
def read_tar(path):
    rows={};files={}
    with tarfile.open(path,"r:*") as t:
        for x in t:
            k=pathlib.PurePosixPath(x.name)
            require(not k.is_absolute() and ".." not in k.parts and k.parts[0]=="anythingllm","safe source path")
            require(x.name not in rows,"duplicate source path")
            if x.isdir():v=[x.name,"dir",0o755,None]
            elif x.isfile():
                b=t.extractfile(x).read();require(len(b)==x.size,"complete source file")
                v=[x.name,"file",0o755 if x.mode&0o111 else 0o644,sha(b)];files[x.name]=b
            else:raise RuntimeError("unexpected source type "+x.name)
            rows[x.name]=v
    return rows,files
def canonical(rows):
    return sha((json.dumps(sorted(rows.values()),sort_keys=True,separators=(",",":"))+"\n").encode())
def recover(work,out,proof):
    work.mkdir(mode=0o700,parents=True,exist_ok=False)
    out.mkdir(mode=0o700,parents=True,exist_ok=False);proof.mkdir(mode=0o700,parents=True,exist_ok=True)
    env={"PATH":os.environ["PATH"],"HOME":str(work.resolve()),"GIT_TERMINAL_PROMPT":"0","GIT_CONFIG_NOSYSTEM":"1"}
    rows={};files={};sources=[]
    for i,(prefix,repo,commit) in enumerate(PINS):
        clone=work/("public-"+str(i));clone.mkdir();subprocess.run(["git","init","-q",str(clone)],env=env,check=True)
        subprocess.run(["git","-C",str(clone),"-c","credential.helper=","fetch","--no-tags","--depth=1","https://github.com/"+repo+".git",commit],env=env,check=True)
        got=subprocess.check_output(["git","-C",str(clone),"rev-parse","FETCH_HEAD"],env=env,text=True).strip();require(got==commit,"exact public commit")
        raw=work/("public-"+str(i)+".tar")
        with raw.open("wb") as stream:subprocess.run(["git","-C",str(clone),"archive","--format=tar","--prefix="+prefix+"/",commit],stdout=stream,env=env,check=True)
        rr,ff=read_tar(raw)
        for k,v in rr.items():
            require(k not in rows or rows[k]==v and v[1]=="dir","conflicting source path "+k)
            rows[k]=v
        files.update(ff);sources.append({"repository":repo,"commit":got,"path":prefix,"records":len(rr)})
    actual=canonical(rows);write(proof/"tree-verdict.json",{"sources":sources,"actual_tree_sha256":actual,"expected_tree_sha256":TREE,"actual_files":len(files),"actual_directories":sum(x[1]=="dir" for x in rows.values()),"original_private_zip_sha256":ORIGINAL_ZIP,"original_private_subarchive_sha256":ORIGINAL_TAR,"canonical_tree_equal":actual==TREE,"original_outer_zip_recovered_in_ci":False,"formal_repair":False})
    require(len(rows)==2676 and len(files)==1729 and sum(x[1]=="dir" for x in rows.values())==947 and actual==TREE,"complete original canonical source tree mismatch")
    require(rows["anythingllm/server/utils/files/multer.js"][3]==MULTER,"exact original application Multer consumer bytes")
    (out/"sources").mkdir();(out/"provenance/parents").mkdir(parents=True)
    source=out/"sources/anythingllm-with-pinned-submodules.tar.gz"
    with source.open("wb") as raw,gzip.GzipFile(fileobj=raw,mode="wb",filename="",mtime=0) as gz,tarfile.open(fileobj=gz,mode="w|",format=tarfile.GNU_FORMAT) as t:
        for k,r in sorted(rows.items()):
            x=tarfile.TarInfo(k);x.mode=r[2];x.mtime=0
            if r[1]=="dir":x.type=tarfile.DIRTYPE;t.addfile(x)
            else:
                b=files[k];x.size=len(b);t.addfile(x,io.BytesIO(b))
    rr,ff=read_tar(source);require(rr==rows and ff==files and canonical(rr)==TREE,"repacked input every source record exact")
    pin=out/"provenance/parents/source-pins.tsv";pin.write_text("anythingllm Mintplex-Labs/anything-llm 6addb45d6659a573e35d7b33794d2e9e81c7e0ba\n")
    hashes=[(sha((out/n).read_bytes()),n) for n in ("provenance/parents/source-pins.tsv","sources/anythingllm-with-pinned-submodules.tar.gz")]
    (out/"SHA256SUMS").write_text("".join(h+"  "+n+"\n" for h,n in hashes))
    verdict=json.loads((proof/"tree-verdict.json").read_text());verdict.update({"repacked_tree_verified":True,"repacked_archive_sha256":sha(source.read_bytes()),"original_archive_byte_equal":sha(source.read_bytes())==ORIGINAL_TAR,"actual_multer_source_sha256":MULTER,"all_source_paths_modes_and_bytes_verified":True,"private_original_republished":False,"scope":"public AnythingLLM input only, no outer original or unrelated source archive reconstruction"})
    write(proof/"tree-verdict.json",verdict);print(json.dumps(verdict))
if __name__=="__main__":recover(*map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:]))
