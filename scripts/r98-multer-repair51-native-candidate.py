#!/usr/bin/env python3
"""R98 repair51 full native candidate; fail closed on actual graph/physical or
non-target differences. Never modify the accepted50 control or grant acceptance."""
import pathlib,sys,importlib.util,json,hashlib,os,shutil,re,tempfile,stat
sp=importlib.util.spec_from_file_location("pub51",pathlib.Path(__file__).with_name("r98-multer-repair51-publisher-candidate.py"))
p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p)
m=p.m;u=p.u;f=p.f;R=p.R
T="node_modules/multer"
ORPHAN={"node_modules/concat-stream","node_modules/buffer-from","node_modules/typedarray"}
OLD=("npm","multer","2.0.0");NEW=("npm","multer","2.5.0");OTHER=("npm","concat-stream","1.6.2")
def inside(path,roots):return any(path==r or path.startswith(r+"/") for r in roots)
def prep(archive,ctx,failed,retry):
    z=m.prior.verify_archive(archive,594013,"5d1052c518b3f1d25ce2b52bf07b363846910248edea14b64fdbdabacec351a7",41,40)
    v=m.prior.load(z,"fixture-verdict.json")
    R(v["actual_disconnected_loopback_multipart_fixture"] and v["actual_consumer_results_equal"] and v["actual_consumer_assertions_each"]==40 and v["publisher_identities"]==24 and v["original_fixture_physical_roots"]==23 and v["candidate_fixture_physical_roots"]==8 and v["projected_removed_paths"]==17 and v["projected_full_logical_paths"]==2159 and not v["formal_repair"] and not v["full_application_native_install_verified"],"actual bounded publisher fixture")
    ctx.mkdir(mode=0o700)
    for n in z.namelist():
        R(not n.startswith("/") and ".." not in pathlib.PurePosixPath(n).parts,"safe archive path")
        q=ctx/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(z.read(n))
    failed_zip=m.prior.verify_archive(failed,7266829,"b88b78d5d0a9848816b45ff78b0a7e2768e277ae3ba1ad5cd032c1adaee06845",275,None)
    counts={"SHA256SUMS":267,"r98-ajv8-frozen-replay/SHA256SUMS":37,"r98-ajv8-native/SHA256SUMS":30,"r98-css-native/SHA256SUMS":20,"r98-uuid8-frozen-replay/SHA256SUMS":25,"r98-uuid8-native/SHA256SUMS":19,"r98-uuid9-frozen-replay/SHA256SUMS":32,"r98-uuid9-native/SHA256SUMS":23}
    for name,count in counts.items():p.p.verify_sums(failed_zip,name,count)
    R(failed_zip.read("r98-ajv8-frozen-replay/candidate-physical.json")== (ctx/"original-physical.json").read_bytes(),"failed run actual accepted50 physical inventory")
    R(m.graph(failed_zip.read("r98-ajv8-frozen-replay/candidate-npm.json"))==m.graph((ctx/"original-npm.json").read_bytes()),"failed run actual accepted50 graph")
    oldrefs=m.prior.load(failed_zip,"r98-multer51-native/orphan-declarations.json")
    oldsource=m.prior.load(failed_zip,"r98-multer51-native/source-reference-proof.json")
    R(len(oldrefs["all_actual_incoming"])==8 and not oldrefs["unexpected_remaining_incoming"],"prior actual orphan gate")
    R(not oldsource["orphan_direct_source_references"] and not oldsource["external_links_to_removed_or_target"] and oldsource["actual_application_multer_importers"]==[{"path":"utils/files/multer.js","sha256":"60778bacdfb86e6a95c2953f0d53e229d5539841a4d3f0980caffa3a913a153d"}],"prior actual source gate")
    R(not any(k.startswith(T+"/") for k in m.rows(m.read(ctx/"original-physical.json"))),"no registered package nested in original Multer")
    r=m.prior.verify_archive(retry,7267438,"84b999b7423df5551b0db2c1fd8527d853dc3c3daa65fb9b1d4c49f9dd28a0c5",276,None)
    for name,count in counts.items():p.p.verify_sums(r,name,count+(1 if name=="SHA256SUMS" else 0))
    n=m.prior.load(r,"r98-multer51-native/nested-preservation-proof.json")
    R(n["equal"] and n["before"]==n["after"] and n["registered_nested_packages"]==0 and n["before"]["tree"]=={"entries":2,"sha256":"6e3b46eb8a6a581735b42c141be72e841063bcdde29c86294f28651c58ebbbfb"},"actual prior nested preservation")
    R(len(n["before"]["links"])==1 and n["before"]["links"][0]["path"]==".bin/mkdirp" and n["before"]["links"][0]["target"]=="../../../mkdirp/bin/cmd.js" and n["before"]["links"][0]["exists"],"actual retained mkdirp link")
    R(r.read("r98-ajv8-frozen-replay/candidate-physical.json")== (ctx/"original-physical.json").read_bytes() and m.prior.load(r,"r98-multer51-native/orphan-declarations.json")==oldrefs and m.prior.load(r,"r98-multer51-native/source-reference-proof.json")==oldsource,"prior retry actual control and reference evidence")
    m.write(ctx/"prior-nested-proof.json",n)
    m.write(ctx/"prior-failure-proof.json",{"artifact":17058500718,"zip_members":275,"hash_records":sum(counts.values()),"orphan_declarations":oldrefs,"source_references":oldsource,"nested_registered_packages":0})
