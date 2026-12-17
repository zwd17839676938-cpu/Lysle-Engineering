#!/usr/bin/env python3
"""Repair51 explicit placement replay from fresh ordinary offline install, not Yarn-only acceptance."""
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
    require(len(a)==1034 and len(b)==1016,"exact pre-placement counts")
    for n,h in (("physical-delta.json","4ba66eb4c099cc56ce65ea278c5a920e6a858081d3db537690d61c1c0e2074b2"),("logical-delta.json","07838d061ccf22350cba455e99cf9792bff10cc18d057c896b4409ddad65cc00"),("ordinary-verdict.json","ce697a955713435a2d352f9ceee3c925d5ea2d51df55f6064b59c9da78d7e1fb")):
        require(sha((out/n).read_bytes())==h,"exact reproduced actual ordinary failure "+n)
    require(sha((out/"candidate-physical.json").read_bytes())=="bf291aebaa7783b35aa6bd1bb65cd4df1e41e16a6cce697530465ec0d93df15d","exact measured ordinary physical failure")
    require(sha((out/"candidate-npm.json").read_bytes())=="3f2b16a86c84aa4068e116d356d7222b4b6f118ee7ce6bd43db4bcbafda0babd","exact archived ordinary logical evidence")
    require(sha((expected/"candidate-physical.json").read_bytes())=="f6903eb3c51471510e8d259170de30b75926aa3fa4b9839664f993bd70dee089" and sha((expected/"candidate-npm.json").read_bytes())=="795c2a769e7207d0bdb4ef081b97e9bdb055ddbb1ee263a43831f315e9dd8cae","exact authenticated native evidence")
    require(m.m.rows(load(out/"candidate-physical.json"))==b,"live ordinary inventory equals recorded inventory")
    g=graph(load(out/"candidate-npm.json"));e=graph(load(expected/"candidate-npm.json"))
    require(len(g)==2123 and len(e)==2160 and len(e.keys()-g.keys())==43 and len(g.keys()-e.keys())==6 and all(g[k]==e[k] for k in g.keys()&e.keys()),"exact measured ordinary logical failure")
    missing=a.keys()-b.keys();extra=b.keys()-a.keys();changed={k for k in a.keys()&b.keys() if a[k]!=b[k]}
    require((len(missing),len(extra),len(changed))==(46,28,2),"exact measured placement differences")
    require({key(v) for v in a.values()}=={key(v) for v in b.values()} and len({key(v) for v in a.values()})==916,"no version or manifest identity substitution")
    require(changed=={"node_modules/media-typer","node_modules/qs"} and a["node_modules/media-typer"]["version"]=="1.1.0" and b["node_modules/media-typer"]["version"]=="0.3.0" and a["node_modules/qs"]["version"]=="6.14.0" and b["node_modules/qs"]["version"]=="6.11.2","exact two measured placement version changes")
    require(sum(v is None for v in e.values())==sum(v is None for v in g.values())==159,"retained empty records")
    write(out/"ordinary-failure-proof.json",{"ordinary_yarn_only_gate_passed":False,"physical_expected":1034,"physical_actual":1016,"physical_missing":sorted(missing),"physical_extra":sorted(extra),"physical_changed":[{"path":k,"expected":a[k],"actual":b[k]} for k in sorted(changed)],"logical_expected":2160,"logical_actual":2123,"logical_missing":[list(k) for k in sorted(e.keys()-g.keys())],"logical_extra":[list(k) for k in sorted(g.keys()-e.keys())],"common_logical_version_changes":0,"manifest_identity_count":916,"manifest_identity_sets_equal":True,"formal_repair":False})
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
    nested={"node_modules/"+n+"/node_modules/uuid" for n in ("exceljs","@azure/msal-node","uuid-apikey")}
    require(nested<=missing and all(key(a[k])==key(b["node_modules/uuid"]) for k in nested),"three exact deduplicated accepted UUID roots")
    require(len(before)==985,"exact untouched package count")
    ajv="node_modules/@pinecone-database/pinecone/node_modules/ajv"
    require(ajv in missing and key(a[ajv])==key(b["node_modules/ajv"]) and a[ajv]["version"]=="8.18.0","exact deduplicated AJV placement")
    require("node_modules/uri-js" not in a and "node_modules/uri-js" not in b and "node_modules/punycode" in a and a["node_modules/punycode"]==b["node_modules/punycode"],"exact orphan absent and shared punycode retained")
    require(len(missing|changed)==48,"exact target placement count")
    # Bind only UUID CLI links to the read-only reference, and require the
    # actual fresh root publisher executable as payload source for all copies.
    uuid_links={}
    for q in reference.rglob("uuid"):
        if q.is_symlink() and q.parent.name==".bin":
            k=q.relative_to(reference).as_posix();value=os.readlink(q)
            require(not os.path.isabs(value) and q.resolve().is_relative_to(reference),"safe reference UUID CLI link")
            target=q.resolve().relative_to(reference).as_posix()
            require(target in {x+"/dist/esm/bin/uuid" for x in nested|{"node_modules/uuid"}},"exact UUID CLI executable")
            uuid_links[k]=value
    require(len(uuid_links)==9,"nine exact accepted UUID CLI links")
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
    # Fresh Yarn may omit the three nested links or point at hoisted UUID.
    # Recreate link metadata only, never copy a package payload from reference.
    link_repairs=[]
    for k,value in sorted(uuid_links.items()):
        q=root/k
        require(q.resolve().is_relative_to(root),"unsafe UUID link destination")
        for anc in q.relative_to(root).parents:
            require(not (root/anc).is_symlink(),"UUID link ancestor symlink")
        previous=os.readlink(q) if q.is_symlink() else None
        require(not q.exists() or q.is_symlink(),"refuse replacing regular CLI file")
        if previous!=value:
            q.parent.mkdir(parents=True,exist_ok=True)
            if q.is_symlink():q.unlink()
            q.symlink_to(value);link_repairs.append({"path":k,"before":previous,"after":value})
        require(q.is_symlink() and q.resolve().is_file() and os.access(q,os.X_OK),"reconstructed executable UUID link")
    # Retain exactly the previously measured Multer nested link, even when
    # ordinary hoisting omits it. Only link metadata is copied, never payload.
    link="node_modules/multer/node_modules/.bin/mkdirp"
    value="../../../mkdirp/bin/cmd.js"
    rq=reference/link;q=root/link
    require(rq.is_symlink() and os.readlink(rq)==value and rq.resolve()==reference/"node_modules/mkdirp/bin/cmd.js","exact native retained mkdirp link")
    for anc in q.relative_to(root).parents:
        require(not (root/anc).is_symlink(),"mkdirp link ancestor symlink")
    require(not q.exists() or q.is_symlink(),"refuse replacing regular mkdirp CLI file")
    previous=os.readlink(q) if q.is_symlink() else None
    if previous!=value:
        q.parent.mkdir(parents=True,exist_ok=True)
        if q.is_symlink():q.unlink()
        q.symlink_to(value)
    require(q.is_symlink() and q.resolve()==root/"node_modules/mkdirp/bin/cmd.js" and q.resolve().is_file() and os.access(q,os.X_OK),"reconstructed executable mkdirp link")
    nestedroot=root/"node_modules/multer/node_modules";refnested=reference/"node_modules/multer/node_modules"
    actual_nested=m.nested_snapshot(nestedroot);ref_nested=m.nested_snapshot(refnested)
    def relative(snapshot,base):
        return {**snapshot,"links":[{**x,"resolved":pathlib.Path(x["resolved"]).relative_to(base).as_posix()} for x in snapshot["links"]]}
    require(relative(actual_nested,root)==relative(ref_nested,reference),"complete reconstructed nested link tree identity")
    write(out/"nested-preservation-proof.json",{"before":actual_nested,"after":actual_nested,"equal":True,"registered_nested_packages":0,"prior_failure_artifact":17058500718,"explicit_reconstruction_reference_equal":True})
    write(out/"mkdirp-link-proof.json",{"path":link,"before":previous,"after":value,"reference_equal":True,"actual_executable":True})
    post=binlinks()
    require({k:v for k,v in post.items() if pathlib.PurePosixPath(k).name=="uuid"}==uuid_links,"exact UUID CLI link topology")
    require(all(os.readlink(reference/k)==v for k,v in uuid_links.items()),"reference UUID links unchanged")
    require(m.m.rows(m.m.inventory(reference))==a and all(digest(checked(reference,k))==h for k,h in reference_before.items()),"reference remains unchanged")
    new_dangling=sorted({k for k in post if not (root/k).exists()}-dangling)
    write(out/"binary-link-diagnostics.json",{"before":links,"after":post,"preexisting_dangling":sorted(dangling),"new_dangling":new_dangling})
    require(not new_dangling,"new dangling binary link")
    write(out/"placement-proof.json",{"ordinary_yarn_only_gate_passed":False,"explicit_placement_reconstruction":True,"ordinary_missing":46,"ordinary_extra":28,"ordinary_changed":2,"exact_installed_payloads":records,"removed_extra":sorted(extra),"unchanged_package_payload_count":len(before),"all_untouched_payloads_equal":True,"reference_payloads_unchanged":True,"ordinary_payload_sources_only":True,"physical_inventory_equal":True,"new_dangling_bin_links":0,"uuid_cli_links_verified":len(uuid_links),"uuid_cli_link_repairs":link_repairs,"retained_multer_mkdirp_link_verified":True,"formal_repair":False})
if __name__=="__main__":main()
