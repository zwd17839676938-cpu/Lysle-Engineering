#!/usr/bin/env python3
"""Bind a joint image candidate to the previously verified YAML publisher evidence."""
import base64,csv,hashlib,json,pathlib,re,shlex,stat,sys,tarfile,zipfile,shutil

def load(p):return json.loads(pathlib.Path(p).read_text())
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def graph(p):
    rows={}
    def walk(x,chain=()):
        require(not x.get("invalid") and not x.get("problems"),"native graph problems")
        for n,c in (x.get("dependencies") or {}).items():
            k=chain+(n,);rows[k]=c.get("version");walk(c,k)
    walk(load(p));return rows
def lock(s):
    out={}
    for b in re.split(r"\n(?=[^\s#])",s):
        ls=b.splitlines()
        if not ls or not ls[0].endswith(":"):continue
        keys=next(csv.reader([ls[0][:-1]],skipinitialspace=True))
        body=tuple(tuple(shlex.split(x.strip())) for x in ls[1:] if x.strip())
        for k in keys:
            require(k not in out,"duplicate lock selector");out[k]=body
    return out
def inventory(p,count=1042):
    a=load(p);require(not a["gaps"],"physical gaps")
    # Node path.relative(root,root) is empty; pathlib emits "." for the same root.
    rows={(r["path"] or "."):(r["name"],r["version"],r["manifest_sha256"]) for r in a["rows"]}
    require(len(rows)==len(a["rows"])==count,"physical roots")
    return rows