def nested_snapshot(nested):
    R(nested.is_dir() and not nested.is_symlink(),"actual nested directory must be a real directory")
    st=nested.lstat();records=[]
    for base,dirs,files in os.walk(nested,followlinks=False):
        for name in sorted(dirs+files):
            q=pathlib.Path(base)/name
            if q.is_symlink():
                records.append({"path":q.relative_to(nested).as_posix(),"target":os.readlink(q),"resolved":str(q.resolve()),"exists":q.exists()})
    return {"root_mode":st.st_mode,"root_uid":st.st_uid,"root_gid":st.st_gid,"tree":u.tree(nested,set()),"links":sorted(records,key=lambda x:x["path"])}

def package(ctx,n,v):
    rec=m.read(ctx/"publisher-records.json")[n+"@"+v];arc=(ctx/"publisher"/f.keyfile(n,v)).read_bytes()
    R(m.sha(arc)==rec["sha256"] and m.integrity(arc)==rec["integrity"],"exact publisher digest "+n)
    return rec,f.publisher_members(arc,n,v)[0]
def expected(ctx):
    g=m.graph((ctx/"original-npm.json").read_bytes());removed={tuple(k):v for k,v in m.read(ctx/"projected-removed-paths.json")}
    R(removed=={k:v for k,v in g.items() if k[0]=="multer" and len(k)>1 and k[1] not in p.NEWDEPS} and len(removed)==17 and len(g)==2176,"exact authenticated old target subtree")
    want={k:v for k,v in g.items() if k not in removed};want[("multer",)]="2.5.0"
    R(len(want)==2159 and sum(v is None for v in want.values())==159,"projected logical paths")
    inv=m.rows(m.read(ctx/"original-physical.json"));R(len(inv)==1041 and len(m.ids(inv))==919,"exact old inventory")
    removed_ph={k for k in inv if inside(k,ORPHAN)}
    R(removed_ph==ORPHAN|{"node_modules/concat-stream/node_modules/"+n for n in ("isarray","readable-stream","safe-buffer","string_decoder")},"exact seven orphan candidate records")
    _,nf=package(ctx,"multer","2.5.0")
    after={k:dict(v) for k,v in inv.items() if k not in removed_ph}
    after[T].update(version="2.5.0",manifest_sha256=m.sha(nf["package.json"][0]),license=json.loads(nf["package.json"][0]).get("license"))
    # The inventory includes the application root. Its authenticated exact
    # dependency selector changes, but its name/version/license do not.
    oldraw=(ctx/"original-package.json").read_bytes();newraw=(ctx/"candidate-package.json").read_bytes()
    R(m.sha(oldraw)==inv["."]["manifest_sha256"]=="fbc041371db68502c9add3fd5df960c7d2f803ba60a1312811fe087c1646a739" and m.sha(newraw)=="e2a545fa2941cca377203c44057d0a917349098d92eacb7ea604ee6b857ddca2","authenticated exact root manifest hashes")
    oldroot=json.loads(oldraw);newroot=json.loads(newraw)
    R(oldroot["dependencies"]["multer"]=="2.0.0" and newroot["dependencies"]["multer"]=="2.5.0","exact root selector transition")
    oldroot["dependencies"]["multer"]="2.5.0"
    R(oldroot==newroot and (newroot["name"],newroot["version"],newroot.get("license"))==(inv["."]["name"],inv["."]["version"],inv["."]["license"]),"only authenticated root selector change")
    after["."]["manifest_sha256"]=m.sha(newraw)
    R({k for k in inv.keys()&after.keys() if inv[k]!=after[k]}=={".",T},"only root selector and target publisher manifest change")
    R(len(after)==1034 and len(m.ids(after))==916,"projected exact physical inventory")
    scope=m.read(ctx/"control-scope.json");before_ids={tuple(x) for v in scope.values() for x in v}
    scope["merged-intelligence"]=sorted(m.ids(after))
    after_ids={tuple(x) for v in scope.values() for x in v}
    R(len(before_ids)==2280 and len(after_ids)==2278 and before_ids-after_ids=={OLD,OTHER} and not after_ids-before_ids,"exact projected complete scope identities")
    return g,want,inv,after,scope,removed_ph
