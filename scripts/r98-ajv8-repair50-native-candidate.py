#!/usr/bin/env python3
"""Repair50 bounded native graft: only nested AJV and its lock selector.
Independently verify exact logical subtree delta and all unrelated records."""
import pathlib,sys,importlib.util,json,hashlib,os,shutil,re
sp=importlib.util.spec_from_file_location("pub50",pathlib.Path(__file__).with_name("r98-ajv8-repair50-publisher-candidate.py"))
p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p);u=p.u;m=p.m;f=p.f;R=p.R
ORPHAN='node_modules/uri-js'
URI=('npm','uri-js','4.4.1')
def prep(archive,ctx,failed,benchmark_failed):
    z=m.prior.verify_archive(archive,2007921,"817d50c7c39a444a6c170232871b4198cea761677ab4e9ae8813fed1c4167b58",38,37)
    proof=m.prior.load(z,"preparation-proof.json");v=m.prior.load(z,"prospective-verdict.json")
    R(proof["publisher_identities"]==proof["physical_closure"]==18 and proof["parent_unchanged"] and proof["root_unchanged"] and proof["non_target_lock_bytes_equal"] and not proof["native_installed"] and not proof["formal_repair"] and v["expected_installed_scope_scan_identities"]==2280 and v["prospective_remaining_matches"]==150 and not v["introduced"],"exact preparatory evidence")
    ctx.mkdir(mode=0o700)
    for n in z.namelist():
        q=ctx/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(z.read(n))
    # Bind the correction to the original measured failure, not to an
    # assumption that a package is unused. Preserve the publisher proof.
    fail=m.prior.verify_archive(failed,6195432,"327893169c1cb7c2320d2996fb559e21fc7b96d2bef777c1a36165086670770b",221,None)
    pre="r98-ajv8-native/"
    p.verify_sums(fail,"SHA256SUMS",215)
    for name,num in (("r98-css-native/SHA256SUMS",20),("r98-uuid8-frozen-replay/SHA256SUMS",25),("r98-uuid8-native/SHA256SUMS",19),("r98-uuid9-frozen-replay/SHA256SUMS",32),("r98-uuid9-native/SHA256SUMS",23)):
        p.verify_sums(fail,name,num)
    retry=m.prior.verify_archive(benchmark_failed,5930405,"1316da42531a6d49d437d6b9213c8f104412e5adb83e96237323e0b4c3babe2d",203,None)
    p.verify_sums(retry,"SHA256SUMS",197)
    for name,num in (("r98-css-native/SHA256SUMS",20),("r98-uuid8-frozen-replay/SHA256SUMS",25),("r98-uuid8-native/SHA256SUMS",19),("r98-uuid9-frozen-replay/SHA256SUMS",32),("r98-uuid9-native/SHA256SUMS",23)):
        p.verify_sums(retry,name,num)
    R(m.graph(retry.read("r98-uuid9-frozen-replay/candidate-npm.json"))==m.graph((ctx/"original-npm.json").read_bytes()),"actual benchmark failure retained accepted49 graph")
    old,want=expected(ctx)
    R(m.graph(fail.read(pre+"original-full-npm.json"))==old,"actual failed run original graph")
    raw=m.prior.load(fail,pre+"candidate-npm.json")
    problems=raw.get("problems",[])
    R(len(problems)==1 and problems[0].startswith("extraneous: uri-js@4.4.1 ") and problems[0].endswith("/server-r98-ajv8-candidate/node_modules/uri-js"),"one actual orphan problem")
    extra=raw["dependencies"].pop("uri-js")
    R(extra["version"]=="4.4.1" and extra["extraneous"] and extra["problems"]==problems and set(extra["dependencies"])=={"punycode"} and extra["dependencies"]["punycode"]["version"]=="2.3.1","exact actual orphan subtree")
    raw.pop("problems")
    # This counterfactual is only a prediction from the failed archive.
    # Actual npm ls must subsequently run unmodified and have zero problems.
    R(m.graph(json.dumps(raw).encode())==want,"actual failed graph differs only by orphan subtree")
    R({k for k in old if k[-1]=="uri-js"}=={p.D+("uri-js",)} and not any(k[-1]=="uri-js" for k in want),"unique original logical consumer")
    R(any(k[-1]=="punycode" for k in want),"shared punycode remains required")
    inv=m.rows(m.read(ctx/"expected-physical.json"));R(inv==m.rows(m.prior.load(fail,pre+"candidate-physical.json")),"actual failed physical inventory")
    removed=inv.pop(ORPHAN)
    R((removed["name"],removed["version"])==URI[1:] and len(inv)==1041 and len(m.ids(inv))==919,"one exact orphan physical removal")
    scope=m.read(ctx/"expected-scope.json");before={tuple(t) for v in scope.values() for t in v}
    R([k for k,v in scope.items() if list(URI) in v]==["Node-RED native archive","merged-intelligence"],"URI retained in Node-RED")
    scope["merged-intelligence"]=sorted(m.ids(inv))
    after={tuple(t) for v in scope.values() for t in v}
    R(before==after and len(after)==2280,"full scanner input unchanged")
    m.write(ctx/"corrected-physical.json",{"rows":list(inv.values()),"gaps":[]})
    m.write(ctx/"corrected-scope.json",scope)
    m.write(ctx/"orphan-correction-proof.json",{"source_failed_run":49885029837,"source_failed_artifact":17040992212,"original_problem":problems[0],"removed_physical":removed,"expected_native_roots":1041,"expected_joint_roots":1044,"expected_app_identities":919,"expected_full_identities":2280,"shared_punycode_retained":True,"uri_js_retained_in_node_red":True,"counterfactual_graph_only":True,"actual_removal_verified":False,"formal_repair":False})
