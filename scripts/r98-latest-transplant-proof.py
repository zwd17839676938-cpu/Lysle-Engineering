#!/usr/bin/env python3
"""Measure exact native tree before and after the local transplant. No scan overrides."""
import hashlib,json,os,pathlib,stat,sys
mode,root_arg,latest_arg,out_arg=sys.argv[1:]
root,latest,out=map(lambda x:pathlib.Path(x).resolve(),(root_arg,latest_arg,out_arg))
allowed={"node_modules/body-parser/"+p for p in ("lib/read.js","lib/types/json.js","lib/types/raw.js","lib/types/text.js","lib/types/urlencoded.js")}
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def graph(f):
    result={}
    def walk(x,chain=()):
        assert not x.get("invalid") and not x.get("problems")
        for n,c in (x.get("dependencies") or {}).items():
            k=chain+(n,);result[k]=c.get("version");walk(c,k)
    walk(json.loads(f.read_text()))
    return result
def inventory():
    rows=[];gaps=[]
    def pkg(d):
        f=d/"package.json"
        if not f.is_file():gaps.append(str(d.relative_to(root)));return
        m=json.loads(f.read_bytes())
        assert m.get("name") and m.get("version")
        rows.append({"path":str(d.relative_to(root)),"name":m["name"],"version":m["version"],"license":m.get("license"),"manifest_sha256":sha(f)})
        mods(d/"node_modules")
    def mods(d):
        if not d.exists():return
        for x in sorted(d.iterdir()):
            if x.name.startswith("."):continue
            if x.is_symlink():gaps.append(str(x.relative_to(root)));continue
            if not x.is_dir():continue
            if x.name.startswith("@"):
                for c in sorted(x.iterdir()):
                    if c.is_symlink():gaps.append(str(c.relative_to(root)))
                    elif c.is_dir():pkg(c)
            else:pkg(x)
    pkg(root);assert not gaps
    return sorted(rows,key=lambda x:x["path"])
def tree():
    h=hashlib.sha256();count=0
    for d,dirs,files in os.walk(root,followlinks=False):
        dirs.sort();files.sort()
        for name in sorted(dirs+files):
            p=pathlib.Path(d)/name;rel=p.relative_to(root).as_posix()
            if rel in allowed:continue
            st=p.lstat()
            if stat.S_ISLNK(st.st_mode):value=os.readlink(p)
            elif stat.S_ISREG(st.st_mode):value=sha(p)
            elif stat.S_ISDIR(st.st_mode):value=None
            else:raise RuntimeError("unexpected file type "+rel)
            h.update((json.dumps([rel,st.st_mode,value],ensure_ascii=True)+"\n").encode());count+=1
    return {"sha256":h.hexdigest(),"entries":count}
baseline=json.loads((latest/"physical-inventory.json").read_text())
assert not baseline["gaps"] and baseline["physical_roots"]==1042 and baseline["physical_identities"]==922
rows=inventory()
assert rows==sorted(baseline["rows"],key=lambda x:x["path"]),"native physical inventory does not reproduce exact R82 manifests"
ids={("npm",r["name"],r["version"]) for r in rows}
assert ids=={tuple(x) for x in json.loads((latest/"combined-identity-input.json").read_text())["merged-intelligence"]}
assert [(r["path"],r["version"]) for r in rows if r["name"]=="body-parser"]==[("node_modules/@modelcontextprotocol/sdk/node_modules/express/node_modules/body-parser","2.4.0"),("node_modules/body-parser","1.20.4")]
actual=out/("latest-post-npm.json" if mode=="after" else "actual-npm.json")
a,b=graph(latest/"actual-npm.json"),graph(actual);assert a==b,"R82 logical graph differs"
proof={"logical_paths":len(a),"physical_roots":len(rows),"physical_identities":len(ids),"non_target_tree":tree(),"root_manifest_sha256":sha(root/"package.json"),"lock_sha256":sha(root/"yarn.lock"),"five_files":{p:sha(root/p) for p in sorted(allowed)}}
if mode=="before":
    (out/"latest-transplant-before.json").write_text(json.dumps(proof,indent=2))
elif mode=="after":
    old=json.loads((out/"latest-transplant-before.json").read_text())
    assert all(proof[k]==old[k] for k in proof if k!="five_files")
    assert all(proof["five_files"][k]!=old["five_files"][k] for k in allowed)
    source=json.loads((out/"source-transplant.json").read_text())
    assert source["physical_roots"]==1 and len(source["changes"])==5
    for item in source["changes"]:
        k=item["package_root"]+"/"+item["file"]
        assert k in allowed and item["base_sha256"]==old["five_files"][k] and item["upstream_sha256"]==proof["five_files"][k]
    proof.update({"exact_R82_graph":True,"exact_R82_physical_manifests":True,"non_target_tree_unchanged":True,"publisher_release":False,"formal_repair":False})
    (out/"latest-transplant-after.json").write_text(json.dumps(proof,indent=2))
else:raise ValueError(mode)
print(json.dumps(proof))
