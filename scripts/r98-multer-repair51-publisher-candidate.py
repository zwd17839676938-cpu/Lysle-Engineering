#!/usr/bin/env python3
"""R98 repair51 candidate: authenticated Multer publishers, measured closure,
bounded root selector/lock change and real disconnected multipart consumer fixture.
This is not a native full-application installation or formal acceptance."""
import pathlib,sys,importlib.util,json,hashlib,subprocess,re,shutil,collections
sp=importlib.util.spec_from_file_location("ajv50",pathlib.Path(__file__).with_name("r98-ajv8-repair50-publisher-candidate.py"))
p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p)
m=p.m;u=p.u;f=p.f;R=p.R
N="r98-ajv8-native/";F="r98-ajv8-frozen-replay/";J=m.prior.E+"r98-ajv8-joint/"
OLD=("npm","multer","2.0.0");NEW=("npm","multer","2.5.0")
OLDDEPS={"append-field":"^1.0.0","busboy":"^1.0.0","concat-stream":"^1.5.2","mkdirp":"^0.5.4","object-assign":"^4.1.1","type-is":"^1.6.4","xtend":"^4.0.0"}
NEWDEPS={"append-field":"^1.0.0","busboy":"^1.6.0","type-is":"^1.6.18"}
def prep(orig,out,work):
    out.mkdir(mode=0o700);work.mkdir(mode=0o700);cache=out/"publisher";cache.mkdir()
    j=m.prior.verify_archive(orig/"17051460613.zip",8119364,"9c53e570159925a3cf32badb871671acf7f34ac92f68181a66d0d319ce2b2f15",501,None)
    a=m.prior.verify_archive(orig/"17054300218.zip",743501,"97836a00c572201d1b62a1d7d21f73c6680c5c65d370aa0ae0da2dc9ba2194e8",82,None)
    h=m.prior.verify_archive(orig/"17047207024.zip",7264914,"c0d40a0af4963ff16fdf03056dad520bbbb7276f750cc5748f8734f259141599",272,None)
    r=m.prior.verify_archive(orig/"17055361908.zip",471495,"f70a79e406853df4129189849fb86c5dd9b832ca909a211cdb0642c9cfd826b0",15,14)
    ids,fs=m.prior.findings(m.prior.load(a,"r98-ajv50-acceptance-output/independent-osv.json"))
    scope=m.prior.load(h,F+"scope.json");R(len(ids)==2280 and len(fs)==150 and ids=={tuple(x) for v in scope.values() for x in v} and (ids,fs)==m.prior.findings(m.prior.load(j,J+"osv-result.json"))==m.prior.findings(m.prior.load(h,F+"osv-result.json")),"actual accepted50 scan and scopes")
    R(fs=={tuple(x) for x in m.prior.load(r,"baseline-findings.json")} and scope==m.prior.load(r,"baseline-scope.json"),"actual residual review")
    row=next(x for x in m.prior.load(r,"candidate-review.json") if (x["name"],x["before"],x["after"])==("multer","2.0.0","2.5.0"))
    R(row["candidate_matches"]==0 and row["candidate_already_present"] and row["all_paths_mapped"] and row["original_lock_integrity_bound"] and not row["all_selectors_allow"] and not row["entry_metadata_changes"] and not row["lifecycle_changes"] and row["dependency_field_changes"]=={"dependencies":{"before":OLDDEPS,"after":NEWDEPS}},"actual candidate review")
    g=m.graph(h.read(F+"candidate-npm.json"));R(g==m.graph(j.read(J+"restored-npm.json")) and len(g)==2176 and {k for k,v in g.items() if k[-1]=="multer" and v=="2.0.0"}=={("multer",)},"exact actual old graph")
    inv=m.rows(m.prior.load(h,F+"candidate-physical.json"));R(len(inv)==1041 and m.ids(inv)=={tuple(x) for x in scope["merged-intelligence"]} and {k for k,v in inv.items() if (v["name"],v["version"])==OLD[1:]}=={"node_modules/multer"},"actual old root")
    red=m.prior.load(j,m.prior.E+"r98-css-dual-joint/red/restored-actual-physical.json")
    rednew=[v for v in red.values() if (v["name"],v["version"])==NEW[1:]];R(rednew,"actual retained Node-RED new identity")
    lock=h.read(N+"candidate.lock").decode();idx=m.pub.lock(lock);root=h.read(N+"candidate-package.json");R(m.sha(root)==inv["."]["manifest_sha256"] and json.loads(root)["dependencies"]["multer"]=="2.0.0","actual root exact selector")
    records={};files={};wanted={};edges=[];post=[];todo=["node_modules/multer"];visited=set()
    def acquire(n,v):
        key=n+"@"+v
        if key not in records:
            rec=f.acquire(n,v,cache);records[key]=rec
            files[key]=f.publisher_members((cache/f.keyfile(n,v)).read_bytes(),n,v)[0]
        return records[key],files[key]
    def resolve(parent,n):
        q=pathlib.PurePosixPath(parent)
        while True:
            k=(q/"node_modules"/n).as_posix()
            if k in inv:return k
            if q==pathlib.PurePosixPath("."):break
            q=q.parent
        raise RuntimeError("unresolved actual path "+parent+" "+n)
    while todo:
        path=todo.pop(0)
        if path in visited:continue
        visited.add(path);v=inv[path];rec,ff=acquire(v["name"],v["version"])
        R(m.sha(ff["package.json"][0])==v["manifest_sha256"],"actual installed publisher manifest "+path)
        integrities={x[1] for selector,rows in idx.items() if selector.rpartition("@")[0]==v["name"] and ("version",v["version"]) in rows for x in rows if len(x)==2 and x[0]=="integrity"}
        R(integrities=={rec["integrity"]},"historical frozen publisher integrity "+path)
        wanted[path]=v;mf=rec["manifest"]
        R(not mf.get("optionalDependencies") and not mf.get("peerDependencies"),"unexpected optional/peer closure "+path)
        R(not any(mf.get("scripts",{}).get(k) for k in ("preinstall","install","postinstall")),"unexpected lifecycle "+path)
        for n,sel in sorted((mf.get("dependencies") or {}).items()):
            q=resolve(path,n);edges.append({"parent":path,"dependency":n,"selector":sel,"resolved":q,"version":inv[q]["version"]});todo.append(q)
    old,of=acquire("multer","2.0.0");new,nf=acquire("multer","2.5.0")
    R(old["manifest"]["dependencies"]==OLDDEPS and new["manifest"]["dependencies"]==NEWDEPS,"exact authentic changed runtime closure")
    R(all(m.sha(nf["package.json"][0])==v["manifest_sha256"] for v in rednew),"candidate publisher already retained actual Node-RED manifest")
    R(all((old["manifest"].get(k) or {})==(new["manifest"].get(k) or {}) for k in ("optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies")) and all(old["manifest"].get(k)==new["manifest"].get(k) for k in ("main","exports","type","bin","engines")) and not any(new["manifest"].get("scripts",{}).get(k) for k in ("preinstall","install","postinstall")),"all other runtime fields unchanged")
    for n,sel in sorted(NEWDEPS.items()):
        q=resolve("node_modules/multer",n);R(q in wanted,"new closure retained measured path")
        post.append({"parent":"node_modules/multer","dependency":n,"selector":sel,"resolved":q,"version":inv[q]["version"]})
    semver=pathlib.Path(subprocess.check_output(["npm","root","-g"],text=True).strip())/"npm/node_modules/semver"
    checks=[[x["version"],x["selector"]] for x in edges+post]
    R(all(json.loads(subprocess.check_output(["node","-e","const s=require(process.argv[1]); console.log(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8')).map(([v,r])=>s.satisfies(v,r))))",str(semver)],input=json.dumps(checks),text=True))),"all real closure selectors satisfied")
    # Keep exact old root/lock and change only target selector and required aliases.
    R(root.count(b'"multer": "2.0.0"')==1,"unique original root selector bytes")
    rootnew=root.replace(b'"multer": "2.0.0"',b'"multer": "2.5.0"',1);oldroot=json.loads(root);oldroot["dependencies"]["multer"]="2.5.0";R(oldroot==json.loads(rootnew),"only root target selector")
    blocks=u.blocks(lock);target=[b for b in blocks if u.block_keys(b)=={"multer@2.0.0"}];bus=[b for b in blocks if u.block_keys(b)=={"busboy@^1.0.0"}];typ=[b for b in blocks if u.block_keys(b)=={"type-is@^1.6.4","type-is@~1.6.18"}]
    R(len(target)==len(bus)==len(typ)==1 and "multer@2.5.0" not in idx and "busboy@^1.6.0" not in idx and "type-is@^1.6.18" not in idx,"exact lock anchors")
    target=target[0];bus=bus[0];typ=typ[0]
    targetnew='multer@2.5.0:\n  version "2.5.0"\n  resolved "'+new["url"]+'"\n  integrity '+new["integrity"]+'\n  dependencies:\n'+''.join('    '+n+' "'+sel+'"\n' for n,sel in sorted(NEWDEPS.items()))
    # Block split retains trailing newline; preserve its original count.
    targetnew=targetnew.rstrip("\n")+"\n"*(len(target)-len(target.rstrip("\n")))
    busnew=bus.replace(bus.splitlines()[0],"busboy@^1.0.0, busboy@^1.6.0:",1)
    typnew=typ.replace(typ.splitlines()[0],"type-is@^1.6.18, type-is@^1.6.4, type-is@~1.6.18:",1)
    for b in (target,bus,typ):R(lock.count(b)==1,"one lock block")
    candidate=lock.replace(target,targetnew,1).replace(bus,busnew,1).replace(typ,typnew,1)
    after=m.pub.lock(candidate)
    R(after.keys()==(idx.keys()-{"multer@2.0.0"})|{"multer@2.5.0","busboy@^1.6.0","type-is@^1.6.18"} and all(after[k]==idx[k] for k in idx if k!="multer@2.0.0"),"every existing unrelated lock record unchanged")
    R(after["busboy@^1.6.0"]==idx["busboy@^1.0.0"] and after["type-is@^1.6.18"]==idx["type-is@^1.6.4"] and ("integrity",new["integrity"]) in after["multer@2.5.0"],"exact new lock resolution")
    # Counterfactual subtree projection only; actual complete app npm ls must
    # later verify it, including any extraneous package roots.
    removed={k:v for k,v in g.items() if k[0]=="multer" and len(k)>1 and k[1] not in NEWDEPS}
    expected={k:v for k,v in g.items() if k not in removed};expected[("multer",)]="2.5.0"
    R(len(removed)==17 and len(expected)==2159,"bounded projected graph")
    # Fixture is built from authenticated bytes at actual measured locations.
    # It deliberately does not claim whole application installation.
    keep=set();queue=["node_modules/multer"]
    while queue:
        path=queue.pop(0)
        if path in keep:continue
        keep.add(path)
        queue += [x["resolved"] for x in (post if path=="node_modules/multer" else edges) if x["parent"]==path]
    R(keep<=set(wanted),"candidate closure subset")
    for label,selected in (("original",set(wanted)),("candidate",keep)):
        dest=work/label;dest.mkdir();m.write(dest/"package.json",{"name":"r98-multer-actual-closure-fixture","version":"1.0.0","private":True,"dependencies":{"multer":"2.0.0" if label=="original" else "2.5.0"}})
        for path in sorted(selected):
            item=wanted[path];ver="2.5.0" if label=="candidate" and path=="node_modules/multer" else item["version"]
            rec,ff=acquire(item["name"],ver);base=dest/path;base.mkdir(parents=True,exist_ok=True)
            for name,(b,mode) in ff.items():
                targetp=base/name;targetp.parent.mkdir(parents=True,exist_ok=True);targetp.write_bytes(b);targetp.chmod(mode)
            m.original_package(base,ff)
    for name,value in (("original-package.json",root),("candidate-package.json",rootnew),("original.lock",lock.encode()),("candidate.lock",candidate.encode()),("original-npm.json",h.read(F+"candidate-npm.json")),("original-physical.json",h.read(F+"candidate-physical.json"))):
        (out/name).write_bytes(value)
    m.write(out/"publisher-records.json",records);m.write(out/"physical-closure.json",wanted);m.write(out/"closure-edges.json",{"original":edges,"candidate_target":post,"candidate_roots":sorted(keep)})
    m.write(out/"control-scope.json",scope);m.write(out/"control-findings.json",sorted(fs));m.write(out/"projected-removed-paths.json",[[list(k),v] for k,v in sorted(removed.items())])
    m.write(out/"preparation-proof.json",{"publisher_identities":len(records),"original_fixture_physical_roots":len(wanted),"candidate_fixture_physical_roots":len(keep),"original_target_logical_paths":22,"projected_removed_paths":len(removed),"projected_full_logical_paths":len(expected),"original_root_selector":"2.0.0","candidate_root_selector":"2.5.0","non_target_lock_records_equal":True,"exact_publisher_bytes_verified":True,"new_version_already_present_in_node_red":True,"original_matches":11,"candidate_historical_matches":0,"native_installed":False,"formal_repair":False})
    print(json.dumps(m.read(out/"preparation-proof.json")))
def finish(out):
    a=m.read(out/"original-probe.json");b=m.read(out/"candidate-probe.json")
    R(a["version"]=="2.0.0" and b["version"]=="2.5.0" and a["assertions"]==b["assertions"] and a["assertions"]>=30,"actual version and assertions")
    R({k:v for k,v in a.items() if k!="version"}=={k:v for k,v in b.items() if k!="version"},"actual consumer result equality")
    v=m.read(out/"preparation-proof.json");v.update({"actual_disconnected_loopback_multipart_fixture":True,"actual_consumer_assertions_each":a["assertions"],"actual_consumer_results_equal":True,"full_application_native_install_verified":False,"formal_repair":False});m.write(out/"fixture-verdict.json",v);print(json.dumps(v))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="finish":finish(pathlib.Path(sys.argv[2]))
    else:raise ValueError("mode")
