#!/usr/bin/env python3
"""Full native repair46 candidate graft on exact accepted intelligence source.
Local parent archives are explicit nonpublisher adaptations. No formal promotion.
"""
import base64,gzip,hashlib,importlib.util,io,json,os,pathlib,re,shutil,stat,sys,tarfile
def mod(name):
    sp=importlib.util.spec_from_file_location(name,pathlib.Path(__file__).with_name(name+".py"))
    m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
rev=mod("r98-repair46-residual-review");pub=rev.pub;prior=rev.prior;R=prior.require
P={"css-select":"5.1.0","cheerio-select":"2.1.0"}
OLD=("npm","css-what","6.1.0");NEW=("npm","css-what","8.1.0")
def sha(b):return hashlib.sha256(b).hexdigest()
def fs(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def read(p):return json.loads(p.read_bytes())
def write(p,x):rev.write(p,x)
def members(raw):
    a={}
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for x in t:
            p=pathlib.PurePosixPath(x.name);R(p.parts[0]=="package" and not p.is_absolute() and ".." not in p.parts,"publisher path")
            if x.isdir():continue
            R(x.isfile() and len(p.parts)>1 and p.parts[1]!="node_modules","publisher regular file")
            k=pathlib.PurePosixPath(*p.parts[1:]).as_posix();R(k not in a,"duplicate member")
            a[k]=(t.extractfile(x).read(),x.mode&0o777)
    return a
def tar(a):
    data=io.BytesIO()
    with gzip.GzipFile(fileobj=data,filename="",mode="wb",mtime=0) as g:
        with tarfile.open(fileobj=g,mode="w",format=tarfile.PAX_FORMAT) as t:
            for k,(raw,mode) in sorted(a.items()):
                x=tarfile.TarInfo("package/"+k);x.size=len(raw);x.mode=mode;x.uid=x.gid=x.mtime=0;t.addfile(x,io.BytesIO(raw))
    return data.getvalue()
def integrity(raw):return "sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()
def graph(raw):
    out={}
    def walk(v,k=()):
        R(not v.get("invalid") and not v.get("problems"),"actual graph problems")
        for a,b in (v.get("dependencies") or {}).items():
            key=k+(a,);R(key not in out,"duplicate graph")
            R("version" in b or b=={},"only exact empty optional record allowed")
            out[key]=b.get("version");walk(b,key)
    walk(json.loads(raw));return out
def inventory(root):
    rows=[];gaps=[]
    def visit(d):
        f=d/"package.json"
        if not f.is_file() or f.is_symlink():gaps.append(d.relative_to(root).as_posix());return
        m=read(f);R(m["name"] and m["version"],"package identity")
        rows.append({"path":d.relative_to(root).as_posix(),"name":m["name"],"version":m["version"],"license":m.get("license"),"manifest_sha256":fs(f)})
        modules(d/"node_modules")
    def modules(d):
        if not d.exists():return
        for p in sorted(d.iterdir()):
            if p.name.startswith("."):continue
            if p.is_symlink():gaps.append(p.relative_to(root).as_posix());continue
            if not p.is_dir():continue
            if p.name.startswith("@"):
                for q in sorted(p.iterdir()):
                    if q.is_symlink():gaps.append(q.relative_to(root).as_posix())
                    elif q.is_dir():visit(q)
            else:visit(p)
    visit(root);R(not gaps,"physical inventory gaps");return {"rows":rows,"gaps":gaps}
def rows(x):return {r["path"]:r for r in x["rows"]}
def ids(r):return {("npm",v["name"],v["version"]) for v in r.values()}
def tree(root):
    h=hashlib.sha256();count=0
    excluded={"yarn.lock","r98-local","node_modules/css-what",*(f"node_modules/{n}/package.json" for n in P)}
    for d,dirs,files in os.walk(root,followlinks=False):
        for name in sorted(dirs+files):
            p=pathlib.Path(d)/name;k=p.relative_to(root).as_posix()
            if any(k==x or k.startswith(x+"/") for x in excluded):continue
            st=p.lstat()
            if stat.S_ISLNK(st.st_mode):v=os.readlink(p)
            elif stat.S_ISREG(st.st_mode):v=fs(p)
            elif stat.S_ISDIR(st.st_mode):v=None
            else:raise RuntimeError("unexpected file type")
            h.update((json.dumps([k,st.st_mode,st.st_uid,st.st_gid,v])+"\n").encode());count+=1
        dirs.sort();files.sort()
    return {"sha256":h.hexdigest(),"entries":count}
def prep(orig,work):
    work.mkdir(mode=0o700,parents=True,exist_ok=False)
    z={k:prior.verify_archive(orig/rev.ARCHIVES[k][0],*rev.ARCHIVES[k][1:]) for k in ("native44","native45","independent")}
    fixture=prior.verify_archive(orig/"16929644274.zip",54531,"2bf79cd88ce3a40ae81285d822120c20f60b559dcc2521ee69b5d95bb652cb52",16,15)
    f=prior.load(fixture,"fixture-verdict.json")
    R(f["actual_fixture_logical_paths"]==49 and f["actual_fixture_physical_packages"]==23 and f["original_consumer_assertions"]==f["candidate_consumer_assertions"]==145 and f["non_target_graph_differences"]==0 and f["actual_consumer_results_equal"],"exact fixture gate")
    p=prior.load(fixture,"fixture-provenance.json");records=prior.load(fixture,"publisher-records.json")
    cache=work/"publisher";cache.mkdir()
    for name,v in (("css-what","6.1.0"),("css-what","8.1.0"),*P.items()):
        r=pub.fetch(name,v,cache);old=records[name+"@"+v];R(r==old,"exact previous authenticated publisher "+name+v)
    a=z["native44"];n=z["native45"];i=z["independent"]
    for k in ("diff-candidate-package.json","diff-candidate.lock","diff-candidate-inventory.json","diff-candidate-npm.json"):
        (work/k).write_bytes(a.read(k))
    scope=prior.load(n,"scope.json");actual={tuple(k) for v in scope.values() for k in v};old={tuple(x) for x in prior.load(i,"expected-findings.json")}
    R(actual=={tuple(x) for x in prior.load(i,"expected.json")} and len(old)==159 and len(actual)==2283,"accepted45 scope")
    R(OLD in actual and NEW not in actual and [k for k,v in scope.items() if list(OLD) in v]==["merged-intelligence"],"exact target scope")
    write(work/"scope.json",scope);write(work/"findings.json",sorted(old));write(work/"fixture-provenance.json",p)
    write(work/"publisher-records.json",{k:records[k] for k in ("css-what@6.1.0","css-what@8.1.0",*(n+"@"+v for n,v in P.items()))})
    for k in ("original-probe.json","candidate-probe.json","fixture-verdict.json"):
        (work/k).write_bytes(fixture.read(k))
def original_package(root,expected):
    a={n for n in expected};actual=set()
    for d,dirs,files in os.walk(root,followlinks=False):
        if pathlib.Path(d)==root and "node_modules" in dirs:dirs.remove("node_modules")
        for k in files:
            p=pathlib.Path(d)/k;R(p.is_file() and not p.is_symlink(),"publisher file type")
            actual.add(p.relative_to(root).as_posix())
    R(actual==a,"actual publisher file set "+str(root))
    for k,(raw,mode) in expected.items():R((root/k).read_bytes()==raw,"actual publisher file bytes "+k)
def apply(root,work,out):
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    R((root/"package.json").read_bytes()==(work/"diff-candidate-package.json").read_bytes(),"accepted repair44 application root")
    R((root/"yarn.lock").read_bytes()==(work/"diff-candidate.lock").read_bytes(),"accepted repair44 application lock")
    oldrows=rows(read(work/"diff-candidate-inventory.json"));R(rows(inventory(root))==oldrows and len(oldrows)==1042,"actual original native physical inventory")
    records=read(work/"publisher-records.json");fixture=read(work/"fixture-provenance.json")
    def get(n,v):
        b=(work/"publisher"/(n+"-"+v+".tgz")).read_bytes();r=records[n+"@"+v]
        R(sha(b)==r["sha256"] and integrity(b)==r["integrity"],"exact publisher digest");return members(b)
    a,b=(get("css-what",v) for v in ("6.1.0","8.1.0"))
    target=root/"node_modules/css-what";R(target.is_dir() and not target.is_symlink(),"actual target directory");original_package(target,a)
    oldtree=tree(root);local=root/"r98-local";local.mkdir(mode=0o700)
    edits=[];lock=(root/"yarn.lock").read_text();original_lock=lock;idx=pub.lock(lock)
    for name,v in P.items():
        key=name+"@^"+v.rsplit(".",1)[0]+".0"
        R(key in idx,"exact parent lock key "+key)
        rec=records[name+"@"+v];R(("integrity",rec["integrity"]) in idx[key] and ("version",v) in idx[key],"exact parent lock integrity")
        files=get(name,v);p=root/"node_modules"/name;original_package(p,files)
        raw,mode=files["package.json"];m=json.loads(raw)
        R(m["dependencies"]["css-what"]=="^6.1.0","original parent selector")
        new,count=re.subn(rb'("css-what"\s*:\s*)"\^6\.1\.0"',lambda x:x[1]+b'"8.1.0"',raw);m["dependencies"]["css-what"]="8.1.0"
        R(count==1 and json.loads(new)==m,"exact one local parent manifest edit")
        prior_edit=next(x for x in fixture["parent_edits"] if x["parent"]==name)
        R(sha(raw)==prior_edit["before_sha256"] and sha(new)==prior_edit["after_sha256"],"exact successful fixture adaptation")
        files["package.json"]=(new,mode);archive=tar(files);R(members(archive)==files,"deterministic local parent package")
        rel="r98-local/"+name+"-"+v+"-local.tgz";(root/rel).write_bytes(archive);(p/"package.json").write_bytes(new)
        # Exact byte-local rewrite of only the named lock block, retaining all other selector records.
        blocks=[x for x in re.split(r"\n(?=[^\s#])",lock) if x.startswith(key+":\n")]
        R(len(blocks)==1,"one parent block");block=blocks[0]
        rep=block.replace('resolved "'+rec["url"]+'"','resolved "file:./'+rel+'#'+hashlib.sha1(archive).hexdigest()+'"').replace("integrity "+rec["integrity"],"integrity "+integrity(archive)).replace('css-what "^6.1.0"','css-what "8.1.0"')
        R(rep!=block and rep.count('css-what "8.1.0"')==1 and "integrity "+integrity(archive) in rep,"exact local lock binding")
        lock=lock.replace(block,rep,1)
        edits.append({"name":name,"version":v,"source_publisher_sha256":rec["sha256"],"local_archive":rel,"local_sha256":sha(archive),"local_integrity":integrity(archive),"original_manifest_sha256":sha(raw),"candidate_manifest_sha256":sha(new),"local_adaptation_not_upstream":True,"non_target_publisher_files_equal":len(files)-1})
    key="css-what@^6.1.0";newkey="css-what@8.1.0"
    rec=records["css-what@8.1.0"];oldrec=records["css-what@6.1.0"]
    R(key in idx and newkey not in idx and ("integrity",oldrec["integrity"]) in idx[key],"exact target old lock")
    block=next(x for x in re.split(r"\n(?=[^\s#])",lock) if x.startswith(key+":\n"))
    rep=newkey+':\n  version "8.1.0"\n  resolved "'+rec["url"]+'"\n  integrity '+rec["integrity"]+'\n'
    lock=lock.replace(block,rep,1);post=pub.lock(lock)
    parentkeys={n+"@^"+v.rsplit(".",1)[0]+".0" for n,v in P.items()}
    R(post.keys()==(idx.keys()-{key})|{newkey} and all(post[k]==idx[k] for k in idx if k not in parentkeys|{key}),"all other exact lock records")
    for n,v in P.items():
        k=n+"@^"+v.rsplit(".",1)[0]+".0";diff=set(idx[k])-set(post[k])
        R({x[0] for x in diff}=={"resolved","integrity","css-what"},"only intended parent lock fields")
    # Require the raw non-target lock bytes to remain exact, not only parsed values.
    def unchanged(s,skip):return [x for x in re.split(r"\n(?=[^\s#])",s) if not any(x.startswith(k+":\n") for k in skip)]
    R(unchanged(original_lock,parentkeys|{key})==unchanged(lock,parentkeys|{newkey}),"non-target lock bytes")
    shutil.rmtree(target);target.mkdir()
    for k,(raw,mode) in b.items():
        q=target/k;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(raw);q.chmod(mode)
    original_package(target,b);(root/"yarn.lock").write_text(lock)
    R(tree(root)==oldtree and len(list(local.iterdir()))==2,"all non-target tree bytes, modes, ownership and links unchanged")
    report={"original_lock_sha256":sha(original_lock.encode()),"candidate_lock_sha256":sha(lock.encode()),"local_parents":edits,"old_target_files":len(a),"new_target_files":len(b),"target_publisher_sha256":rec["sha256"],"non_target_tree":oldtree,"non_target_tree_equal":True,"non_target_lock_bytes_equal":True,"original_root_unchanged":True,"frozen_candidate_reinstall_verified":False,"formal_repair":False}
    write(out/"patch-proof.json",report);(out/"candidate.lock").write_bytes((root/"yarn.lock").read_bytes())
    print(json.dumps(report),flush=True)
def verify(root,work,out):
    proof=read(out/"patch-proof.json")
    R(fs(root/"yarn.lock")==proof["candidate_lock_sha256"] and (root/"package.json").read_bytes()==(work/"diff-candidate-package.json").read_bytes(),"candidate frozen inputs")
    for x in proof["local_parents"]:R(fs(root/x["local_archive"])==x["local_sha256"],"local parent tar retained")
    a=graph((work/"diff-candidate-npm.json").read_bytes());b=graph((out/"candidate-npm.json").read_bytes())
    R({k for k,v in a.items() if v is None}=={k for k,v in b.items() if v is None} and sum(v is None for v in a.values())==159,"all 159 original empty optional paths retained")
    change={k for k in a if a[k]!=b.get(k)}
    R(len(a)==len(b)==2177 and a.keys()==b.keys() and change=={k for k in a if k[-1]=="css-what" and a[k]=="6.1.0"} and len(change)==2 and all(b[k]=="8.1.0" for k in change),"strict full actual logical graph")
    old=rows(read(work/"diff-candidate-inventory.json"));inv=inventory(root);new=rows(inv)
    R(old.keys()==new.keys() and len(new)==1042 and {k for k in old if old[k]!=new[k]}=={"node_modules/css-what",*(f"node_modules/{n}" for n in P)},"exact physical manifest delta")
    R(new["node_modules/css-what"]["version"]=="8.1.0" and all(new["node_modules/"+x["name"]]["manifest_sha256"]==x["candidate_manifest_sha256"] for x in proof["local_parents"]),"actual target and local parent manifest digest")
    R(ids(old)-ids(new)=={OLD} and ids(new)-ids(old)=={NEW} and len(ids(new))==922,"actual app identity delta")
    scope=read(work/"scope.json");R(ids(old)=={tuple(x) for x in scope["merged-intelligence"]},"accepted application scope")
    scope["merged-intelligence"]=sorted(ids(new));expected={tuple(x) for v in scope.values() for x in v};R(len(expected)==2283 and OLD not in expected and NEW in expected and ("npm","katex","0.18.2") in expected,"exact accepted45 scope retained")
    write(out/"candidate-physical.json",inv);write(out/"scope.json",scope);write(out/"expected.json",sorted(expected))
    write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(expected)]}]})
    R(read(out/"original-probe.json")==read(work/"original-probe.json") and read(out/"candidate-probe.json")==read(work/"candidate-probe.json"),"actual full installed original and candidate consumer probes")
    v={"actual_logical_paths":len(b),"actual_physical_roots":len(new),"actual_app_identities":len(ids(new)),"actual_target_logical_changes":2,"non_target_graph_differences":0,"non_target_manifest_differences":0,"local_parent_adaptations":2,"actual_consumer_assertions_per_environment":145,"combined_identities":len(expected),"formal_repair":False}
    write(out/"native-verdict.json",v);print(json.dumps(v))
def scan(work,out):
    seen,new=prior.findings(read(out/"osv-result.json"));old={tuple(x) for x in read(work/"findings.json")}
    wanted={x for x in old if x[:3]==OLD};R(len(wanted)==3 and len(old)==159,"actual prior target findings")
    R(seen=={tuple(x) for x in read(out/"expected.json")} and len(seen)==2283 and len(new)==156 and old-new==wanted and not new-old,"exact actual historical scan reduction")
    write(out/"scan-verdict.json",{"identities":len(seen),"remaining_matches":len(new),"removed":sorted(old-new),"introduced":sorted(new-old),"same_snapshot":True,"formal_repair":False})
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="apply":apply(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="verify":verify(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="scan":scan(*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
