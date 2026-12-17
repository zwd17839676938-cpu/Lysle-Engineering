#!/usr/bin/env python3
"""Verify exact public runtime input payloads formerly carried in private R25/R30.
Private originals are never uploaded. Proof is only an input preflight, not
replacement of the whole original manifests, joint replay or acceptance."""
import gzip, hashlib, io, json, os, pathlib, shutil, subprocess, sys, tarfile, urllib.parse, urllib.request, zipfile

LLAMA_COMMIT = "0a59041a37667478c8dd35f5b37ed264455372ef"
LLAMA_ARCHIVE = (40597061, "8c644b87414597c307b2abd41e1fb4f1cc534dfd084d4a919213fe4ae817803e")
LLAMA_TAR = "d593f4446bb2e6b606c3d53503b1993f6831b87e2a625ce2c3919aa66e9dacb9"
LLAMA_TREE = "cce1335a3411a157b93c4cb8c6df3dae6f3c69cdbab47e44d75c975502f49545"
EMBED = "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/751bff37182d3f1213fa05d7196b954e230abad9/"
QWEN = "https://huggingface.co/ggml-org/Qwen3-0.6B-GGUF/resolve/a41486f827d17edd055fe6b3b0ba3f8d427c0519/"
FILES = {
 "README.md": (1767,"63ea99bf681a2e9eda4f6a537d5ed8fda95d1677111656da37e9cfd080c3af02"),
 "config.json": (650,"7135149f7cffa1a573466c6e4d8423ed73b62fd2332c575bf738a0d033f70df7"),
 "onnx/model_quantized.onnx": (22972370,"afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1"),
 "special_tokens_map.json": (125,"b6d346be366a7d1d48332dbc9fdf3bf8960b5d879522b7799ddba59e76237ee3"),
 "tokenizer.json": (711661,"da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0"),
 "tokenizer_config.json": (366,"9261e7d79b44c8195c1cada2b453e55b00aeb81e907a6664974b4d7776172ab3"),
 "vocab.txt": (231508,"07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3"),
 "Qwen3-0.6B-Q4_0.gguf": (428970080,"da2572f16c06133561ce56accaa822216f2391ef4d37fba427801cd6736417d4"),
}
def require(condition, label):
    if not condition: raise RuntimeError(label)
def filehash(f):
    return hashlib.file_digest(f,"sha256").hexdigest()
def sha(b):
    return hashlib.sha256(b).hexdigest()
def write(path, obj):
    path.write_text(json.dumps(obj,sort_keys=True,indent=2)+"\n")
def llama(path):
    with path.open("rb") as f: archive = filehash(f)
    with gzip.open(path,"rb") as f: raw = filehash(f)
    rows=[]; seen=set()
    with tarfile.open(path,"r:gz") as t:
        for x in t:
            p=pathlib.PurePosixPath(x.name)
            require(not p.is_absolute() and ".." not in p.parts and p.parts[0]=="llamacpp" and x.name not in seen,"safe unique llama source path")
            seen.add(x.name)
            if x.isdir(): row=[x.name,"dir",0o755,None]
            elif x.isfile():
                with t.extractfile(x) as f: row=[x.name,"file",0o755 if x.mode&0o111 else 0o644,filehash(f)]
            else: raise RuntimeError("unexpected source type")
            rows.append(row)
    result={"bytes":path.stat().st_size,"archive_sha256":archive,"tar_sha256":raw,
            "canonical_tree_sha256":sha((json.dumps(sorted(rows),sort_keys=True,separators=(",",":"))+"\n").encode()),
            "files":sum(r[1]=="file" for r in rows),"directories":sum(r[1]=="dir" for r in rows)}
    result["exact_archive"]=(result["bytes"],archive)==LLAMA_ARCHIVE
    result["exact_tar"]=raw==LLAMA_TAR
    result["exact_tree"]=result["canonical_tree_sha256"]==LLAMA_TREE and result["files"]==5105 and result["directories"]==538
    return result
def private_zip(path, expected, count):
    with path.open("rb") as f: require(filehash(f)==expected,"private original archive SHA256")
    z=zipfile.ZipFile(path); names=set(z.namelist())
    require(len(names)==len(z.namelist())==count and z.testzip() is None,"private original ZIP CRC")
    found=set()
    for line in z.read("SHA256SUMS").decode().splitlines():
        h,n=line.split(maxsplit=1); n=n.removeprefix("./")
        require(n not in found,"duplicate manifest entry"); found.add(n)
        with z.open(n) as f: require(filehash(f)==h,"exact private internal hash "+n)
    require(found==names-{"SHA256SUMS"},"complete private original manifest")
    return z,len(found)
def model_member(n):
    return "models/"+n if n.endswith(".gguf") else "embedding/Xenova/all-MiniLM-L6-v2/"+n