def package(ctx,n,v):
    rec=m.read(ctx/"publisher-records.json")[n+"@"+v];arc=(ctx/"publisher"/f.keyfile(n,v)).read_bytes()
    R(m.sha(arc)==rec["sha256"] and m.integrity(arc)==rec["integrity"],"exact publisher digest "+n)
    return rec,f.publisher_members(arc,n,v)[0]
def expected(ctx):
    g=m.graph((ctx/"original-npm.json").read_bytes());d=p.D
    old={k:v for k,v in g.items() if k[:len(d)]==d}
    R(old=={d:"8.13.0",d+("fast-deep-equal",):"3.1.3",d+("json-schema-traverse",):"1.0.0",d+("require-from-string",):"2.0.2",d+("uri-js",):"4.4.1",d+("uri-js","punycode"):"2.3.1"},"exact original target subtree")
    want={k:v for k,v in g.items() if k not in old}
    want.update({d:"8.18.0",d+("fast-deep-equal",):"3.1.3",d+("json-schema-traverse",):"1.0.0",d+("require-from-string",):"2.0.2",d+("fast-uri",):"3.1.9"})
    R(len(g)==2177 and len(want)==2176 and sum(v is None for v in want.values())==159,"exact bounded graph delta")
    return g,want
def apply(root,ctx,out):
    out.mkdir(mode=0o700);proof=m.read(ctx/"preparation-proof.json")
    R((root/"package.json").read_bytes()==(ctx/"original-package.json").read_bytes() and (root/"yarn.lock").read_bytes()==(ctx/"original.lock").read_bytes(),"exact accepted49 root and lock")
    inv=m.rows(m.inventory(root));R(inv==m.rows(m.read(ctx/"original-physical.json")) and len(inv)==1042,"exact complete accepted49 native inventory")
    for k,v in m.read(ctx/"physical-closure.json").items():
        R(inv[k]==v,"exact measured publisher closure "+k)
        rec,ff=package(ctx,v["name"],v["version"]);m.original_package(root/k,ff)
    old,of=package(ctx,"ajv","8.13.0");new,nf=package(ctx,"ajv","8.18.0")
    target=root/p.T;R(target.is_dir() and not target.is_symlink() and not (target/"node_modules").exists(),"no unexpected target descendants")
    R(not old["manifest"].get("bin") and not new["manifest"].get("bin"),"no target binary links expected")
    for q in root.rglob("*"):
        if q.is_symlink():R(not q.resolve().is_relative_to(target.resolve()),"unexpected target link "+str(q))
    orphan=root/ORPHAN
    R(orphan.is_dir() and not orphan.is_symlink() and not (orphan/"node_modules").exists(),"exact orphan root, no descendants")
    _,uf=package(ctx,"uri-js","4.4.1");m.original_package(orphan,uf)
    declarations=[]
    for k in inv:
        manifest=m.read(root/k/"package.json")
        for field in ("dependencies","optionalDependencies","peerDependencies"):
            if "uri-js" in (manifest.get(field) or {}):declarations.append((k,field,manifest[field]["uri-js"]))
    R(declarations==[(p.T,"dependencies","^4.4.1")],"exact unique installed runtime declaration "+str(declarations))
    for q in root.rglob("*"):
        if q.is_symlink():R(not q.resolve().is_relative_to(orphan.resolve()),"unexpected orphan link "+str(q))
    # Reject direct source imports from outside the two authenticated target
    # directories. Scan only executable JS/TS sources, not documentation.
    direct=[]
    rx=re.compile(rb"""(?:require\s*\(\s*|import\s*\(\s*|from\s+|import\s+)['"]uri-js(?:/[^'"]*)?['"]""")
    for d,dirs,files in os.walk(root,followlinks=False):
        base=pathlib.Path(d)
        dirs[:]=[k for k in dirs if not (base/k).is_symlink() and (base/k).relative_to(root).as_posix() not in {p.T,ORPHAN}]
        for name in files:
            q=base/name
            if not q.is_symlink() and q.suffix in (".js",".cjs",".mjs",".ts",".cts",".mts") and not name.endswith(".d.ts"):
                if rx.search(q.read_bytes()):direct.append(q.relative_to(root).as_posix())
    # Authenticate the single observed standalone upstream benchmark.
    # Preserve its bytes and distinguish declared production entrypoints
    # from benchmark tooling; do not suppress actual npm graph problems.
    bench="node_modules/fast-uri/benchmark/benchmark.mjs"
    R(direct==[bench],"unexpected executable direct URI consumer "+str(direct))
    fast=root/"node_modules/fast-uri";rec,ff=package(ctx,"fast-uri","3.1.9")
    m.original_package(fast,ff)
    bm=(root/bench).read_bytes();mf=m.read(fast/"package.json")
    R(m.sha(bm)=="45ba9783c3258e448b05bd371161ef9fcbeed332ba1e9455ca9c98edb24e1f33" and bm==ff["benchmark/benchmark.mjs"][0],"exact publisher standalone benchmark")
    R(m.sha((fast/"package.json").read_bytes())=="06728ad83c4df979c6895d089452622441e34afe9b1c24584e2acac8d94a2876" and mf["main"]=="index.js" and mf["type"]=="commonjs" and not any(mf.get(k) for k in ("exports","bin","dependencies","optionalDependencies","peerDependencies")) and not any(mf.get("scripts",{}).get(k) for k in ("preinstall","install","postinstall")) and not any("benchmark" in v for v in mf.get("scripts",{}).values()),"benchmark not declared runtime entry or lifecycle")
    R(m.sha((fast/"index.js").read_bytes())=="528ad63bf9d97d888d716ea0c7fff01b5d7054980bb671f0353065b7a7e093f4","authentic fast-uri runtime entry")
    bench_refs=[]
    brx=re.compile(rb"""(?:require\s*\(\s*|import\s*\(\s*|from\s+|import\s+)['"](?:fast-uri/benchmark(?:/[^'"]*)?|(?:\./|\.\./)benchmark/benchmark(?:\.mjs)?)['"]""")
    for d,dirs,files in os.walk(root,followlinks=False):
        for name in files:
            q=pathlib.Path(d)/name
            if not q.is_symlink() and q.suffix in (".js",".cjs",".mjs",".ts",".cts",".mts") and not name.endswith(".d.ts") and brx.search(q.read_bytes()):
                bench_refs.append(q.relative_to(root).as_posix())
    R(not bench_refs,"unexpected benchmark source consumers "+str(bench_refs))
    m.write(out/"benchmark-reference-proof.json",{"source_failed_run":49891065283,"source_failed_artifact":17041868716,"exact_publisher_script":bench,"script_sha256":m.sha(bm),"manifest_sha256":m.sha((fast/"package.json").read_bytes()),"runtime_entry":"index.js","runtime_entry_sha256":m.sha((fast/"index.js").read_bytes()),"observed_uri_source_references":direct,"other_uri_source_references":[],"observed_benchmark_importers":bench_refs,"declared_runtime_entry_or_lifecycle":False,"benchmark_execution_accepted":False,"benchmark_payload_preserved":True,"formal_repair":False})
    excluded={p.T,ORPHAN,"yarn.lock"};before=u.tree(root,excluded)
    shutil.rmtree(orphan)
    R(not orphan.exists(),"exact orphan removed from disposable candidate only")
    shutil.rmtree(target);target.mkdir()
    for k,(b,mode) in nf.items():
        dest=target/k;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);dest.chmod(mode)
    m.original_package(target,nf)
    (root/"yarn.lock").write_bytes((ctx/"candidate.lock").read_bytes())
    R(u.tree(root,excluded)==before,"all non-target file tree bytes and metadata exact")
    for k,v in m.read(ctx/"physical-closure.json").items():
        if k in (p.T,ORPHAN):continue
        rec,ff=package(ctx,v["name"],v["version"]);m.original_package(root/k,ff)
    m.write(out/"patch-proof.json",dict(proof,actual_native_graft=True,non_target_tree=before,non_target_tree_equal=True,root_and_parent_unchanged=True,retained_root_ajv_payload_unchanged=True,actual_target_files=len(nf),actual_orphan_removed=ORPHAN,unique_original_runtime_declaration=declarations,other_direct_source_imports=[],retained_standalone_benchmark=bench,shared_punycode_retained=True,formal_repair=False))
    shutil.copyfile(ctx/"candidate.lock",out/"candidate.lock");shutil.copyfile(ctx/"original-package.json",out/"candidate-package.json")
