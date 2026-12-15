#!/usr/bin/env python3
"""Verify exact publisher peer/bundled provenance and bounded css-what compatibility route.
Only a source-adapted isolated consumer fixture, never a full native repair.
"""
import base64,collections,hashlib,importlib.util,io,json,os,pathlib,re,shutil,stat,subprocess,sys,tarfile,zipfile
def mod(name):
    sp=importlib.util.spec_from_file_location(name,pathlib.Path(__file__).with_name(name+".py"))
    m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
rev=mod("r98-repair46-residual-review");pub=rev.pub;prior=rev.prior;R=prior.require
E=rev.E;D=rev.D;J=rev.J
TARGET=("css-what","6.1.0","8.1.0")
PARENTS={"css-select":"5.1.0","cheerio-select":"2.1.0"}
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,x):rev.write(p,x)
def read(p):return json.loads(p.read_bytes())
def safe_extract(raw,dst):
    dst.mkdir(parents=True,exist_ok=False)
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for x in t:
            p=pathlib.PurePosixPath(x.name);R(p.parts and p.parts[0]=="package" and not p.is_absolute() and ".." not in p.parts,"publisher member")
            if x.isdir():continue
            R(x.isfile() and len(p.parts)>1,"publisher regular file")
            q=dst.joinpath(*p.parts[1:]);q.parent.mkdir(parents=True,exist_ok=True)
            with q.open("xb") as f:shutil.copyfileobj(t.extractfile(x),f)
            q.chmod(0o755 if x.mode&0o111 else 0o644)
def tree(root):
    r={}
    for p in root.rglob("*"):
        if p.is_file():R(not p.is_symlink(),"no symlink");r[p.relative_to(root).as_posix()]=(sha(p.read_bytes()),p.stat().st_mode&0o777)
    return r
def resolve(physical,base,n):
    p=pathlib.PurePosixPath(base)
    while True:
        k=(p/"node_modules"/n).as_posix()
        if k in physical:return k
        if p==p.parent:break
        p=p.parent
    raise RuntimeError("actual physical resolution missing "+base+" "+n)
