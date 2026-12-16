#!/usr/bin/env python3
"""Explicit placement replay from a fresh ordinary offline install, not Yarn-only acceptance."""
import hashlib,importlib.util,json,os,pathlib,shutil,stat,sys,tempfile
def require(v,msg):
    if not v: raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def write(p,obj):p.write_text(json.dumps(obj,sort_keys=True,indent=2)+"\n")
def payload(root):
    rows=[]
    for d,dirs,files in os.walk(root,followlinks=False):
        p=pathlib.Path(d)
        if p==root and "node_modules" in dirs:dirs.remove("node_modules")
        dirs.sort();files.sort()
        for name in dirs+files:
            q=p/name;k=q.relative_to(root).as_posix();st=q.lstat()
            require(not q.is_symlink(),"unexpected package payload symlink "+str(q))
            require(stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode),"special payload file "+str(q))
            rows.append([k,stat.S_IMODE(st.st_mode),sha(q.read_bytes()) if q.is_file() else None])
    return rows
def key(v):return (v["name"],v["version"],v["manifest_sha256"])
def checked(root,k):
    p=pathlib.PurePosixPath(k)
    require(not p.is_absolute() and ".." not in p.parts and p.parts[0]=="node_modules","invalid physical package path")
    q=root/p
    require(q.resolve().is_relative_to(root.resolve()),"unsafe package path "+k)
    cursor=root
    for part in p.parts:
        cursor=cursor/part
        require(not cursor.is_symlink(),"symlink in package path "+k)
    return q
def graph(raw):
    out={}
    def walk(v,p=()):
        require(not v.get("invalid") and not v.get("problems"),"invalid measured graph")
        for n,c in (v.get("dependencies") or {}).items():
            k=p+(n,);require(k not in out and ("version" in c or c=={}),"invalid graph node")
            out[k]=c.get("version");walk(c,k)
    walk(raw);return out