def private(a,b,work,out):
    with private_zip(a,"96eb782381276cf19e49f022a3b626424ff357cdb78c32925c5b78c3e8d1a16a",125)[0] as z:
        p=work/"llama.tar.gz"
        with z.open("sources/llamacpp.tar.gz") as f,p.open("xb") as g: shutil.copyfileobj(f,g)
    lr=llama(p)
    with private_zip(b,"d633ffe20ce0df23dbd3680bebd4a5741a9eff577ee0c466dfb95d7ae7b93f64",29)[0] as z:
        for n,(size,h) in FILES.items():
            name=model_member(n)
            with z.open(name) as f: require(z.getinfo(name).file_size==size and filehash(f)==h,"actual original model payload "+n)
    require(lr["exact_archive"] and lr["exact_tar"] and lr["exact_tree"],"exact private llama payload")
    write(out/"private-verdict.json",{"llama":lr,"model_payloads_verified":len(FILES),"private_originals_verified":2,"public_recovery_executed":False,"formal_repair":False})
class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        u=urllib.parse.urlsplit(newurl); host=u.hostname or ""
        require(u.scheme=="https" and (host=="huggingface.co" or host.endswith(".huggingface.co") or host.endswith(".hf.co")) and not u.username and not u.password,"untrusted model redirect")
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def public(work,out):
    git=work/"git"; git.mkdir()
    env={"PATH":os.environ["PATH"],"HOME":str(work),"GIT_TERMINAL_PROMPT":"0","GIT_CONFIG_NOSYSTEM":"1"}
    subprocess.run(["git","init","-q",str(git)],env=env,check=True)
    subprocess.run(["git","-C",str(git),"-c","credential.helper=","fetch","--no-tags","--depth=1","https://github.com/ggml-org/llama.cpp.git",LLAMA_COMMIT],env=env,check=True)
    require(subprocess.check_output(["git","-C",str(git),"rev-parse","FETCH_HEAD"],env=env,text=True).strip()==LLAMA_COMMIT,"pinned public commit")
    # Actual run49958165433 proved the public uncompressed tar and complete
    # tree exact, but git's gzip produced different bytes. Local private-original
    # recompression reproduced the original gzip -n -6 byte for byte.
    raw=work/"llama.tar"
    with raw.open("xb") as f: subprocess.run(["git","-C",str(git),"archive","--format=tar","--prefix=llamacpp/",LLAMA_COMMIT],env=env,stdout=f,check=True)
    with raw.open("rb") as f: actual_tar=filehash(f)
    write(out/"raw-tar-verdict.json",{"actual_tar_sha256":actual_tar,"expected_tar_sha256":LLAMA_TAR,"exact":actual_tar==LLAMA_TAR,"prior_failed_artifact":17071818040})
    require(actual_tar==LLAMA_TAR,"public uncompressed tar byte identity")
    p=work/"llama.tar.gz"
    with p.open("xb") as f: subprocess.run(["gzip","-n","-6","-c",str(raw)],env=env,stdout=f,check=True)
    lr=llama(p);write(out/"llama-verdict.json",lr)
    require(lr["exact_archive"] and lr["exact_tar"] and lr["exact_tree"],"public llama source archive not byte exact")
    opener=urllib.request.build_opener(Redirect()); models=[]
    for n,(size,h) in FILES.items():
        url=(QWEN if n.endswith(".gguf") else EMBED)+n
        dest=work/model_member(n);dest.parent.mkdir(parents=True,exist_ok=True)
        total=0; digest=hashlib.sha256()
        with opener.open(url,timeout=90) as f, dest.open("xb") as g:
            while chunk:=f.read(1024*1024):
                total+=len(chunk);require(total<=size,"public model oversize")
                digest.update(chunk);g.write(chunk)
        actual=digest.hexdigest()
        models.append({"path":model_member(n),"bytes":total,"sha256":actual,"exact":total==size and actual==h})
        write(out/"model-verdict.json",models)
        require(models[-1]["exact"],"public model payload mismatch "+n)
    write(out/"summary.json",{"public_llama_archive_byte_equal":True,"public_model_payloads_byte_equal":len(models),"private_original_republished":False,"complete_r25_r30_original_manifests_rebuilt":False,"joint_runtime_passed":False,"formal_repair":False})
if __name__=="__main__":
    mode=sys.argv[1]
    work,out=map(lambda p:pathlib.Path(p).resolve(),sys.argv[2:4])
    work.mkdir(mode=0o700,parents=True,exist_ok=False);out.mkdir(mode=0o700,parents=True,exist_ok=False)
    if mode=="verify-private": private(*map(pathlib.Path,sys.argv[4:]),work,out)
    elif mode=="recover-public": public(work,out)
    else: raise RuntimeError("unknown mode")