def prep(orig,out,work):
    out.mkdir(mode=0o700,parents=True,exist_ok=False);work.mkdir(mode=0o700,parents=True,exist_ok=False)
    z={k:prior.verify_archive(orig/v[0],*v[1:]) for k,v in rev.ARCHIVES.items()}
    review=prior.verify_archive(orig/"16929074301.zip",473291,"1bdaeb736f2c1881d267c8e8903576fd77f94026d2b0ccbc313b32f6820a2300",14,13)
    j,n,a=(z[k] for k in ("joint","native45","native44"))
    rows=prior.load(review,"candidate-review.json");route=next(x for x in rows if (x["name"],x["before"],x["after"])==TARGET)
    R(route["fully_fixed_historical_snapshot"] and not route["dependency_field_changes"] and not route["lifecycle_changes"] and not route["all_selectors_allow"] and route["original_lock_integrity_bound"],"exact residual candidate route")
    scope={k:{tuple(x) for x in v} for k,v in prior.load(n,"scope.json").items()}
    R([k for k,v in scope.items() if ("npm","css-what","6.1.0") in v]==["merged-intelligence"],"single target scope")
    yi,yr=rev.yarn_index(a.read("diff-candidate.lock"),prior.load(a,"diff-candidate-package.json"))
    phys={r["path"]:r for r in prior.load(j,D+"restored-physical.json")["rows"]}
    actual=prior.load(j,D+"restored-npm.json")
    R(len(phys)==1045 and len([x for x in phys.values() if (x["name"],x["version"])==TARGET[:2]])==1,"actual target physical root")
    records={};cache=work/"archives";cache.mkdir()
    def acquire(name,v):
        key=(name,v)
        if key not in records:records[key]=pub.fetch(name,v,cache)
        rec=records[key];raw=(cache/(name.replace("/","_")+"-"+v+".tgz")).read_bytes()
        R(sha(raw)==rec["sha256"],"fresh publisher bytes");return rec,raw
    def bound(name,v):
        rec,raw=acquire(name,v)
        locks=yi[(name,v)]
        R(locks and {x["integrity"] for x in locks}=={rec["integrity"]},"authentic exact Yarn integrity "+name+" "+v)
        return rec,raw
    # Recover exact parent peers absent from Yarn's flattened dependency stanza.
    peers=[]
    for item in prior.load(review,"residual-inventory.json"):
        for path in item["logical_paths"]:
            if path["parent_constraints"]:continue
            name,v=path["parent"];rec,raw=bound(name,v)
            with tarfile.open(fileobj=io.BytesIO(raw)) as t:digest=sha(t.extractfile("package/package.json").read())
            physical=[x for x in phys.values() if (x["name"],x["version"])==(name,v)]
            R(physical and all(x["manifest_sha256"]==digest for x in physical),"actual peer parent manifest "+name)
            manifest=rec["manifest"];child=path["name"]
            constraints={f:manifest.get(f,{}).get(child) for f in ("dependencies","optionalDependencies","peerDependencies") if child in (manifest.get(f) or {})}
            R(constraints,"actual publisher parent declaration "+name)
            peers.append({"path":path["path"],"parent":path["parent"],"constraint_fields":constraints,"publisher_sha256":rec["sha256"],"manifest_sha256":digest,"actual_parent_manifest_equal":True})
    R(len(peers)==4,"all missing parent declarations");write(out/"peer-constraint-proof.json",peers)
    # Bind two nested npm identities through authenticated enclosing publisher tar,
    # not a fabricated standalone integrity value.
    bundled=[];lock=prior.load(n,"candidate-package-lock.json")["packages"]
    npmrow=lock["node_modules/npm"];rec,raw=acquire("npm",npmrow["version"]);R(rec["integrity"]==npmrow["integrity"],"exact enclosing npm integrity")
    physical={x["path"]:x for x in prior.load(n,"actual-physical.json")["rows"]}
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for name,v in (("glob","13.0.6"),("minimatch","10.2.5")):
            path="node_modules/npm/node_modules/"+name;entry=lock[path]
            R(entry["version"]==v and entry.get("inBundle") and not entry.get("integrity"),"expected bundled lock record")
            b=t.extractfile("package/node_modules/"+name+"/package.json").read()
            R((json.loads(b)["name"],json.loads(b)["version"])==(name,v) and sha(b)==physical[path]["manifest_sha256"],"actual bundled manifest provenance")
            bundled.append({"name":name,"version":v,"enclosing_npm_version":npmrow["version"],"enclosing_publisher_sha256":rec["sha256"],"actual_manifest_sha256":sha(b),"enclosing_integrity_verified":True,"actual_bundled_manifest_equal":True,"standalone_tar_integrity_not_claimed":True})
    write(out/"bundled-provenance-proof.json",bundled)
    # Reconstruct the genuine installed Cheerio dependency closure in its exact
    # physical layout. Compare every original archive manifest to the measured one.
    phys={x["path"]:x for x in prior.load(j,D+"restored-physical.json")["rows"]}
    graph=actual["dependencies"]["cheerio"];R(graph["version"]=="1.0.0","original actual consumer")
    paths={};logical={}
    def walk(name,v,base,chain):
        p=resolve(phys,base,name);r=phys[p];R((r["name"],r["version"])==(name,v["version"]),"exact actual physical resolution")
        paths[p]=r;logical[chain]=v["version"]
        for k,b in (v.get("dependencies") or {}).items():walk(k,b,p,chain+(k,))
    # npm ls in the whole application abbreviates repeated subtrees. In the
    # isolated Cheerio fixture the earlier unrelated references no longer
    # suppress these two exact pre-existing edges. Bind both to actual full
    # graph paths and the original physical inventory, not arbitrary resolution.
    walk("cheerio",graph,".",("cheerio",))
    def actual_node(chain):
        q=actual
        for name in chain:q=q["dependencies"][name]
        return q
    expanded=[
        (("cheerio","encoding-sniffer","whatwg-encoding","iconv-lite"),("jsdom","whatwg-encoding","iconv-lite"),"node_modules/whatwg-encoding","node_modules/iconv-lite","0.6.3"),
        (("cheerio","encoding-sniffer","iconv-lite","safer-buffer"),("mysql2","iconv-lite","safer-buffer"),"node_modules/iconv-lite","node_modules/safer-buffer","2.1.2")]
    for path,proof,parent,physical,v in expanded:
        R(path not in logical and actual_node(proof)["version"]==v and resolve(phys,parent,path[-1])==physical and phys[physical]["version"]==v,"actual previously abbreviated edge")
        logical[path]=v;paths[physical]=phys[physical]
    write(out/"exact-context-expanded-edges.json",[{"fixture_path":list(p),"actual_full_graph_proof_path":list(q),"original_physical_root":r,"parent_physical_root":s,"version":v} for p,q,s,r,v in expanded])
    R({p for p,x in paths.items() if x["name"]=="css-what"}=={"node_modules/css-what"},"one actual target package root")
    oldroot=work/"original";newroot=work/"candidate";oldroot.mkdir()
    root={"name":"r98-cheerio-isolated-fixture","version":"1.0.0","private":True,"dependencies":{"cheerio":"1.0.0"}}
    write(oldroot/"package.json",root)
    for p,r in sorted(paths.items(),key=lambda x:(x[0].count("/"),x[0])):
        rec,raw=bound(r["name"],r["version"]);safe_extract(raw,oldroot/p)
        R(sha((oldroot/p/"package.json").read_bytes())==r["manifest_sha256"],"original physical manifest "+p)
    for path,proof,parent,physical,v in expanded:
        m=read(oldroot/parent/"package.json");R(path[-1] in m["dependencies"],"actual expanded parent declaration")
    source_refs=[]
    for name,v in PARENTS.items():
        p=oldroot/"node_modules"/name
        R(read(p/"package.json")["version"]==v,"actual source parent")
        for f in sorted(p.rglob("*")):
            if "node_modules" in f.relative_to(p).parts or f.suffix not in (".js",".mjs",".cjs",".ts") or not f.is_file():continue
            for line_no,line in enumerate(f.read_text(errors="strict").splitlines(),1):
                if "css-what" in line:source_refs.append({"parent":name,"file":f.relative_to(p).as_posix(),"line":line_no,"source_sha256":sha(f.read_bytes()),"reference":line.strip()[:300]})
    R({x["parent"] for x in source_refs}==set(PARENTS),"actual consumer references")
    write(out/"actual-source-references.json",source_refs)
    shutil.copytree(oldroot,newroot)
    target=newroot/"node_modules/css-what";shutil.rmtree(target)
    rec,raw=acquire("css-what","8.1.0")
    oldrec=records[("css-what","6.1.0")]
    R(rec["integrity"]==next(x["record"]["dist"]["integrity"] for x in prior.load(review,"registry-metadata.json") if x["name"]=="css-what" and x["requested"]=="8.1.0"),"actual candidate prior metadata binding")
    R(all((oldrec["manifest"].get(k) or {})==(rec["manifest"].get(k) or {}) for k in rev.FIELDS),"exact target dependency fields")
    R(all(oldrec["manifest"].get("scripts",{}).get(k)==rec["manifest"].get("scripts",{}).get(k) for k in rev.LIFECYCLE),"exact target lifecycle")
    safe_extract(raw,target)
    edits=[]
    for name,v in PARENTS.items():
        p=newroot/"node_modules"/name/"package.json";before=p.read_bytes()
        R(read(p)["dependencies"]["css-what"]=="^6.1.0","original exact parent selector")
        after,c=re.subn(rb'("css-what"\s*:\s*)"\^6\.1\.0"',lambda m:m[1]+b'"8.1.0"',before)
        expected=json.loads(before);expected["dependencies"]["css-what"]="8.1.0"
        R(c==1 and json.loads(after)==expected,"only exact parent selector");p.write_bytes(after)
        edits.append({"parent":name,"version":v,"path":p.relative_to(newroot).as_posix(),"before_sha256":sha(before),"after_sha256":sha(after),"only_changed_field":"dependencies.css-what","local_adaptation_not_upstream":True})
    before=tree(oldroot);after=tree(newroot);allowed={x["path"] for x in edits};prefix="node_modules/css-what/"
    a={k:v for k,v in before.items() if not k.startswith(prefix)};b={k:v for k,v in after.items() if not k.startswith(prefix)}
    R(a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}==allowed,"all non-target file bytes and executable modes equal")
    write(out/"fixture-provenance.json",{"original_physical_packages":len(paths),"actual_logical_paths":len(logical),"actual_logical_graph":[[list(k),v] for k,v in sorted(logical.items())],"original_physical_paths":sorted(paths),"parent_edits":edits,"target_sha256":rec["sha256"],"target_integrity":rec["integrity"],"target_original_sha256":oldrec["sha256"],"non_target_files_equal":len(a)-len(allowed),"target_entry_metadata_changes":route["entry_metadata_changes"],"fixture_only":True,"formal_repair":False})
    write(out/"publisher-records.json",{n+"@"+v:r for (n,v),r in records.items()})
    print(json.dumps({"actual_peer_constraints_recovered":len(peers),"nested_npm_manifest_provenance":len(bundled),"fixture_packages":len(paths),"fixture_logical_paths":len(logical),"non_target_files_equal":len(a)-len(allowed),"target_sha256":rec["sha256"]}),flush=True)