def apply(root,ctx,out):
    out.mkdir(mode=0o700)
    g,want,inv,after,scope,removed=expected(ctx)
    R((root/"package.json").read_bytes()==(ctx/"original-package.json").read_bytes() and (root/"yarn.lock").read_bytes()==(ctx/"original.lock").read_bytes(),"exact accepted50 root and lock")
    R(m.rows(m.inventory(root))==inv,"exact accepted50 full native physical inventory")
    R(m.graph((out.parent/"r98-ajv8-frozen-replay/candidate-npm.json").read_bytes())==g,"actual reconstructed accepted50 graph")
    for k,v in m.read(ctx/"physical-closure.json").items():
        R(inv[k]==v,"actual exact closure manifest "+k)
        rec,ff=package(ctx,v["name"],v["version"]);m.original_package(root/k,ff)
    # Resolve every installed runtime declaration against actual locations.
    # No remaining package may resolve into a proposed removed directory.
    def resolve(parent,n):
        q=pathlib.PurePosixPath(parent)
        while True:
            k=(q/"node_modules"/n).as_posix()
            if k in inv:return k
            if q==pathlib.PurePosixPath("."):return None
            q=q.parent
    incoming=[];blocked=[]
    for k in inv:
        mf=m.read(root/k/"package.json")
        for field in ("dependencies","optionalDependencies","peerDependencies"):
            for name,selector in (mf.get(field) or {}).items():
                q=resolve(k,name)
                if q in removed:
                    entry={"parent":k,"field":field,"name":name,"selector":selector,"resolved":q}
                    incoming.append(entry)
                    if k not in removed and not (k==T and name not in p.NEWDEPS):blocked.append(entry)
    m.write(out/"orphan-declarations.json",{"all_actual_incoming":incoming,"unexpected_remaining_incoming":blocked})
    R(not blocked,"actual retained runtime dependency resolves to orphan "+str(blocked))
    # Every external source reference is a blocker, not silently excluded.
    roots=ORPHAN|{T};direct=[];consumers=[];links=[]
    rx=re.compile(rb"""(?:require\s*\(\s*|import\s*\(\s*|from\s+|import\s+)['"](?:concat-stream|buffer-from|typedarray)(?:/[^'"]*)?['"]""")
    mx=re.compile(rb"""(?:require\s*\(\s*|import\s*\(\s*|from\s+|import\s+)['"]multer(?:/[^'"]*)?['"]""")
    for d,dirs,files in os.walk(root,followlinks=False):
        base=pathlib.Path(d)
        for name in dirs+files:
            q=base/name;k=q.relative_to(root).as_posix()
            if q.is_symlink() and not inside(k,roots):
                resolved=q.resolve()
                if any(resolved.is_relative_to((root/t).resolve()) for t in roots):links.append(k)
        dirs[:]=[k for k in dirs if not (base/k).is_symlink() and not inside((base/k).relative_to(root).as_posix(),roots)]
        for name in files:
            q=base/name;k=q.relative_to(root).as_posix()
            if not q.is_symlink() and q.suffix in (".js",".cjs",".mjs",".ts",".cts",".mts") and not name.endswith(".d.ts"):
                b=q.read_bytes()
                if rx.search(b):direct.append(k)
                if not inside(k,{"node_modules"}) and mx.search(b):consumers.append({"path":k,"sha256":m.sha(b)})
    m.write(out/"source-reference-proof.json",{"orphan_direct_source_references":sorted(direct),"external_links_to_removed_or_target":sorted(links),"actual_application_multer_importers":sorted(consumers,key=lambda x:x["path"]),"static_pattern_only":True})
    R(not direct and not links and consumers,"actual source or symlink blockers "+str(direct)+str(links))
    old,of=package(ctx,"multer","2.0.0");new,nf=package(ctx,"multer","2.5.0")
    R(not old["manifest"].get("bin") and not new["manifest"].get("bin"),"no target binary links")
    prior=m.read(ctx/"prior-failure-proof.json")
    R(m.read(out/"orphan-declarations.json")==prior["orphan_declarations"] and m.read(out/"source-reference-proof.json")==prior["source_references"],"reproduced prior actual gates")
    R(not any(k.startswith(T+"/") for k in inv),"no registered nested dependency; retain all actual directory contents")
    nested=root/T/"node_modules";nested_before=nested_snapshot(nested)
    previous=m.read(ctx/"prior-nested-proof.json")["before"]
    R(nested_before["tree"]["entries"]==previous["tree"]["entries"] and [(x["path"],x["target"],x["exists"]) for x in nested_before["links"]]==[(x["path"],x["target"],x["exists"]) for x in previous["links"]],"reproduce actual retained nested link structure")
    for link in nested_before["links"]:
        R(not any(pathlib.Path(link["resolved"]).is_relative_to((root/k).resolve()) for k in ORPHAN),"nested symlink cannot resolve to removed orphan")
    target_mode=stat.S_IMODE((root/T).lstat().st_mode)
    for k in ORPHAN|{T}:R((root/k).is_dir() and not (root/k).is_symlink(),"actual target directories "+k)
    exclude=roots|{"package.json","yarn.lock"};before=u.tree(root,exclude)
    for k in sorted(ORPHAN):shutil.rmtree(root/k)
    # Move the existing nested tree on the same filesystem; never reconstruct or delete it.
    with tempfile.TemporaryDirectory(prefix="r98-multer51-preserved-",dir=root.parent) as temp:
        saved=pathlib.Path(temp)/"node_modules"
        nested.rename(saved)
        try:
            shutil.rmtree(root/T);(root/T).mkdir();(root/T).chmod(target_mode)
            for name,(b,mode) in nf.items():
                dest=root/T/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);dest.chmod(mode)
        finally:
            (root/T).mkdir(exist_ok=True)
            R(not nested.exists() and not nested.is_symlink(),"no collision restoring original nested tree")
            saved.rename(nested)
    nested_after=nested_snapshot(nested)
    R(nested_after==nested_before,"nested tree bytes, ownership, permissions and link resolution unchanged")
    m.write(out/"nested-preservation-proof.json",{"before":nested_before,"after":nested_after,"equal":True,"registered_nested_packages":0,"prior_failure_artifact":prior["artifact"]})
    m.original_package(root/T,nf)
    (root/"package.json").write_bytes((ctx/"candidate-package.json").read_bytes())
    (root/"yarn.lock").write_bytes((ctx/"candidate.lock").read_bytes())
    R(u.tree(root,exclude)==before,"all unrelated actual file bytes and metadata exact")
    observed=m.inventory(root);m.write(out/"actual-post-graft-physical.json",observed)
    actual=m.rows(observed)
    delta={"expected_count":len(after),"actual_count":len(actual),"missing":sorted(after.keys()-actual.keys()),"extra":sorted(actual.keys()-after.keys()),"changed":[{"path":k,"expected":after[k],"actual":actual[k]} for k in sorted(after.keys()&actual.keys()) if after[k]!=actual[k]],"root_before":inv["."],"root_expected":after["."],"root_actual":actual.get(".")}
    m.write(out/"actual-post-graft-physical-delta.json",delta)
    R(actual==after,"exact candidate installed physical delta; complete diagnostic preserved")
    for k,v in m.read(ctx/"physical-closure.json").items():
        if k in removed or k==T:continue
        rec,ff=package(ctx,v["name"],v["version"]);m.original_package(root/k,ff)
    m.write(out/"patch-proof.json",{"actual_native_graft":True,"removed_physical_roots":sorted(removed),"removed_subtrees":sorted(ORPHAN),"original_physical_roots":1041,"expected_physical_roots":1034,"non_target_tree":before,"non_target_tree_equal":True,"actual_root_selector_only_changed":True,"candidate_lock_exact":True,"actual_target_publisher_files":len(nf),"formal_repair":False})
    shutil.copyfile(ctx/"candidate-package.json",out/"candidate-package.json");shutil.copyfile(ctx/"candidate.lock",out/"candidate.lock")
