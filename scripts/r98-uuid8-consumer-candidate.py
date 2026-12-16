#!/usr/bin/env python3
"""R98 repair48 actual UUID8 consumer closure. Exact publisher bytes, no formal promotion."""
import pathlib,sys,importlib.util,json,shutil,re,os,concurrent.futures,collections,tarfile,io,hashlib
s=importlib.util.spec_from_file_location("native",pathlib.Path(__file__).with_name("r98-css-what-native-candidate.py"))
m=importlib.util.module_from_spec(s);s.loader.exec_module(m);R=m.R
E=m.prior.E;N="r98-css-native/";C=E+"r98-css-joint/";X=E+"r98-css-dual-joint/"
OLD=("npm","uuid","8.3.2");NEW=("npm","uuid","11.1.1")
P={"exceljs":("4.4.0","^8.3.0"),"@azure/msal-node":("2.9.2","^8.3.0"),"uuid-apikey":("1.5.3","^8.3.1")}
CHAINS=[("exceljs",),("mssql","tedious","@azure/identity","@azure/msal-node"),("uuid-apikey",)]
def keyfile(n,v):return n.replace("/","_")+"-"+v+".tgz"
def publisher_members(raw,n,v):
    # Old npm releases may use a historical single top-level directory.
    # No filesystem extraction, symlinks, special files, traversal or bundled
    # module paths. The actual manifest hash must also match measured inventory.
    roots=set();files={};dirs=set()
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for x in t:
            p=pathlib.PurePosixPath(x.name)
            R(not p.is_absolute() and p.parts and ".." not in p.parts,"unsafe archive path "+n+"@"+v)
            roots.add(p.parts[0]);R(len(roots)==1,"multiple publisher roots "+n+"@"+v)
            if x.isdir():
                if len(p.parts)>1:
                    k=pathlib.PurePosixPath(*p.parts[1:]).as_posix()
                    R(k not in files,"archive file/directory collision");dirs.add(k)
                continue
            R(x.isfile() and len(p.parts)>1 and p.parts[1]!="node_modules","unsafe archive member "+n+"@"+v)
            k=pathlib.PurePosixPath(*p.parts[1:]).as_posix()
            R(k not in files and k not in dirs,"duplicate/colliding member")
            files[k]=(t.extractfile(x).read(),x.mode&0o777)
    R(len(roots)==1 and "package.json" in files,"exact one manifest root "+n+"@"+v)
    obj=json.loads(files["package.json"][0]);R(obj["name"]==n and obj["version"]==v,"actual publisher manifest identity")
    for k in files:
        R(not any(p.as_posix() in files for p in pathlib.PurePosixPath(k).parents if p!=pathlib.PurePosixPath(".")),"archive file prefix collision")
    return files,next(iter(roots))
def acquire(n,v,cache):
    d=json.loads(m.pub.get("https://registry.npmjs.org/"+n+"/"+v,4000000))
    R(d["name"]==n and d["version"]==v,"registry identity "+n+"@"+v)
    dist=d["dist"];raw=m.pub.get(dist["tarball"],30000000)
    R(m.integrity(raw)==dist["integrity"] and hashlib.sha1(raw).hexdigest()==dist["shasum"],"publisher digest "+n+"@"+v)
    files,prefix=publisher_members(raw,n,v)
    manifest=json.loads(files["package.json"][0]);(cache/keyfile(n,v)).write_bytes(raw)
    return {"name":n,"version":v,"sha256":m.sha(raw),"integrity":dist["integrity"],"shasum":dist["shasum"],"url":dist["tarball"],"files":len(files),"license":manifest.get("license"),"manifest":manifest,"archive_root":prefix}
