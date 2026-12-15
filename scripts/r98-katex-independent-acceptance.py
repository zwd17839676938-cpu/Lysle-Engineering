#!/usr/bin/env python3
"""Independent repair45 acceptance of archived measurements and a fresh offline scan.
Not a new production deployment or automatic promotion.
"""
import pathlib,json,sys,shutil,re,importlib.util
spec=importlib.util.spec_from_file_location("prior",pathlib.Path(__file__).with_name("r98-adm-independent-acceptance.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
R=m.require
E=m.E
J=E+"r98-katex-joint/"
D=E+"r98-diff-joint/"
T=("npm","katex","0.16.47","GHSA-238p-pmpm-9mq7")
A={
"control":("16913168782.zip",3243604,"a18fc9955f3b2ae08172a7297686de6a11ec04ee26be86cd0984cd3162cbf1a5",269,None),
"independent":("16913314598.zip",341182,"08aaffe930d20af4bb870b70b7f2307c5e9d24557a36c0e1739bdbd0fb98c3b7",16,15),
"frozen":("16918542249.zip",663694,"674d70259e1cd020255b6b008be524aa74a945dd7ba4344ff1d88dff81eca9d4",35,34),
"source":("16921233553.zip",29715,"f5355152c7f953c1f4df0b76dd7e6b973f7c338081c4b44fd0fef214c21d964b",8,7),
"browser":("16922712173.zip",111401,"5d8291a4329febaf75ff57d105494d304dbea2f74f62b72d9380ac5d55affa6a",23,22),
"native":("16925107062.zip",694996,"c54b31726d95f7aaf88fdd8aca85fddf72b05bafc24e7bce211293769a76a87d",42,41),
"joint":("16928720334.zip",4647775,"8f4415180c8fb24ce7f24ed3fae9d8f3bc1294d9ddebc060e2ec1a6242d43d39",348,None),
"scanner":("16473215176.zip",*m.A["scanner"][1:]),
"db":("16691555607.zip",*m.A["db"][1:])}
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def load(z,n):return m.load(z,n)
def sc(z,n):return {k:{tuple(x) for x in v} for k,v in load(z,n).items()}
def flatten(s):return set().union(*s.values())
def exact_graph(z,n):
    out={}
    def walk(v,k=()):
        R(not v.get("invalid") and not v.get("problems"),"dependency problem")
        for a,b in (v.get("dependencies") or {}).items():
            key=k+(a,);R(key not in out,"duplicate graph")
            out[key]=(b.get("version"),b.get("resolved"),b.get("integrity"))
            walk(b,key)
    walk(load(z,n));return out
def local_graph(z,n):
    g=exact_graph(z,n);k=("mermaid",);v,r,i=g[k]
    R(v=="11.17.2" and r.startswith("file:/") and r.endswith("/r98-local/mermaid-local-adapted.tgz"),"explicit local package resolution")
    g[k]=(v,"file:r98-local/mermaid-local-adapted.tgz",i)
    return g
def check_scan(z,n,ids,findings):
    R(m.findings(load(z,n))==(ids,findings),"raw scanner result "+n)
def prep(archives,out,work):
    out.mkdir(mode=0o700);work.mkdir(mode=0o700)
    z={k:m.verify_archive(archives/v[0],*v[1:]) for k,v in A.items()}
    b,p,f,s,r,n,j=(z[k] for k in ("control","independent","frozen","source","browser","native","joint"))
    # Whole outer archive is pinned; require complete inner candidate inventory.
    covered=set()
    for line in j.read(J+"SHA256SUMS").decode().splitlines():
        h,q=line.split("  ",1);q=q.removeprefix("./")
        R(q not in covered and q!="SHA256SUMS" and m.sha(j.read(J+q))==h,"joint inner checksum")
        covered.add(q)
    R(len(covered)==78 and {J+x for x in covered|{"SHA256SUMS"}}=={x for x in j.namelist() if x.startswith(J)},"joint inner coverage")
    for x in ("actual-native-npm.json","actual-physical.json","scope.json","expected-findings.json","frozen-inputs.json","verified-source-fixtures.json"):
        R(n.read("original-"+x)==f.read(x),"exact frozen baseline "+x)
    # Independent lock reversal at field granularity, including the parent artifact integrity.
    old=load(f,"frozen/package-lock.json");new=load(n,"candidate-package-lock.json")
    root0=load(f,"frozen/package.json");root1=load(n,"candidate-package.json")
    R(root0["devDependencies"]["mermaid"]=="11.17.2","original selector")
    root0["devDependencies"]["mermaid"]="file:r98-local/mermaid-local-adapted.tgz";R(root0==root1,"only local root selector")
    o=old["packages"];c=new["packages"];v=load(n,"native-stage.json");lp=load(r,"local-package-verdict.json")
    R(v["local_mermaid_sha256"]==lp["sha256"]=="3c9d0b162173057f9772fd3c959b4df06f210e2c085243f9c2228cddaf4386bf" and v["local_mermaid_integrity"]==lp["integrity"] and lp["staged"] and lp["files"]==1183,"local package provenance")
    R(c[""]["devDependencies"]["mermaid"]==c["node_modules/mermaid"]["resolved"]=="file:r98-local/mermaid-local-adapted.tgz" and c["node_modules/mermaid"]["integrity"]==lp["integrity"],"exact local lock binding")
    R(o["node_modules/mermaid"]["dependencies"]["katex"]=="^0.16.47" and c["node_modules/mermaid"]["dependencies"]["katex"]=="0.18.2","target selector")
    R(o["node_modules/katex"]["version"]=="0.16.47" and c["node_modules/katex"]["version"]=="0.18.2" and c["node_modules/katex"]["resolved"]=="https://registry.npmjs.org/katex/-/katex-0.18.2.tgz","exact target lock")
    R(c["node_modules/katex"]["integrity"]=="sha512-3snve4y0SXTMequLim1FMiPvLGElySam0blN5xQZBqEY3lOJz1TnuaaiugnBZBqHzlSAGmFTYL7MCQkORuLKCA==","official target integrity")
    R(o["node_modules/katex"]["dependencies"]==c["node_modules/katex"]["dependencies"]=={"commander":"^8.3.0"} and c["node_modules/katex/node_modules/commander"]["version"]=="8.3.0","target closure")
    for path,fields in (("",["devDependencies"]),("node_modules/mermaid",["resolved","integrity","dependencies"]),("node_modules/katex",["version","resolved","integrity"])):
        for field in fields:c[path][field]=o[path][field]
    R(new==old,"all other lock values unchanged")
    R(m.sha(n.read("candidate-package.json"))==v["candidate_root_sha256"] and m.sha(n.read("candidate-package-lock.json"))==v["candidate_lock_sha256"],"candidate inputs hash")
    oldg=exact_graph(f,"actual-native-npm.json");newg=local_graph(n,"actual-native-npm.json")
    R(len(oldg)==len(newg)==1715 and oldg.keys()==newg.keys(),"logical paths")
    R({k for k in oldg if oldg[k]!=newg[k]}=={("mermaid",),("mermaid","katex")},"only target and local parent resolution")
    R(oldg[("mermaid","katex")][0]=="0.16.47" and newg[("mermaid","katex")][0]=="0.18.2","target logical version")
    oldp=m.physical(f,"actual-physical.json",1013);newp=m.physical(n,"actual-physical.json",1013)
    R(oldp.keys()==newp.keys() and {k for k in oldp if oldp[k]!=newp[k]}=={".","node_modules/mermaid","node_modules/katex"},"only expected physical manifests")
    R(newp["."][2]==v["candidate_root_sha256"] and newp["node_modules/mermaid"][2]==v["mermaid_manifest_sha256"] and newp["node_modules/katex"][2]==v["katex_manifest_sha256"],"physical digest binding")
    R(load(f,"actual-physical.json")["exact_source_fixture_exclusions"]==load(n,"actual-physical.json")["exact_source_fixture_exclusions"] and len(load(n,"actual-physical.json")["exact_source_fixture_exclusions"])==6,"six exact source fixtures")
    for stage in ("","deployment/","restored/"):
        for name in ("native-stage.json","native-verdict.json","candidate-package.json","candidate-package-lock.json","logical-delta.json","physical-delta.json","scope.json","original-scope.json","target-closure-normalization.json","actual-physical.json"):
            R(j.read(J+stage+name)==n.read(name),"exact native replay "+stage+name)
        R(local_graph(j,J+stage+"actual-native-npm.json")==newg,"actual candidate graph "+stage)
        g=load(j,J+stage+"joint-native-comparison.json")
        R(g["actual_katex_publisher_files_equal"]==213 and g["actual_local_mermaid_files_equal"]==1183 and g["all_native_candidate_records_equal"] and g["old_control_graph_retained"],"actual complete target file measurement "+stage)
    # The previously accepted intelligence application must not change.
    for name in ("candidate-npm.json","restored-npm.json","candidate-physical.json","restored-physical.json","patch-proof.json","restored-frozen.sha256","findings.json","scan-expected.json","osv-result.json"):
        R(j.read(D+name)==b.read(D+name),"repair44 preserved "+name)
    app=m.physical(j,D+"restored-physical.json",1045)
    R(len(m.ids(app))==922 and len(m.graph(j,D+"restored-npm.json"))==2177 and m.graph(j,D+"restored-npm.json")==m.graph(j,E+"r31-anythingllm-installed-npm.json"),"actual restored application")
    R(j.read(D+"image-id.txt")==j.read(E+"r86-unified/running-image-after-recovery.txt") and j.read(D+"restored-frozen.sha256")==j.read(E+"installed-frozen.sha256")==j.read(E+"r44-loaded-merged.sha256"),"restored image and source binding")
    oldscope=sc(f,"scope.json");newscope=sc(n,"scope.json")
    R(oldscope.keys()==newscope.keys() and len(oldscope)==6,"complete scopes")
    for key in oldscope:
        want=(oldscope[key]-{T[:3]})|{("npm","katex","0.18.2")} if key=="Node-RED native archive" else oldscope[key]
        R(newscope[key]==want,"exact scope delta "+key)
    R(m.ids(oldp)==oldscope["Node-RED native archive"] and m.ids(newp)==newscope["Node-RED native archive"] and len(m.ids(newp))==900 and m.ids(app)==newscope["merged-intelligence"],"scope from actual inventories")
    oi,ni=flatten(oldscope),flatten(newscope)
    of={tuple(x) for x in load(f,"expected-findings.json")};nf=m.findings(load(n,"osv-result.json"))[1]
    R(len(oi)==len(ni)==2283 and oi-ni=={T[:3]} and ni-oi=={("npm","katex","0.18.2")} and len(of)==160 and len(nf)==159 and of-nf=={T} and not nf-of,"exact raw finding benefit")
    for zz,nn in ((f,"osv-result.json"),(b,D+"osv-result.json"),(j,D+"osv-result.json"),(p,"independent-osv.json")):check_scan(zz,nn,oi,of)
    for zz,nn in ((n,"osv-result.json"),(j,J+"restored/osv-result.json")):check_scan(zz,nn,ni,nf)
    R(load(p,"summary.json")["independent_same_snapshot_scan_passed"],"prior independent acceptance")
    for zz,nn in ((n,"osv-stderr.txt"),(j,J+"restored/osv-stderr.txt")):
        R(not re.search(r"could not load db|Error during extraction|failed to load",zz.read(nn).decode(),re.I),"scanner diagnostics")
    # Source/runtime and actual adapter evidence are pinned, independently cross checked.
    src=load(s,"source-build-verdict.json")
    R(src["strict_source_build_candidate"] and src["original_official_bundle_byte_equal"] and src["non_target_mapped_sources_equal"] and src["candidate_target_source_exact"] and src["frozen_inputs_equal_after_build"] and src["candidate_embedded_version_markers"]==["0.18.2"],"strict source build")
    R(s.read("source-build-verdict.json")==j.read(J+"source-build/source-build-verdict.json"),"repeated source verdict")
    full=load(r,"full-runtime-verdict.json")
    R(full["original_all_runtime_bytes_equal"] and full["original_publisher_runtime_files"]==full["candidate_runtime_files"]==552 and not full["non_target_group_deltas"] and full["target_sources_exact"] and full["paired_source_maps"],"full runtime maps")
    R(r.read("full-runtime-verdict.json")==j.read(J+"runtime-proof/full-runtime-verdict.json") and r.read("local-package-verdict.json")==j.read(J+"runtime-proof/local-package-verdict.json"),"repeated runtime proof")
    browser=load(r,"browser-verdict.json")["records"]
    R(len(browser)==2 and all(x["passed"] and x["flowchart"] and x["formula"] and x["invalid_diagram_rejected"] and x["theme_rerender"] and x["lazy_vendor_requests"]==1 and not x["page_errors"] and not x["blocked_external"] for x in browser),"actual browser tests")
    bi,bf=m.findings(load(r,"osv-original.json"));ci,cf=m.findings(load(r,"osv-candidate.json"))
    R(len(bi)==len(ci)==62 and len(bf)==10 and len(cf)==9 and bf-cf=={T} and not cf-bf,"actual embedded findings")
    # Independent checks of actual original consumers, recovery, isolation, memory.
    for name in ("original-filesystem-probe.txt","restored-image-filesystem-probe.txt","original-import-probe.txt","restored-image-import-probe.txt"):
        val=json.loads(j.read(D+name).decode().splitlines()[-1])
        R(val.pop("formal_repair") is False and val.pop("version")==("8.0.4" if "filesystem" in name else "0.6.1"),"native consumer version")
        keys=("actual_filesystem_consumer dry_run_unchanged unified_diff_roundtrip actual_edit_crlf_preserved missing_edit_denied outside_path_denied outside_symlink_denied outside_fixture_unchanged temporary_files_cleaned read_only_root nonroot_capabilityless env_file_unchanged yaml42_retained adm43_retained" if "filesystem" in name else "preassigned_ephemeral_encryption encryption_roundtrip env_file_unchanged read_only_root nonroot_capabilityless yaml42_retained actual_imported_plugin_flow synthetic_loopback_only import_default_inactive missing_manifest_denied archive_removed plugin_deleted").split()
        R(set(val)==set(keys) and all(x is True for x in val.values()),"actual original consumer "+name)
    d=m.P+"anything-llm/docker/"
    history=[load(j,d+x)["history"] for x in ("r10-history-before.json","r10-history-after.json","r15-history-restored.json")]
    R(history[0] and history[0]==history[1]==history[2],"chat recovery")
    def ranked(x):return [(a["id"],a["text"]) for a in load(j,d+x)["results"]]
    R(ranked("r20-memory-before.json") and ranked("r20-memory-before.json")==ranked("r20-memory-after.json") and not ranked("r20-memory-deleted.json"),"memory recovery")
    R(set(x[0] for x in ranked("r20-memory-before.json")).isdisjoint(x[0] for x in ranked("r20-other-workspace.json")),"memory isolation")
    a=ranked("r21-ranking-before.json");R(len(a)==2 and a==ranked("r21-ranking-restored.json") and "CEDAR-ORBIT-2047" in a[0][1],"ranking")
    R(ranked("r25-experience-before.json")==ranked("r25-experience-after.json") and len(ranked("r25-experience-before.json"))==2,"experience")
    for name in ("r26-experience-answer-before.json","r26-experience-answer-restored.json"):
        a=load(j,d+name);R(a["type"]=="textResponse" and a["error"] is None and a["textResponse"].strip()=="48373208920" and any("48373208920" in (x.get("text") or x.get("chunk") or "") for x in a["sources"]),"source-backed answer")
    a=load(j,d+"r26-empty-experience-control.json");R(not a["sources"] and "48373208920" not in (a.get("textResponse") or ""),"empty control")
    R(load(j,m.P+"gitea/r23-governance-before.json")==load(j,m.P+"gitea/r23-governance-after-denial.json"),"governance")
    R(j.read(E+"r34-evolution/input-before.sha256")==j.read(E+"r34-evolution/input-after.sha256"),"evolution input unchanged")
    R(b"denied actual seven" in j.read(E+"r34-evolution/cross-uid-result.txt") and b"Both actual MFA project and chat routes denied on OPA outage and recovered" in j.read(E+"r28-chain-result.txt"),"security")
    a=load(j,E+"r80-lgpl/relinked-app-probe.json");live=load(j,E+"r86-unified/live-relinked-probe.json")
    R(all(a[k]==live[k] for k in ("results","addonFiles","libraryFiles")) and live["maps"] and all("/opt/lysle-lgpl-relink/lib/" in x for x in live["maps"]),"native library recovery")
    R(load(j,D+"restored-yaml-native.json")=={"version":"2.8.3","actual_langchain_yaml_resolution":True,"native_assertions":7,"after_recovery":True},"restored YAML")
    final=load(j,J+"summary.json")
    R(all(final[k] for k in ("original_joint_gates_passed","original_repair44_control_retained","actual_node_red_candidate_running_after_original_recovery","admin_editor_disabled","anonymous_project_denied","independent_acceptance_required")) and not any(final[k] for k in ("formal_repair","production_clearance","distribution_clearance")) and final["same_snapshot_matches"]==159,"joint gates")
    for k in ("scanner","db"):
        dst=work/k;dst.mkdir()
        for name in z[k].namelist():
            q=dst.joinpath(*pathlib.PurePosixPath(name).parts);q.parent.mkdir(parents=True,exist_ok=True)
            with z[k].open(name) as a,q.open("xb") as h:shutil.copyfileobj(a,h)
    scanner=work/"scanner/osv-scanner";scanner.chmod(0o500)
    R(m.file_sha(scanner)=="fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8" and m.file_sha(scanner)==(work/"db/scanner.sha256").read_text().split()[0],"scanner identity")
    write(out/"expected.json",sorted(ni));write(out/"expected-findings.json",sorted(nf))
    write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ni)]}]})
    verdict={"originals_verified":len(A),"zip_members":sum(x[3] for x in A.values()),"inner_hashes_where_complete":sum(x[4] or 0 for x in A.values())+78,"actual_node_red_logical_paths":1715,"actual_node_red_physical_roots":1013,"actual_node_red_identities":900,"actual_intelligence_logical_paths":2177,"actual_intelligence_physical_roots":1045,"actual_intelligence_identities":922,"non_target_graph_differences":0,"non_target_manifest_differences":0,"actual_restored_graph_and_physical_inventory_equal":True,"original_control_retained":True,"source_and_runtime_verified":True,"actual_installed_file_evidence_verified":1396,"actual_browser_assertions":10,"archived_scan_verified":True,"history_memory_ranking_experience_recovery_verified":True,"security_and_evolution_evidence_verified":True,"native_library_recovery_verified":True,"actual_import_probes_verified":2,"actual_filesystem_probes_verified":2,"full_system_acceptance":False,"production_clearance":False,"distribution_clearance":False}
    write(out/"evidence-verdict.json",verdict);print(json.dumps(verdict))
def finish(out):
    R(not re.search(r"could not load db|Error during extraction|failed to load",(out/"independent-stderr.txt").read_text(),re.I),"independent scanner error")
    seen,new=m.findings(json.loads((out/"independent-osv.json").read_text()))
    R(seen=={tuple(x) for x in json.loads((out/"expected.json").read_text())} and new=={tuple(x) for x in json.loads((out/"expected-findings.json").read_text())} and len(seen)==2283 and len(new)==159,"independent actual scan")
    v=json.loads((out/"evidence-verdict.json").read_text())
    R(v["actual_restored_graph_and_physical_inventory_equal"] and v["archived_scan_verified"],"evidence verdict")
    v.update({"independent_same_snapshot_scan_passed":True,"identities_scanned":len(seen),"remaining_matches":len(new),"removed_matches":1,"introduced_matches":0,"component_joint_acceptance_candidate":True,"formal_ledger_promotion_required":True})
    write(out/"summary.json",v);print(json.dumps(v))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(lambda x:pathlib.Path(x).resolve(),sys.argv[2:]))
    elif sys.argv[1]=="finish":finish(pathlib.Path(sys.argv[2]).resolve())
    else:raise ValueError("mode")
