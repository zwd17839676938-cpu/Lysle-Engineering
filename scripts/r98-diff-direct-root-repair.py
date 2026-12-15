#!/usr/bin/env python3
"""Candidate direct-root source adaptation for diff, stacked on accepted repair43.
Never rewrites stable assets or overrides transitive selectors.
"""
import base64,csv,hashlib,json,os,pathlib,re,shlex,stat,sys,tarfile
mode=sys.argv[1];root,baseline,review,out=map(lambda x:pathlib.Path(x).resolve(),sys.argv[2:])
old,new="7.0.0","8.0.4";target=root/"node_modules/diff"
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def load(p):return json.loads(p.read_text())
def req(ok,msg):
    if not ok:raise RuntimeError(msg)
def graph(p):
    a={}
    def walk(v,k=()):
        req(not v.get("invalid") and not v.get("problems"),"native graph invalid")
        for n,c in (v.get("dependencies") or {}).items():
            key=k+(n,);a[key]=c.get("version");walk(c,key)
    walk(load(p));return a
def inventory():
    rows=[];gaps=[]
    def visit(d):
        f=d/"package.json"
        if not f.is_file():gaps.append(str(d.relative_to(root)));return
        m=load(f);req(m.get("name") and m.get("version"),"manifest identity")
        rows.append({"path":str(d.relative_to(root)),"name":m["name"],"version":m["version"],"license":m.get("license"),"manifest_sha256":sha(f)})
        modules(d/"node_modules")
    def modules(d):
        if not d.exists():return
        for p in sorted(d.iterdir()):
            if p.name.startswith("."):continue
            if p.is_symlink():gaps.append(str(p.relative_to(root)));continue
            if not p.is_dir():continue
            if p.name.startswith("@"):
                for q in sorted(p.iterdir()):
                    if q.is_symlink():gaps.append(str(q.relative_to(root)))
                    elif q.is_dir():visit(q)
            else:visit(p)
    visit(root);req(not gaps,"physical inventory gaps")
    return {"rows":rows,"gaps":gaps}
def lock(s):
    out={};rows=[]
    for b in re.split(r"\n(?=[^\s#])",s):
        ls=b.splitlines()
        if not ls or not ls[0].endswith(":"):continue
        keys=next(csv.reader([ls[0][:-1]],skipinitialspace=True))
        body=tuple(tuple(shlex.split(x.strip())) for x in ls[1:] if x.strip())
        for k in keys:
            req(k not in out,"duplicate lock selector");out[k]=body
        rows.append((keys,b))
    return out,rows