def ids(rows):return {("npm",v[0],v[1]) for v in rows.values()}
mode=sys.argv[1]
if mode=="prepare":
    archive,baseline,original_joint,inp,ctx,expected=map(pathlib.Path,sys.argv[2:])
    require(archive.stat().st_size==1658818 and sha(archive)=="6f88bb1742f2636aa4057002735e06858c6579540bc83f4b11f5b9b2bbbe7f53","original artifact digest")
    for p in (inp,ctx,expected):p.mkdir(mode=0o700)
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();require(len(names)==len(set(names))==54,"archive members")
        require(z.testzip() is None,"archive CRC")
        for x in z.infolist():
            q=pathlib.PurePosixPath(x.filename);require(len(q.parts)==1 and not q.is_absolute() and ".." not in q.parts and not x.is_dir() and not stat.S_ISLNK(x.external_attr>>16),"unsafe member")
            (inp/q.name).write_bytes(z.read(x))
    checked={}
    for line in (inp/"SHA256SUMS").read_text().splitlines():
        m=re.fullmatch(r"([a-f0-9]{64}) [ *](.+)",line);require(m is not None,"manifest syntax")
        h,n=m.groups();q=pathlib.PurePosixPath(n);require(not q.is_absolute() and ".." not in q.parts and q.as_posix() not in checked,"manifest path")
        require(sha(inp/q)==h,"manifest digest");checked[q.as_posix()]=h
    require(len(checked)==53 and set(checked)|{"SHA256SUMS"}==set(names),"manifest coverage")
    for n in ("package.json","yarn.lock","findings.json","combined-identity-input.json","physical-inventory.json","actual-npm.json"):
        require((baseline/n).read_bytes()==(inp/n).read_bytes(),"baseline artifact mismatch "+n)
    old,new=lock((inp/"yarn.lock").read_text()),lock((inp/"yaml-candidate.lock").read_text())
    require(old.keys()==new.keys() and {k for k in old if old[k]!=new[k]}=={"yaml@^2.2.1"},"non-target lock change")
    a,b=graph(inp/"actual-npm.json"),graph(inp/"yaml-candidate-npm.json")
    require(len(a)==len(b)==2177 and a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={("langchain","yaml")} and a[("langchain","yaml")]=="2.4.2" and b[("langchain","yaml")]=="2.8.3","strict graph delta")
    ar,br=inventory(inp/"physical-inventory.json"),inventory(inp/"yaml-candidate-inventory.json")
    require(ar.keys()==br.keys() and {k for k in ar if ar[k]!=br[k]}=={"node_modules/yaml"},"physical delta")
    require(len(ids(ar))==len(ids(br))==922,"identity counts")
    scope=load(inp/"combined-identity-input.json");require(ids(ar)=={tuple(k) for k in scope["merged-intelligence"]},"baseline scope")
    scope["merged-intelligence"]=[list(k) for k in sorted(ids(br))]
    allids={tuple(k) for v in scope.values() for k in v}
    require(allids=={tuple(k) for k in load(inp/"yaml-candidate-expected.json")} and len(allids)==2285,"candidate scan identities")
    prior={tuple(k) for k in load(inp/"findings.json")};after={tuple(k) for k in load(inp/"yaml-findings.json")}
    require(len(prior)==170 and len(after)==169 and prior-after=={("npm","yaml","2.4.2","GHSA-48c2-rrv3-qjmp")} and not after-prior,"same-snapshot delta")
    proof=load(inp/"yaml-publisher-proof.json")
    for v,digest,count in (("2.4.2","4318602e47a657f8877ea744a422435c7a475c01b41a108345efaeee714fee51",231),("2.8.3","9539805d7447def2bed5c5b4acacc283362c5e80abc5d93472b2f35f0cbf85ad",233)):
        f=inp/("yaml-"+v+".tgz");require(sha(f)==digest==proof[v]["sha256"],"publisher digest")
        raw=f.read_bytes();require("sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()==proof[v]["integrity"],"publisher integrity")
        d=ctx/("old" if v=="2.4.2" else "new");d.mkdir()
        seen=set()
        with tarfile.open(f) as t:
            for x in t:
                q=pathlib.PurePosixPath(x.name);require(not q.is_absolute() and q.parts[0]=="package" and ".." not in q.parts,"tar path")
                if x.isdir():continue
                require(x.isfile() and len(q.parts)>1 and q.parts[1]!="node_modules" and q not in seen,"tar member")
                seen.add(q);p=d.joinpath(*q.parts[1:]);p.parent.mkdir(parents=True,exist_ok=True)
                p.write_bytes(t.extractfile(x).read());p.chmod(x.mode&0o777)
        require(len(seen)==count,"publisher member count")
        m=load(d/"package.json");require(m["name"]=="yaml" and m["version"]==v and m["license"]=="ISC" and m["bin"]=="./bin.mjs","publisher identity")
        require(not any(m.get(k) for k in ("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies")) and not set(m.get("scripts",{}))&{"preinstall","install","postinstall"},"unexpected dependency or lifecycle")
        row=(old if v=="2.4.2" else new)["yaml@^2.2.1"]
        require(("integrity",proof[v]["integrity"]) in row and ("resolved",proof[v]["url"]) in row,"lock publisher binding")
    shutil.copyfile(inp/"yarn.lock",ctx/"original.lock");shutil.copyfile(inp/"yaml-candidate.lock",ctx/"candidate.lock")
    shutil.copyfile(inp/"yaml-candidate-npm.json",expected/"actual-npm.json");shutil.copyfile(inp/"yaml-candidate-inventory.json",expected/"physical-inventory.json")
    (expected/"combined-identity-input.json").write_text(json.dumps(scope,indent=2))
    # Exact original accepted runtime evidence, not the standalone host inventory.
    require(original_joint.stat().st_size==1885499 and sha(original_joint)=="1e784afdfebc143f8a3d870d64dca14b92cf22edb6f9c8111e5bf1f957ba0e89","original joint archive digest")
    with zipfile.ZipFile(original_joint) as z:
        names=z.namelist();require(len(names)==len(set(names))==217 and z.testzip() is None,"original joint CRC/members")
        prefix="Lysle-Engineering/Lysle-Engineering/r26-source-evidence/"
        for n,d in (("r86-unified/relinked-physical.json","accepted-image-physical.json"),("r86-unified/relinked-npm.json","accepted-image-npm.json"),("r79-tar-fs/actual-physical-inventory.json","accepted-live-physical.json"),("r86-unified/summary.json","accepted-joint-summary.json")):
            (expected/d).write_bytes(z.read(prefix+n))
    orig=inventory(expected/"accepted-image-physical.json",1045)
    require(orig==inventory(expected/"accepted-live-physical.json",1045) and graph(expected/"accepted-image-npm.json")==a,"accepted original image/live mismatch")
    summary=load(expected/"accepted-joint-summary.json");require(summary["original_joint_gates_passed"] and summary["same_running_image_after_recovery"],"original joint gates")
    extras={"node_modules/@huggingface/transformers/node_modules/@protobufjs/utf8","node_modules/nice-grpc/node_modules/@protobufjs/utf8","node_modules/protobufjs/node_modules/@protobufjs/utf8"}
    require(orig.keys()-ar.keys()==extras and not ar.keys()-orig.keys(),"actual original physical layout")
    require(all(orig[k]==ar[k] for k in ar if k!="."),"original shared package bytes")
    require(all(orig[k]==("@protobufjs/utf8","1.1.1","0487ccf34c45f9a65ebc1cc553a9898df191e3f9cd530bf2aea7ad341c02afdc") for k in extras),"original duplicate protobuf manifests")
    require(ids(orig)==ids(ar) and orig["."][:2]==ar["."][:2],"original image scope")
    print(json.dumps({"original_artifact_verified":True,"strict_delta_verified":True,"archive_members":54,"inner_hashes":53,"publisher_files":[231,233],"expected_scan_identities":2285,"original_joint_artifact_verified":True,"standalone_physical_roots":1042,"original_image_physical_roots":1045,"retained_original_duplicate_roots":3}))
elif mode=="image":
    inp,expected,before_g,before_i,after_g,after_i,output=map(pathlib.Path,sys.argv[2:])
    a,b=graph(before_g),graph(after_g)
    require(a==graph(inp/"actual-npm.json") and b==graph(expected/"actual-npm.json"),"image native logical graph mismatch")
    ar,br=inventory(before_i,1045),inventory(after_i,1045);refa,refb=inventory(inp/"physical-inventory.json"),inventory(expected/"physical-inventory.json")
    original=inventory(expected/"accepted-image-physical.json",1045)
    require(ar==original,"image does not reproduce original accepted physical manifests")
    require(ar.keys()==br.keys() and {k for k in ar if ar[k]!=br[k]}=={"node_modules/yaml"},"image physical target delta")
    want=dict(original);want["node_modules/yaml"]=refb["node_modules/yaml"]
    require(br==want,"image candidate manifest identity")
    require(all(br[k]==refb[k] for k in refb if k!="."),"all common candidate package manifests")
    require(br["."]==original["."],"original root bytes")
    require(ids(br)=={tuple(x) for x in load(expected/"combined-identity-input.json")["merged-intelligence"]},"actual image scope")
    result={"actual_paths":len(b),"physical_roots":len(br),"physical_identities":len(ids(br)),"strict_non_target_graph_differences":0,"only_target_manifest_changed":True,"all_shared_non_root_manifests_match_independent_candidate":True,"exact_original_1045_physical_layout_retained":True,"formal_repair":False}
    output.write_text(json.dumps(result,indent=2));print(json.dumps(result))
elif mode=="live":
    expected,pre_g,pre_i,actual_g,actual_i,output=map(pathlib.Path,sys.argv[2:])
    g=graph(actual_g);r=inventory(actual_i,1045)
    require(g==graph(pre_g)==graph(expected/"actual-npm.json"),"post-recovery graph mismatch")
    require(r==inventory(pre_i,1045),"post-recovery physical manifests mismatch")
    require(ids(r)=={tuple(x) for x in load(expected/"combined-identity-input.json")["merged-intelligence"]},"post-recovery identities")
    result={"actual_paths":len(g),"physical_roots":len(r),"physical_identities":len(ids(r)),"exact_graph_after_recovery":True,"exact_physical_manifests_after_recovery":True}
    output.write_text(json.dumps(result,indent=2));print(json.dumps(result))
else:raise ValueError(mode)