def verify(root,ctx,out):
    g,want,inv,after,scope,removed=expected(ctx)
    R((root/"package.json").read_bytes()==(ctx/"candidate-package.json").read_bytes() and (root/"yarn.lock").read_bytes()==(ctx/"candidate.lock").read_bytes(),"actual frozen inputs exact")
    actual=m.inventory(root);m.write(out/"candidate-physical.json",actual)
    R(m.rows(actual)==after,"actual exact full physical inventory")
    R(m.graph((out/"original-full-npm.json").read_bytes())==g,"actual original graph exact")
    raw=(out/"candidate-npm.json").read_bytes()
    R(m.graph(raw)==want,"actual unfiltered logical graph exact; no suppressed extra or invalid package")
    for name in ORPHAN:R(not (root/name).exists(),"actual orphan absent "+name)
    rec,ff=package(ctx,"multer","2.5.0");m.original_package(root/T,ff)
    nested=m.read(out/"nested-preservation-proof.json")
    R(nested["equal"] and nested["before"]==nested["after"]==nested_snapshot(root/T/"node_modules"),"actual retained nested tree after application execution")
    for label,version in (("original","2.0.0"),("candidate","2.5.0")):
        x=m.read(out/(label+"-probe.json"));R(x==m.read(ctx/(label+"-probe.json")) and x["version"]==version and x["assertions"]==40,"actual real multipart probe "+label)
    for label in ("ajv","uuid9","uuid8"):
        a=m.read(out/("candidate-"+label+"-probe.json"))
        baseline=out.parent/"r98-ajv8-frozen-replay"/("candidate-probe.json" if label=="ajv" else "candidate-"+label+"-probe.json")
        R(a==m.read(baseline),"retained actual accepted50 probe "+label)
    scope["merged-intelligence"]=sorted(m.ids(m.rows(actual)));ids={tuple(x) for v in scope.values() for x in v}
    R(len(ids)==2278,"actual full scope identities")
    m.write(out/"scope.json",scope);m.write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":a,"name":b,"version":c}} for a,b,c in sorted(ids)]}]})
    m.write(out/"native-verdict.json",{"actual_physical_roots":1034,"actual_logical_paths":2159,"actual_app_identities":916,"original_empty_records":159,"target_version_changes":1,"target_removed_logical_paths":17,"target_removed_physical_roots":7,"non_target_graph_differences":0,"non_target_manifest_differences":0,"actual_consumer_assertions_each":40,"retained_ajv_uuid_consumers_equal":True,"ordinary_yarn_only_gate_passed":False,"formal_repair":False})
def scan(ctx,out):
    ids,fs=m.prior.findings(m.read(out/"osv-result.json"));scope=m.read(out/"scope.json");before={tuple(t) for t in m.read(ctx/"control-findings.json")}
    target={t for t in before if t[:3]==OLD}
    R(len(target)==11 and ids=={tuple(t) for v in scope.values() for t in v} and len(ids)==2278 and len(fs)==139 and before-fs==target and not fs-before,"actual full installed same snapshot exact delta")
    m.write(out/"scan-verdict.json",{"actual_identities":len(ids),"remaining_matches":len(fs),"removed":sorted(before-fs),"introduced":sorted(fs-before),"formal_repair":False})
if __name__=="__main__":
    if sys.argv[1] not in ("prep","apply","verify","scan"):raise ValueError("mode")
    globals()[sys.argv[1]](*map(pathlib.Path,sys.argv[2:]))