def prep(orig,out,root):
    out.mkdir();root.mkdir();cache=root/"publisher";cache.mkdir()
    j=m.prior.verify_archive(orig/"16952445250.zip",6576768,"869f4d32990e55e2189c9e3cc50fc985efd32ba60483811b5c9d5e21f15fc807",432,None)
    a=m.prior.verify_archive(orig/"16941945850.zip",3463426,"b0b104ebc3cc89f0a4a09416e1198543f2df5a4dc1cb3b8ceac01e846b7a1d15",100,None)
    i=m.prior.verify_archive(orig/"16951223092.zip",356925,"b6e875ee7f00aef0c5752a1a6bf7b2f4ab079c264c5492069f963da6f4599796",34,33)
    r=m.prior.verify_archive(orig/"16951833598.zip",472138,"4fe7ac6fae8539deb8f7914c1cd180b18dcff8f6ee3dd020e8a77273920a7988",14,13)
    ids,fs=m.prior.findings(m.prior.load(i,"independent-osv.json"))
    R(len(ids)==2282 and len(fs)==153 and OLD in ids and NEW not in ids and sum(x[:3]==OLD for x in fs)==1,"actual accepted47 scope")
    R((ids,fs)==m.prior.findings(m.prior.load(j,X+"osv-result.json")) and fs=={tuple(x) for x in m.prior.load(r,"baseline-findings.json")},"actual recovered and independent scan")
    row=next(x for x in m.prior.load(r,"candidate-review.json") if (x["name"],x["before"],x["after"])==("uuid","8.3.2","11.1.1"))
    R(row["candidate_matches"]==0 and row["all_paths_mapped"] and row["original_lock_integrity_bound"] and not row["dependency_field_changes"] and not row["lifecycle_changes"] and not row["all_selectors_allow"],"exact prospective metadata")
    raw=m.prior.load(a,N+"candidate-npm.json");R(m.graph(a.read(N+"candidate-npm.json"))==m.graph(j.read(C+"restored-npm.json")),"actual recovered graph")
    inv=m.rows(m.prior.load(a,N+"candidate-physical.json"));joint=m.rows(m.prior.load(j,C+"restored-physical.json"))
    # Accepted native and joint inventory schemas differ only in license
    # reporting, root path serialization, and three measured UTF8 placements.
    extra={"node_modules/protobufjs/node_modules/@protobufjs/utf8","node_modules/@huggingface/transformers/node_modules/@protobufjs/utf8","node_modules/nice-grpc/node_modules/@protobufjs/utf8"}
    R(len(inv)==1042 and len(joint)==1045 and inv.keys()-joint.keys()=={"."} and joint.keys()-inv.keys()==extra|{""},"exact historical placement difference")
    fields=("path","name","version","manifest_sha256")
    R(all({f:inv[k][f] for f in fields}==joint[k] for k in inv if k!="."),"all measured shared nonroot manifest records exact")
    R(all(joint[k]["name"]=="@protobufjs/utf8" and joint[k]["version"]=="1.1.1" and joint[k]["manifest_sha256"]=="0487ccf34c45f9a65ebc1cc553a9898df191e3f9cd530bf2aea7ad341c02afdc" for k in extra),"exact previously accepted extra roots")
    lock=a.read(N+"candidate.lock");idx,_=m.rev.yarn_index(lock,m.prior.load(a,"diff-candidate-package.json"))
    wanted={};edges=[];expected={}
    def resolve(parent,n):
        q=pathlib.PurePosixPath(parent)
        while True:
            k=(q/"node_modules"/n).as_posix()
            if k in inv:return k
            if q==pathlib.PurePosixPath("."):break
            q=q.parent
        raise RuntimeError("unresolved actual path "+parent+" "+n)
    def walk(p,n,b,k):
        R(not b.get("invalid") and not b.get("problems") and inv[p]["name"]==n and inv[p]["version"]==b["version"],"exact graph physical binding "+p)
        R(k not in expected,"duplicate logical path");expected[k]=b["version"];wanted[p]=inv[p]
        for name,c in (b.get("dependencies") or {}).items():
            pp=resolve(p,name);edges.append({"path":list(k+(name,)),"parent":p,"resolved":pp})
            walk(pp,name,c,k+(name,))
    for chain in CHAINS:
        b=raw;parent="."
        for n in chain:parent=resolve(parent,n);b=b["dependencies"][n]
        R(parent=="node_modules/"+chain[-1] and b["version"]==P[chain[-1]][0],"actual parent root")
        walk(parent,chain[-1],b,(chain[-1],))
    targets={k for k,v in wanted.items() if v["name"]=="uuid" and v["version"]=="8.3.2"}
    R(len(wanted)==95 and len(expected)==140 and targets=={"node_modules/"+n+"/node_modules/uuid" for n in P},"exact real closure counts")
    R(targets=={k for k,v in inv.items() if (v["name"],v["version"])==("uuid","8.3.2")},"all actual old target roots")
    # npm ls is a deduplicated report: repeated package occurrences may omit
    # children. Expand genuine installed manifest dependencies, never invent edges.
    seed_count=len(wanted);seed_expected=expected.copy();records={};errors=[];expanded=set();closure_edges=[]
    def acquisition(specs):
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            futures={pool.submit(acquire,n,v,cache):(n,v) for n,v in sorted(specs) if n+"@"+v not in records}
            for f in concurrent.futures.as_completed(futures):
                n,v=futures[f]
                try:records[n+"@"+v]=f.result()
                except Exception as e:errors.append({"name":n,"version":v,"error":str(e)})
        m.write(out/"publisher-acquisition.json",{"records":records,"errors":errors,"historical_prefixes":{k:x["archive_root"] for k,x in records.items() if x["archive_root"]!="package"}})
        R(not errors,"exact publisher acquisition failures "+str(errors))
    while set(wanted)-expanded:
        pending=sorted(set(wanted)-expanded)
        acquisition({(wanted[k]["name"],wanted[k]["version"]) for k in pending}|{("uuid","11.1.1")})
        for p in pending:
            x=wanted[p];rec=records[x["name"]+"@"+x["version"]];manifest=rec["manifest"]
            deps=manifest.get("dependencies") or {};optional=manifest.get("optionalDependencies") or {};peer=manifest.get("peerDependencies") or {}
            for n,selector in sorted((deps|optional|peer).items()):
                try:q=resolve(p,n)
                except RuntimeError:
                    R(n in optional or manifest.get("peerDependenciesMeta",{}).get(n,{}).get("optional"),"missing genuine required installed edge "+p+" "+n)
                    closure_edges.append({"parent":p,"dependency":n,"selector":selector,"optional_absent":True});continue
                R(inv[q]["name"]==n,"exact actual resolved identity")
                wanted[q]=inv[q]
                closure_edges.append({"parent":p,"dependency":n,"selector":selector,"resolved":q,"version":inv[q]["version"]})
            expanded.add(p)
    R(targets=={k for k,v in wanted.items() if v["name"]=="uuid" and v["version"]=="8.3.2"},"exact all target roots after closure expansion")
    R(len(wanted)>seed_count,"complete deduplicated reference expansion")
    m.write(out/"manifest-closure.json",{"seed_physical_packages":seed_count,"seed_logical_paths":len(seed_expected),"expanded_physical_packages":len(wanted),"physical_records":wanted,"edges":closure_edges,"formal_repair":False})
    def get(n,v):
        rec=records[n+"@"+v];arc=(cache/keyfile(n,v)).read_bytes()
        R(m.sha(arc)==rec["sha256"] and m.integrity(arc)==rec["integrity"],"exact publisher tar "+n)
        return rec,publisher_members(arc,n,v)[0]
    original=root/"original";original.mkdir()
    m.write(original/"package.json",{"name":"r98-uuid48-fixture","version":"1.0.0","private":True,"dependencies":{n:v for n,(v,_) in P.items()}})
    for p,x in sorted(wanted.items()):
        n,v=x["name"],x["version"];rec,files=get(n,v)
        R({q["integrity"] for q in idx[(n,v)] if q["integrity"]}=={rec["integrity"]},"exact frozen integrity "+p)
        R(m.sha(files["package.json"][0])==x["manifest_sha256"],"actual installed manifest "+p)
        for k,(b,mode) in files.items():
            dest=original/p/k;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);dest.chmod(mode)
    candidate=root/"candidate";shutil.copytree(original,candidate)
    old,oldfiles=get("uuid","8.3.2");new,newfiles=get("uuid","11.1.1")
    for field in ("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies"):
        R((old["manifest"].get(field) or {})==(new["manifest"].get(field) or {}),"unchanged target declared closure")
    for field in ("preinstall","install","postinstall"):
        R(old["manifest"].get("scripts",{}).get(field)==new["manifest"].get("scripts",{}).get(field),"target lifecycle")
    for path in sorted(targets):
        dest=candidate/path;m.original_package(dest,oldfiles);shutil.rmtree(dest);dest.mkdir()
        for k,(b,mode) in newfiles.items():
            q=dest/k;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b);q.chmod(mode)
    edits=[];refs={}
    for n,(v,selector) in P.items():
        rec,files=get(n,v);dest=candidate/"node_modules"/n;m.original_package(dest,files)
        raw,mode=files["package.json"];obj=json.loads(raw);R(obj["dependencies"]["uuid"]==selector,"exact original parent selector")
        newraw,count=re.subn(rb'("uuid"\s*:\s*)"'+re.escape(selector.encode())+b'"',lambda x:x[1]+b'"11.1.1"',raw);obj["dependencies"]["uuid"]="11.1.1"
        R(count==1 and json.loads(newraw)==obj,"one parent declaration adaptation")
        refs[n]=[]
        for k,(b,_) in files.items():
            if k.endswith((".js",".cjs",".mjs")) and not k.endswith(".min.js"):
                for match in re.finditer(rb'(?:require\(\s*["\x27]uuid[^"\x27]*["\x27]|from\s+["\x27]uuid[^"\x27]*["\x27])',b):
                    refs[n].append({"file":k,"reference":match[0].decode("utf8")})
        R(refs[n],"actual source import references "+n)
        R(all(re.search(r'["\x27]uuid["\x27]',x["reference"]) for x in refs[n]),"no removed UUID deep import "+n)
        (dest/"package.json").write_bytes(newraw);files["package.json"]=(newraw,mode)
        arc=m.tar(files);R(m.members(arc)==files,"exact deterministic local archive")
        name=keyfile(n,v).removesuffix(".tgz")+"-local.tgz";(out/name).write_bytes(arc)
        edits.append({"parent":n,"version":v,"selector_before":selector,"selector_after":"11.1.1","original_manifest_sha256":m.sha(raw),"candidate_manifest_sha256":m.sha(newraw),"local_archive":name,"local_sha256":m.sha(arc),"local_integrity":m.integrity(arc),"local_adaptation_not_upstream":True})
    def tree(root):
        excluded=targets|{"node_modules/"+n+"/package.json" for n in P}
        return {q.relative_to(root).as_posix():[m.fs(q),q.stat().st_mode&0o777] for q in root.rglob("*") if q.is_file() and not any(q.relative_to(root).as_posix()==k or q.relative_to(root).as_posix().startswith(k+"/") for k in excluded)}
    R(tree(original)==tree(candidate),"all non-target fixture file bytes and modes equal")
    m.write(out/"expected-graph.json",[[list(k),v] for k,v in sorted(expected.items())]);m.write(out/"actual-edges.json",edges)
    m.write(out/"publisher-records.json",records);m.write(out/"parent-source-references.json",refs)
    m.write(out/"fixture-provenance.json",{"physical_packages":len(wanted),"seed_logical_paths":len(expected),"seed_physical_packages":seed_count,"target_paths":sorted(targets),"parent_edits":edits,"old_target_files":len(oldfiles),"new_target_files":len(newfiles),"non_target_files":len(tree(original)),"formal_repair":False})
    for v in ("8.3.2","11.1.1"):shutil.copyfile(cache/keyfile("uuid",v),out/keyfile("uuid",v))