def tarfiles(p,digest,count,integrity):
    req(sha(p)==digest,"publisher SHA256")
    raw=p.read_bytes();req("sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()==integrity,"publisher SHA512")
    a={}
    with tarfile.open(p) as t:
        for x in t:
            q=pathlib.PurePosixPath(x.name);req(not q.is_absolute() and q.parts[0]=="package" and ".." not in q.parts,"tar path")
            if x.isdir():continue
            n=pathlib.Path(*q.parts[1:]);req(x.isfile() and len(q.parts)>1 and n.parts[0]!="node_modules" and n not in a,"tar member")
            a[n]=(t.extractfile(x).read(),x.mode&0o777)
    req(len(a)==count,"publisher member count");return a
def tree():
    h=hashlib.sha256();count=0
    for d,dirs,files in os.walk(root,followlinks=False):
        dirs.sort();files.sort()
        for n in sorted(dirs+files):
            p=pathlib.Path(d)/n
            if p==target or p.is_relative_to(target) or p in (root/"package.json",root/"yarn.lock"):continue
            st=p.lstat()
            if stat.S_ISLNK(st.st_mode):v=os.readlink(p)
            elif stat.S_ISREG(st.st_mode):v=sha(p)
            elif stat.S_ISDIR(st.st_mode):v=None
            else:raise RuntimeError("unexpected file type")
            h.update((json.dumps([str(p.relative_to(root)),st.st_mode,st.st_uid,st.st_gid,v])+"\n").encode());count+=1
    return {"sha256":h.hexdigest(),"entries":count}
def rows(x):return {r["path"]:r for r in x["rows"]}
if mode=="apply":
    req((root/"package.json").read_bytes()==(baseline/"adm-candidate-package.json").read_bytes(),"accepted root bytes")
    req((root/"yarn.lock").read_bytes()==(baseline/"adm-candidate.lock").read_bytes(),"accepted repair43 lock bytes")
    req(rows(inventory())==rows(load(baseline/"adm-candidate-inventory.json")),"accepted repair43 actual physical manifest scope")
    req(graph(out/"repair43-native-npm.json")==graph(baseline/"adm-candidate-npm.json"),"accepted repair43 actual raw graph")
    r=load(review/"publisher-records.json");a,b=(r["diff@"+v] for v in (old,new))
    a1=tarfiles(review/"diff-7.0.0.tgz",a["sha256"],a["files"],a["integrity"])
    b1=tarfiles(review/"diff-8.0.4.tgz",b["sha256"],b["files"],b["integrity"])
    for v,f in ((old,a1),(new,b1)):
        m=json.loads(f[pathlib.Path("package.json")][0]);req(m["name"]=="diff" and m["version"]==v and m["license"]=="BSD-3-Clause","publisher manifest identity")
        req(not any(m.get(k) for k in ("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies")) and not set(m.get("scripts",{}))&{"preinstall","install","postinstall"},"publisher runtime closure")
    req(target.is_dir() and not target.is_symlink(),"target path")
    req({p.relative_to(target) for p in target.rglob("*") if p.is_file()}==set(a1),"installed old file set")
    for n,(raw,_) in a1.items():req(not (target/n).is_symlink() and (target/n).read_bytes()==raw,"installed publisher bytes")
    before=tree();root_raw=(root/"package.json").read_bytes();m=json.loads(root_raw)
    req(m["dependencies"]["diff"]=="7.0.0","exact direct root declaration")
    expected,n=re.subn(rb'("diff"\s*:\s*)"7\.0\.0"',rb'\g<1>"8.0.4"',root_raw)
    req(n==1,"unique direct declaration");m["dependencies"]["diff"]="8.0.4";req(json.loads(expected)==m,"other root fields changed")
    oldlock=(root/"yarn.lock").read_text();prior,blocks=lock(oldlock);k="diff@7.0.0";k2="diff@8.0.4"
    req(k in prior and k2 not in prior and ("integrity",a["integrity"]) in prior[k] and ("version",old) in prior[k],"exact original target lock")
    block=next(x for keys,x in blocks if keys==[k]);repl=k2+':\n  version "'+new+'"\n  resolved "'+b["url"]+'"\n  integrity '+b["integrity"]+'\n'
    newlock=oldlock.replace(block,repl,1);post,_=lock(newlock)
    req(post.keys()==(prior.keys()-{k})|{k2} and all(post[x]==prior[x] for x in prior if x!=k),"non-target lock change")
    # Target-only changes on disposable runtime source.
    for n in a1.keys()-b1.keys():(target/n).unlink()
    for n,(raw,mode) in b1.items():
        p=target/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(mode);req(p.read_bytes()==raw,"new publisher bytes")
    (root/"package.json").write_bytes(expected);(root/"yarn.lock").write_text(newlock)
    req(tree()==before,"non-target file tree changed")
    req({p.relative_to(target) for p in target.rglob("*") if p.is_file()}==set(b1),"new publisher file set")
    (out/"diff-candidate-package.json").write_bytes(expected);(out/"diff-candidate.lock").write_text(newlock)
    (out/"diff-patch-proof.json").write_text(json.dumps({"publisher_files_before":len(a1),"publisher_files_after":len(b1),"non_target_tree":before,"non_target_tree_equal":True,"only_direct_root_dependency_changed":True,"old_selector":k,"new_selector":k2,"official_publisher":True,"formal_repair":False},indent=2))
elif mode=="verify":
    a=graph(baseline/"adm-candidate-npm.json");b=graph(out/"diff-candidate-npm.json")
    req(len(a)==len(b)==2177 and a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={("diff",)} and a[("diff",)]==old and b[("diff",)]==new,"strict raw graph")
    x=rows(load(baseline/"adm-candidate-inventory.json"));inv=inventory();y=rows(inv)
    req(x.keys()==y.keys() and len(y)==1042 and {k for k in x if x[k]!=y[k]}=={".","node_modules/diff"},"physical target-only changes")
    req(y["node_modules/diff"]["version"]==new,"target identity")
    def ids(r):return {("npm",v["name"],v["version"]) for v in r.values()}
    req(ids(x)-ids(y)=={("npm","diff",old)} and ids(y)-ids(x)=={("npm","diff",new)},"application identity delta")
    scope=load(baseline/"adm-scope.json");scope["merged-intelligence"]=[list(k) for k in sorted(ids(y))]
    actual={tuple(k) for v in scope.values() for k in v}
    req(len(actual)==2283 and ("npm","yaml","2.8.3") in actual and ("npm","yaml","2.4.2") not in actual and ("npm","adm-zip","0.6.1") in actual and ("npm","adm-zip","0.5.16") not in actual,"accepted repair43 retained and merged identity count")
    (out/"diff-candidate-inventory.json").write_text(json.dumps(inv,indent=2));(out/"diff-scope.json").write_text(json.dumps(scope,indent=2))
    (out/"diff-expected.json").write_text(json.dumps(sorted(actual)));(out/"diff-input.json").write_text(json.dumps({"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(actual)]}]}))
    print(json.dumps({"strict_graph_passed":True,"logical_paths":len(b),"physical_roots":len(y),"app_identities":len(ids(y)),"non_target_graph_differences":0,"only_direct_root_and_target_manifests_changed":True,"accepted_yaml_retained":True,"accepted_adm_zip_retained":True,"formal_repair":False}))
else:raise ValueError(mode)