def main():
    root,reference,expected,out,script=map(pathlib.Path,sys.argv[1:])
    root,reference,expected,out,script=map(lambda p:p.resolve(),(root,reference,expected,out,script))
    require(root!=reference and not root.is_relative_to(reference) and not reference.is_relative_to(root),"separate replay root")
    require(not out.is_relative_to(root) and not out.is_relative_to(reference),"separate evidence directory")
    spec=importlib.util.spec_from_file_location("uuid_native",script);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    expected_data=load(expected/"candidate-physical.json")
    actual=m.m.inventory(root);a=m.m.rows(expected_data);b=m.m.rows(actual)
    require(len(a)==1042 and len(b)==1028,"exact pre-placement counts")
    require(sha((out/"candidate-physical.json").read_bytes())=="f95474b3f5b1150ca5629ac36eff3593cb7315c21aabdeefc0a64bdf0ef91fa1","exact measured ordinary physical failure")
    require(sha((out/"candidate-npm.json").read_bytes())=="1b061753067524ca429d504a1a3e37e76de647160f6efbe8a8f4c94604bca286","exact archived ordinary logical evidence")
    require(sha((expected/"candidate-physical.json").read_bytes())=="1ec08271807cb70828517fdf7ec25e326e18c31ba212123b51cc4eb386fd9da6" and sha((expected/"candidate-npm.json").read_bytes())=="c29dc862a6926c588a8023ff9de3b2312307c69e0fd3a3ad65400edc0fb112b3","exact authenticated native evidence")
    require(m.m.rows(load(out/"candidate-physical.json"))==b,"live ordinary inventory equals recorded inventory")
    g=graph(load(out/"candidate-npm.json"));e=graph(load(expected/"candidate-npm.json"))
    require(len(g)==2144 and len(e)==2177 and len(e.keys()-g.keys())==39 and len(g.keys()-e.keys())==6 and all(g[k]==e[k] for k in g.keys()&e.keys()),"exact measured ordinary logical failure")
    missing=a.keys()-b.keys();extra=b.keys()-a.keys();changed={k for k in a.keys()&b.keys() if a[k]!=b[k]}
    require((len(missing),len(extra),len(changed))==(42,28,2),"exact measured placement differences")
    require({key(v) for v in a.values()}=={key(v) for v in b.values()} and len({key(v) for v in a.values()})==922,"no version or manifest identity substitution")
    require(changed=={"node_modules/media-typer","node_modules/qs"} and a["node_modules/media-typer"]["version"]=="1.1.0" and b["node_modules/media-typer"]["version"]=="0.3.0" and a["node_modules/qs"]["version"]=="6.14.0" and b["node_modules/qs"]["version"]=="6.11.2","exact two measured placement version changes")
    require(sum(v is None for v in e.values())==sum(v is None for v in g.values())==159,"retained empty records")
    write(out/"ordinary-failure-proof.json",{"ordinary_yarn_only_gate_passed":False,"physical_expected":1042,"physical_actual":1028,"physical_missing":sorted(missing),"physical_extra":sorted(extra),"physical_changed":[{"path":k,"expected":a[k],"actual":b[k]} for k in sorted(changed)],"logical_expected":2177,"logical_actual":2144,"logical_missing":[list(k) for k in sorted(e.keys()-g.keys())],"logical_extra":[list(k) for k in sorted(g.keys()-e.keys())],"common_logical_version_changes":0,"manifest_identity_count":922,"manifest_identity_sets_equal":True,"formal_repair":False})
    require(not any(q.startswith(p+"/") for p in extra for q in a),"extra ancestor of expected package")
    require(not any(q.startswith(p+"/") for p in missing for q in b),"missing ancestor of ordinary package")
    require(m.m.rows(m.m.inventory(reference))==a,"reference inventory")
    # Only ordinary-install package bytes supply reconstruction. The previous
    # source-graft candidate is read for an independent exact payload comparison.
    sources={}
    for k,v in sorted(b.items()):
        if k!=".":sources.setdefault(key(v),[]).append(k)
    untouched=sorted((a.keys()&b.keys())-changed-{"."})
    def digest(p):return sha(json.dumps(payload(p),separators=(",",":")).encode())
    before={k:digest(checked(root,k)) for k in untouched}
    reference_before={k:digest(checked(reference,k)) for k in sorted(missing|changed)}
    def binlinks():
        return {p.relative_to(root).as_posix():os.readlink(p) for p in root.rglob("*") if p.is_symlink() and p.parent.name==".bin"}
    links=binlinks()
    dangling={k for k in links if not (root/k).exists()}
    records=[]
    with tempfile.TemporaryDirectory(prefix="r98-placement-",dir=out) as tmp:
        stage=pathlib.Path(tmp)
        for i,k in enumerate(sorted(missing|changed)):
            ident=key(a[k]);choices=sources[ident]
            ref_hash=reference_before[k]
            matches=[p for p in choices if digest(checked(root,p))==ref_hash]
            require(bool(matches),"no exact ordinary payload matching measured candidate "+k)
            source=checked(root,matches[0]);dst=stage/str(i)
            shutil.copytree(source,dst,ignore=lambda p,names:["node_modules"] if pathlib.Path(p)==source and "node_modules" in names else [],symlinks=True)
            require(digest(dst)==ref_hash,"staging payload digest "+k)
            records.append({"destination":k,"source":matches[0],"name":ident[0],"version":ident[1],"manifest_sha256":ident[2],"payload_sha256":ref_hash,"stage":str(i)})
        for k in sorted(extra,key=lambda k:(-k.count("/"),k)):
            shutil.rmtree(checked(root,k))
        for rec in sorted(records,key=lambda x:(x["destination"].count("/"),x["destination"])):
            k=rec["destination"];dst=checked(root,k)
            if k in changed:
                for p in dst.iterdir():
                    if p.name=="node_modules":continue
                    if p.is_symlink() or p.is_file():p.unlink()
                    else:shutil.rmtree(p)
            else:require(not dst.exists(),"new package unexpectedly exists "+k)
            dst.mkdir(parents=True,exist_ok=True)
            shutil.copytree(stage/rec["stage"],dst,dirs_exist_ok=True,symlinks=True)
            require(digest(dst)==rec["payload_sha256"],"placed package payload mismatch "+k)
    require(m.m.rows(m.m.inventory(root))==a,"exact complete reconstructed physical inventory")
    require(all(digest(checked(root,k))==h for k,h in before.items()),"unaffected installed payload changed")
    post=binlinks()
    require(m.m.rows(m.m.inventory(reference))==a and all(digest(checked(reference,k))==h for k,h in reference_before.items()),"reference remains unchanged")
    new_dangling=sorted({k for k in post if not (root/k).exists()}-dangling)
    write(out/"binary-link-diagnostics.json",{"before":links,"after":post,"preexisting_dangling":sorted(dangling),"new_dangling":new_dangling})
    require(not new_dangling,"new dangling binary link")
    write(out/"placement-proof.json",{"ordinary_yarn_only_gate_passed":False,"explicit_placement_reconstruction":True,"ordinary_missing":42,"ordinary_extra":28,"ordinary_changed":2,"exact_installed_payloads":records,"removed_extra":sorted(extra),"unchanged_package_payload_count":len(before),"all_untouched_payloads_equal":True,"reference_payloads_unchanged":True,"ordinary_payload_sources_only":True,"physical_inventory_equal":True,"new_dangling_bin_links":0,"formal_repair":False})
if __name__=="__main__":main()