def verify(out,work):
    p=read(out/"fixture-provenance.json")
    def graph(raw):
        rows={}
        def walk(v,k=()):
            R(not v.get("invalid") and not v.get("problems"),"npm graph problem")
            for n,b in (v.get("dependencies") or {}).items():
                key=k+(n,);R(key not in rows,"duplicate path");rows[key]=b["version"];walk(b,key)
        walk(raw);return rows
    old=graph(read(out/"original-npm.json"));new=graph(read(out/"candidate-npm.json"));expected={tuple(k):v for k,v in p["actual_logical_graph"]}
    R(old==expected and old.keys()==new.keys(),"actual exact consumer graph topology")
    change={k for k in old if old[k]!=new[k]};R(change=={k for k in old if k[-1]=="css-what" and old[k]=="6.1.0"} and len(change)==2 and all(new[k]=="8.1.0" for k in change),"exact two logical target occurrences")
    a,b=(read(out/(v+"-probe.json")) for v in ("original","candidate"))
    R(a["version"]=="6.1.0" and b["version"]=="8.1.0" and a["node"]==b["node"]=="v24.22.3","actual runtime identity")
    R(a["assertions"]==b["assertions"] and a["assertions"]>=30 and a["results"]==b["results"] and a["parser_roundtrips"]==b["parser_roundtrips"],"strict actual consumer outputs and AST roundtrips")
    R(a["required_exports"]==b["required_exports"] and a["cjs_and_esm"] and b["cjs_and_esm"],"actual CJS/ESM consumer API")
    # Repeat byte invariants after all actual runtime probes.
    oldtree=tree(work/"original");newtree=tree(work/"candidate");allowed={x["path"] for x in p["parent_edits"]}
    x={k:v for k,v in oldtree.items() if not k.startswith("node_modules/css-what/")};y={k:v for k,v in newtree.items() if not k.startswith("node_modules/css-what/")}
    R(x.keys()==y.keys() and {k for k in x if x[k]!=y[k]}==allowed,"post-test exact non-target files")
    v={"actual_peer_constraints_recovered":4,"bundled_manifest_provenance":2,"actual_fixture_logical_paths":len(new),"actual_fixture_physical_packages":p["original_physical_packages"],"actual_target_logical_changes":2,"non_target_graph_differences":0,"non_target_files_equal":len(x)-len(allowed),"original_consumer_assertions":a["assertions"],"candidate_consumer_assertions":b["assertions"],"actual_consumer_results_equal":True,"actual_cjs_and_esm":True,"local_parent_adaptations":2,"native_full_install":False,"formal_repair":False}
    write(out/"fixture-verdict.json",v);print(json.dumps(v))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="verify":verify(*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
