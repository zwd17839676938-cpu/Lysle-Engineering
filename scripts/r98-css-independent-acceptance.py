#!/usr/bin/env python3
"""Independent repair46 acceptance from original measured archives plus fresh offline scanner.
Does not promote the formal ledger or assert production/full-system acceptance."""
import json,pathlib,sys,shutil,re,importlib.util
spec=importlib.util.spec_from_file_location("prior",pathlib.Path(__file__).with_name("r98-adm-independent-acceptance.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);R=m.require
E=m.E;C=E+"r98-css-joint/";K=E+"r98-katex-joint/";D=E+"r98-diff-joint/";N="r98-css-native/"
OLD=("npm","css-what","6.1.0");NEW=("npm","css-what","8.1.0")
TARGETS={"node_modules/css-what","node_modules/css-select","node_modules/cheerio-select"}
A={
"control":("16928720334.zip",4647775,"8f4415180c8fb24ce7f24ed3fae9d8f3bc1294d9ddebc060e2ec1a6242d43d39",348,None),
"independent":("16931240717.zip",345106,"c5b79aed2dfa8fb4fbda7b448a0be4838e61d2f660c5a30aa1cd173a74b38ce4",20,19),
"fixture":("16929644274.zip",54531,"2bf79cd88ce3a40ae81285d822120c20f60b559dcc2521ee69b5d95bb652cb52",16,15),
"native":("16941945850.zip",3463426,"b0b104ebc3cc89f0a4a09416e1198543f2df5a4dc1cb3b8ceac01e846b7a1d15",100,None),
"replay":("16943075627.zip",849125,"4d9f42ce975a4deb6adf27909922f4d9b0f7d07b1990ea1ae084e71a875915a6",36,35),
"noble":("16945062150.zip",538508,"6acb3bfe9e7b7eba65f2d42c14ed795ba7408473075f1f525c2e727fb0e10acd",114,113),
"joint":("16947426641.zip",5354194,"002d29cab66b296d630a3826d5405453985a10a6132763112fe01a02ca9c2d30",370,None),
"scanner":("16473215176.zip",*m.A["scanner"][1:]),
"db":("16691555607.zip",*m.A["db"][1:])}
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def load(z,n):return m.load(z,n)
def coverage(z,prefix,count,exclude=()):
    seen=set()
    for l in z.read(prefix+"SHA256SUMS").decode().splitlines():
        h,n=l.split("  ",1);n=prefix+n.removeprefix("./")
        R(n not in seen and m.sha(z.read(n))==h,"inner checksum "+n);seen.add(n)
    R(len(seen)==count and seen|{prefix+"SHA256SUMS",*exclude}=={n for n in z.namelist() if n.startswith(prefix)},"inner coverage "+prefix)
def graph(z,n):
    r={}
    def walk(v,k=()):
        R(not v.get("invalid") and not v.get("problems"),"native dependency error")
        for a,b in (v.get("dependencies") or {}).items():
            key=k+(a,);R(key not in r and ("version" in b or b=={}),"invalid graph entry")
            r[key]=b.get("version");walk(b,key)
    walk(load(z,n));return r
def scope(z,n):return {k:{tuple(x) for x in v} for k,v in load(z,n).items()}
def lock(raw):
    rows={}
    for b in re.split(r"\n(?=[^\s#])",raw.decode()):
        if not b or b.startswith("#"):continue
        lines=b.splitlines();k=lines[0];R(k not in rows,"duplicate lock block");rows[k]=b
    return rows
def prep(orig,out,work):
    out.mkdir(mode=0o700);work.mkdir(mode=0o700)
    z={k:m.verify_archive(orig/v[0],*v[1:]) for k,v in A.items()}
    b,i,f,n,r,o,j=(z[k] for k in ("control","independent","fixture","native","replay","noble","joint"))
    coverage(j,C,27);coverage(j,K,78);coverage(b,K,78)
    coverage(n,"",98,(N+"SHA256SUMS",));coverage(n,N,20)
    old=graph(b,D+"restored-npm.json");new=graph(n,N+"candidate-npm.json")
    R(len(old)==len(new)==2177 and old.keys()==new.keys() and sum(v is None for v in old.values())==159 and {k for k,v in old.items() if v is None}=={k for k,v in new.items() if v is None},"strict complete logical paths")
    delta={k for k in old if old[k]!=new[k]};R(len(delta)==2 and all(k[-1]=="css-what" and old[k]=="6.1.0" and new[k]=="8.1.0" for k in delta),"exact target changes")
    R(graph(r,"replayed-npm.json")==new,"independent frozen layout graph")
    for x in (C+"candidate-npm.json",C+"restored-npm.json",E+"r31-anythingllm-installed-npm.json"):R(graph(j,x)==new,"actual image graph "+x)
    p=m.physical(b,D+"restored-physical.json",1045);q=m.physical(j,C+"candidate-physical.json",1045);native=m.physical(n,N+"candidate-physical.json",1042)
    R(p.keys()==q.keys() and {k for k in p if p[k]!=q[k]}==TARGETS and len(q.keys()-native.keys())==3 and all(q[k]==native[k] for k in native if k!=".") and len(m.ids(q))==922,"exact physical delta")
    R(q==m.physical(j,C+"restored-physical.json",1045)==m.physical(j,E+"r79-tar-fs/actual-physical-inventory.json",1045) and native==m.physical(r,"replayed-physical.json",1042),"restored actual physical inventory")
    for x in ("npm.json","physical.json","probe.json"):R(j.read(C+"candidate-"+x)==j.read(C+"restored-"+x),"restored raw bytes "+x)
    p0=load(n,N+"patch-proof.json");p1=load(j,C+"patch-proof.json")
    oldlock=n.read("diff-candidate.lock");newlock=n.read(N+"candidate.lock");lo,ln=lock(oldlock),lock(newlock)
    removed=set(lo)-set(ln);added=set(ln)-set(lo);changed={k for k in lo.keys()&ln.keys() if lo[k]!=ln[k]}
    R(removed=={"css-what@^6.1.0:"} and added=={"css-what@8.1.0:"} and changed=={"css-select@^5.1.0:","cheerio-select@^2.1.0:"},"exact raw lock block delta")
    R(m.sha(oldlock)==p0["original_lock_sha256"] and m.sha(newlock)==p0["candidate_lock_sha256"]==p1["candidate_lock_sha256"],"lock hashes")
    R(p1["publisher_bytes_verified"] and p1["old_target_files"]==27 and p1["new_target_files"]==28 and p1["local_parent_manifests"]==2 and p1["non_target_tree"]["entries"]==68009 and p1["non_target_bytes_and_metadata_equal"] and p1["original_root_manifest_unchanged"],"image patch proof")
    for x in p0["local_parents"]:
        k="node_modules/"+x["name"];R(p[k][2]==x["original_manifest_sha256"] and q[k][2]==x["candidate_manifest_sha256"],"local parent exact manifest")
        R(x["local_adaptation_not_upstream"] and x["local_integrity"] in ln[x["name"]+"@^"+x["version"].rsplit(".",1)[0]+".0:"],"local parent exact integrity")
    R(j.read(C+"restored-frozen.sha256")==j.read(E+"installed-frozen.sha256")==j.read(E+"r44-loaded-merged.sha256"),"restored frozen sources")
    before=j.read(C+"before-installed-frozen.sha256");R(before.replace(m.sha(oldlock).encode()+b"  yarn.lock",m.sha(newlock).encode()+b"  yarn.lock")==j.read(C+"restored-frozen.sha256"),"only frozen lock change")
    R(j.read(C+"image-id.txt")==j.read(E+"r86-unified/running-image-after-recovery.txt"),"same restored image")
    for x in ("candidate-npm.json","candidate-physical.json","patch-proof.json","findings.json","scan-expected.json","osv-result.json"):R(j.read(D+x)==b.read(D+x),"original diff control "+x)
    for x in ("actual-native-npm.json","actual-physical.json","scope.json","native-stage.json","native-verdict.json","joint-native-comparison.json","osv-result.json"):
        R(j.read(K+"restored/"+x)==b.read(K+"restored/"+x),"retained Node-RED "+x)
    red=m.physical(j,K+"restored/actual-physical.json",1013);R(len(m.ids(red))==900 and len(graph(j,K+"restored/actual-native-npm.json"))==1715,"actual Node-RED graph")
    os0=scope(b,K+"restored/scope.json");ns=scope(n,N+"scope.json");R(os0.keys()==ns.keys() and len(ns)==6,"six scopes")
    for k in ns:R(ns[k]==((os0[k]-{OLD})|{NEW}) if k=="merged-intelligence" else ns[k]==os0[k],"exact scope delta "+k)
    R(m.ids(q)==ns["merged-intelligence"] and m.ids(red)==ns["Node-RED native archive"],"actual installed scope")
    oi=set().union(*os0.values());ni=set().union(*ns.values())
    ob,of=m.findings(load(b,K+"restored/osv-result.json"));nb,nf=m.findings(load(n,N+"osv-result.json"))
    R(ob==oi and nb==ni and len(oi)==len(ni)==2283 and oi-ni=={OLD} and ni-oi=={NEW} and len(of)==159 and len(nf)==156 and of-nf=={x for x in of if x[:3]==OLD} and len(of-nf)==3 and not nf-of,"exact raw scanner delta")
    R(m.findings(load(i,"independent-osv.json"))==(oi,of),"prior independent scan")
    for zz,nn in ((r,"osv-result.json"),(j,C+"osv-result.json"),(j,C+"restored-osv-result.json")):R(m.findings(load(zz,nn))==(ni,nf),"actual raw scanner equality "+nn)
    for nn in ("osv-stderr.txt","restored-osv-stderr.txt"):R(not re.search(r"could not load db|Error during extraction|failed to load",j.read(C+nn).decode(),re.I),"scanner errors")
    for label in ("original","candidate"):
        x=load(j,C+label+"-probe.json");y=load(n,N+label+"-probe.json")
        R(x["assertions"]==145 and x["cjs_and_esm"] and {k:v for k,v in x.items() if k!="node"}=={k:v for k,v in y.items() if k!="node"},"actual consumer functional outputs")
        R(load(f,label+"-probe.json")==y,"fixture consumer proof")
    R(load(r,"replayed-probe.json")==load(n,N+"candidate-probe.json"),"frozen actual consumer proof")
    rv=load(r,"replay-verdict.json");R(rv["explicit_historical_layout_replay_passed"] and not rv["direct_frozen_gate_passed"] and rv["non_target_graph_differences"]==rv["non_target_manifest_differences"]==0,"explicit replay not direct Yarn")
    patch=load(o,"verdict.json");os=load(j,E+"r51-os-combined/anythingllm-snapshot-proof.json")
    R(patch["snapshot"]==os["snapshot"]=="20261215T200000Z" and patch["exact_requests"]==patch["verified_exact_requests"]==49 and patch["actual_patch_sha256"]==os["verified_patch_sha256"]=="ab7dc1b0e0497a078e016e41ca9187a105a3d22997abe676ef90eba502099096" and patch["signed_index_checks_passed"] and patch["actual_patch_deb_verified"],"historical snapshot proof")
    R(sorted(os["exact_requested_versions"])==sorted(x["request"] for x in load(o,"verified-requests.json")),"all exact signed requests")
    for k in ("anythingllm","llama","envoy"):
        path=E+"r51-os-combined/"+k+"-actual-dpkg.tsv";R(sorted(j.read(path).splitlines())==sorted(b.read(path).splitlines()),"complete signed OS inventory "+k)
    os=load(j,E+"r51-os-combined/summary.json");R(os==load(b,E+"r51-os-combined/summary.json") and os["signed_source_repairs"]==54 and os["binary_targets"]==120 and os["fresh_snapshot_remaining_matches"]==3513,"retained OS scope")
    for name in ("original-filesystem-probe.txt","original-import-probe.txt","restored-image-filesystem-probe.txt","restored-image-import-probe.txt"):
        val=json.loads(j.read((D if name.startswith("original") else C)+name).decode().splitlines()[-1])
        R(val.pop("formal_repair") is False and val.pop("version")==("8.0.4" if "filesystem" in name else "0.6.1") and val and all(x is True for x in val.values()),"actual original consumer "+name)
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
    R(load(j,C+"restored-yaml-native.json")=={"version":"2.8.3","actual_langchain_yaml_resolution":True,"native_assertions":7,"after_recovery":True},"restored YAML")
    final=load(j,C+"summary.json");redv=load(j,K+"summary.json")
    R(all(final[k] for k in ("original_joint_gates_passed","same_image_after_recovery","actual_post_recovery_full_scan","retained_repair45_node_red_control","independent_acceptance_required")) and not any(final[k] for k in ("formal_repair","production_clearance","distribution_clearance")) and final["same_snapshot_matches"]==156 and final["actual_restored_consumer_assertions"]==145,"actual final joint gate")
    R(all(redv[k] for k in ("actual_node_red_candidate_running_after_original_recovery","admin_editor_disabled","anonymous_project_denied")),"actual Node-RED recovery")
    for k in ("scanner","db"):
        dst=work/k;dst.mkdir()
        for name in z[k].namelist():
            q=dst.joinpath(*pathlib.PurePosixPath(name).parts);q.parent.mkdir(parents=True,exist_ok=True)
            with z[k].open(name) as a,q.open("xb") as h:shutil.copyfileobj(a,h)
    scanner=work/"scanner/osv-scanner";scanner.chmod(0o500)
    R(m.file_sha(scanner)=="fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8" and m.file_sha(scanner)==(work/"db/scanner.sha256").read_text().split()[0],"exact historical scanner")
    write(out/"expected.json",sorted(ni));write(out/"expected-findings.json",sorted(nf))
    write(out/"removed.json",sorted(of-nf))
    write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ni)]}]})
    verdict={"originals_verified":len(A),"zip_members":sum(x[3] for x in A.values()),"actual_intelligence_logical_paths":2177,"actual_intelligence_physical_roots":1045,"actual_intelligence_identities":922,"original_empty_records":159,"actual_node_red_logical_paths":1715,"actual_node_red_physical_roots":1013,"actual_node_red_identities":900,"non_target_graph_differences":0,"non_target_manifest_differences":0,"actual_restored_graph_and_physical_inventory_equal":True,"original_control_retained":True,"explicit_frozen_layout_replay_verified":True,"direct_frozen_gate_passed":False,"actual_consumer_assertions_each":145,"actual_signed_os_sources":54,"actual_os_binary_targets":120,"archived_scan_verified":True,"history_memory_ranking_experience_recovery_verified":True,"security_and_evolution_evidence_verified":True,"native_library_recovery_verified":True,"actual_import_probes_verified":2,"actual_filesystem_probes_verified":2,"full_system_acceptance":False,"production_clearance":False,"distribution_clearance":False}
    write(out/"evidence-verdict.json",verdict);print(json.dumps(verdict))
def finish(out):
    R(not re.search(r"could not load db|Error during extraction|failed to load",(out/"independent-stderr.txt").read_text(),re.I),"independent scanner errors")
    ids,fs=m.findings(json.loads((out/"independent-osv.json").read_text()))
    R(ids=={tuple(x) for x in json.loads((out/"expected.json").read_text())} and fs=={tuple(x) for x in json.loads((out/"expected-findings.json").read_text())} and len(ids)==2283 and len(fs)==156,"actual independent scan")
    v=json.loads((out/"evidence-verdict.json").read_text());R(v["actual_restored_graph_and_physical_inventory_equal"] and v["archived_scan_verified"],"evidence verdict")
    v.update({"independent_same_snapshot_scan_passed":True,"identities_scanned":len(ids),"remaining_matches":len(fs),"removed_matches":3,"introduced_matches":0,"component_joint_acceptance_candidate":True,"formal_ledger_promotion_required":True})
    write(out/"summary.json",v);print(json.dumps(v))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(lambda x:pathlib.Path(x).resolve(),sys.argv[2:]))
    elif sys.argv[1]=="finish":finish(pathlib.Path(sys.argv[2]).resolve())
    else:raise ValueError("mode")