def measure(root,ctx,out):
    R((root/"package.json").read_bytes()==(ctx/"original-package.json").read_bytes() and (root/"yarn.lock").read_bytes()==(ctx/"candidate.lock").read_bytes(),"exact candidate frozen inputs")
    actual=m.inventory(root);m.write(out/"candidate-physical.json",actual);a=m.rows(actual);b=m.rows(m.read(ctx/"corrected-physical.json"))
    R(a==b and len(a)==1041 and len(m.ids(a))==919,"exact actual candidate physical inventory")
    old,want=expected(ctx);g=m.graph((out/"candidate-npm.json").read_bytes())
    R(g==want,"exact complete candidate graph, only intended URI subtree changes")
    R(m.graph((out/"original-full-npm.json").read_bytes())==old,"actual original full graph")
    R(not (root/ORPHAN).exists(),"no orphan after actual installation")
    for k,v in m.read(ctx/"physical-closure.json").items():
        if k==ORPHAN:continue
        rec,ff=package(ctx,v["name"],"8.18.0" if k==p.T else v["version"]);m.original_package(root/k,ff)
    x=m.read(out/"original-probe.json");y=m.read(out/"candidate-probe.json")
    R(x["version"]=="8.13.0" and y["version"]=="8.18.0" and x["assertions"]==y["assertions"]==67 and x["actual_pinecone_validator"] and x["actual_create_index"] and x["actual_upsert"] and not x["external_pinecone_service_tested"] and {k:v for k,v in x.items() if k!="version"}=={k:v for k,v in y.items() if k!="version"},"actual Pinecone validation and command equality")
    for label,count in (("uuid9",149),("uuid8",51)):
        q=m.read(out/("original-"+label+"-probe.json"));r=m.read(out/("candidate-"+label+"-probe.json"))
        R(q==r and q["assertions"]==count,"retained accepted49 consumer "+label)
    scope=m.read(ctx/"control-scope.json");scope["merged-intelligence"]=sorted(m.ids(a))
    R({k:{tuple(t) for t in v} for k,v in scope.items()}=={k:{tuple(t) for t in v} for k,v in m.read(ctx/"corrected-scope.json").items()},"actual exact full scope")
    ids={tuple(t) for v in scope.values() for t in v};R(len(ids)==2280,"actual full identity count")
    m.write(out/"scope.json",scope);m.write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ids)]}]})
    m.write(out/"native-verdict.json",{"actual_logical_paths":2176,"actual_physical_roots":1041,"actual_app_identities":919,"original_empty_records":159,"target_version_changes":1,"target_removed_logical_paths":2,"target_added_logical_paths":1,"target_physical_manifest_changes":1,"target_physical_roots_removed":1,"actual_orphan_removed":ORPHAN,"non_target_graph_differences":0,"non_target_manifest_differences":0,"actual_consumer_assertions_each":67,"retained_uuid9_assertions_each":149,"retained_uuid8_assertions_each":51,"frozen_candidate_reinstall_verified":False,"formal_repair":False})
def scan(ctx,out):
    ids,fs=m.prior.findings(m.read(out/"osv-result.json"));a={tuple(t) for v in m.read(out/"scope.json").values() for t in v};old={tuple(t) for t in m.read(ctx/"control-findings.json")}
    R(ids==a and len(ids)==2280 and len(fs)==150 and old-fs=={(*p.OLD,"GHSA-2g4f-4pwh-qvx6")} and not fs-old,"actual exact full installed historical scan")
    R((ids,fs)==m.prior.findings(m.read(ctx/"prospective-osv.json")),"actual installed scope equals prospective result")
    m.write(out/"scan-verdict.json",{"actual_identities":len(ids),"remaining_matches":len(fs),"removed":sorted(old-fs),"introduced":sorted(fs-old),"formal_repair":False})
if __name__=="__main__":
    mode=sys.argv[1]
    if mode in ("prepare","apply","verify","scan"):globals()[{"prepare":"prep","verify":"measure"}.get(mode,mode)](*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