def verify(out,root):
    p=m.read(out/"fixture-provenance.json");a=m.graph((out/"original-npm.json").read_bytes());b=m.graph((out/"candidate-npm.json").read_bytes())
    expected={tuple(k):v for k,v in m.read(out/"expected-graph.json")}
    closure=m.read(out/"manifest-closure.json");inv=closure["physical_records"]
    def actual_resolution(chain):
        parent="."
        for name in chain:
            q=pathlib.PurePosixPath(parent)
            while True:
                k=(q/"node_modules"/name).as_posix()
                if k in inv:parent=k;break
                R(q!=pathlib.PurePosixPath("."),"actual fixture graph path not in authenticated original closure "+str(chain))
                q=q.parent
        return inv[parent]["version"]
    R(len(expected)==140 and all(actual_resolution(k)==v for k,v in expected.items()),"all 140 original measured paths retain actual identities")
    R(a.keys()==b.keys() and all(actual_resolution(k)==v for k,v in a.items()),"actual complete fixture graph bound to authenticated historical layout")
    for stage in ("original","candidate"):
        actual=m.rows(m.inventory(root/stage));actual.pop(".")
        R(actual.keys()==inv.keys(),"actual complete fixture physical path set")
        for k,r in actual.items():
            old=inv[k]
            if stage=="original" or (k not in p["target_paths"] and k not in {"node_modules/"+n for n in P}):R(r==old,"actual unchanged installed manifest "+k)
            elif k in p["target_paths"]:R(r["name"]=="uuid" and r["version"]=="11.1.1","actual target physical replacement")
            else:
                x=next(x for x in p["parent_edits"] if "node_modules/"+x["parent"]==k)
                R(r==dict(old,manifest_sha256=x["candidate_manifest_sha256"]),"actual local parent manifest")
    p["logical_paths"]=len(a)
    delta={k for k in a if a[k]!=b[k]}
    R(delta=={(n,"uuid") for n in P} and all(a[k]=="8.3.2" and b[k]=="11.1.1" for k in delta),"only three exact target path changes")
    x=m.read(out/"original-probe.json");y=m.read(out/"candidate-probe.json")
    R(x["versions"]==["8.3.2"]*3 and y["versions"]==["11.1.1"]*3 and x["assertions"]>0 and {k:v for k,v in x.items() if k!="versions"}=={k:v for k,v in y.items() if k!="versions"},"actual consumer output equality")
    m.write(out/"fixture-verdict.json",dict(p,actual_original_assertions=x["assertions"],actual_candidate_assertions=y["assertions"],actual_non_target_graph_differences=0,actual_consumer_results_equal=True,full_native_installation=False,formal_repair=False));print(json.dumps(m.read(out/"fixture-verdict.json")))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="verify":verify(*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
