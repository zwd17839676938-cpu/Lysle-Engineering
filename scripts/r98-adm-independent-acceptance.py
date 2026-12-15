#!/usr/bin/env python3
"""Independent acceptance of actual adm-zip joint runtime evidence, not a new runtime or production clearance."""
import hashlib,json,pathlib,re,stat,sys,zipfile,shutil
A={
"baseline":("16891416764-r98-yaml-three-core-joint-evidence.zip",2406577,"58404018d2a39c8091ba7f82beffd803242beb048247ac27556c235c09e13c4c",237,None),
"component":("16900369566-r98-adm-zip-direct-root-repair.zip",1839760,"2c6553c570d74b73e47b247680f32f285d7d39516d00cbf45b832ffcb7ff7a3d",59,58),
"publisher":("16901897841-r98-repair43-publisher-review.zip",10155680,"d852af1843b16f5f68d07301ed750dc80bf68c99495cd099f6b1c18918b334c8",23,22),
"joint":("16911140929-r98-adm-three-core-joint-evidence.zip",2825560,"3ebd356448fcda6a52300dbfed9825aec6b9320fca607238311ed6b9fda279a6",253,None),
"scanner":("16473215176-r45-public-osv-db.zip",295676808,"149717791ad60f13461dc5c1809e9c641e178719395eff01e3c53aa470e8fe78",5,4),
"db":("16691555607-r68-fresh-advisory-npm-go-evidence.zip",2256128,"d40432285c8576932cba8941122cb29395696fc9f104469790ecbabf8f745572",20,19)}
P="Lysle-Engineering/Lysle-Engineering/"
E=P+"r26-source-evidence/"
Y=E+"r98-yaml-joint/"
J=E+"r98-adm-joint/"
def require(v,msg):
    if not v:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def verify_archive(p,size,digest,count,inner):
    require(p.stat().st_size==size and file_sha(p)==digest,"outer identity "+p.name)
    z=zipfile.ZipFile(p);names=z.namelist()
    require(len(names)==len(set(names))==count and z.testzip() is None,"archive CRC/members")
    for x in z.infolist():
        q=pathlib.PurePosixPath(x.filename)
        require(not q.is_absolute() and ".." not in q.parts and "\\" not in x.filename and not stat.S_ISLNK(x.external_attr>>16),"unsafe ZIP member")
    if inner is not None:
        checked=set()
        for line in z.read("SHA256SUMS").decode().splitlines():
            m=re.fullmatch(r"([a-f0-9]{64}) [ *](.+)",line);require(m is not None,"manifest syntax")
            h,n=m.groups();n=pathlib.PurePosixPath(n).as_posix()
            require(n not in checked and n!="SHA256SUMS" and sha(z.read(n))==h,"inner digest")
            checked.add(n)
        require(len(checked)==inner and checked|{"SHA256SUMS"}==set(names),"manifest coverage")
    return z
def load(z,n):return json.loads(z.read(n))
def graph(z,n):
    r={}
    def walk(v,k=()):
        require(not v.get("invalid") and not v.get("problems"),"native dependency problems")
        for a,b in (v.get("dependencies") or {}).items():
            key=k+(a,);r[key]=b.get("version");walk(b,key)
    walk(load(z,n));return r
def physical(z,n,count):
    obj=load(z,n);require(not obj["gaps"],"physical gaps")
    rows={(r["path"] or "."):(r["name"],r["version"],r["manifest_sha256"]) for r in obj["rows"]}
    require(len(rows)==len(obj["rows"])==count,"physical count")
    return rows
def ids(rows):return {("npm",v[0],v[1]) for v in rows.values()}
def findings(raw):
    seen=set();matches=set()
    for r in raw["results"]:
        for x in r["packages"]:
            p=x["package"];k=(p["ecosystem"],p["name"],p["version"]);seen.add(k)
            matches.update((*k,v["id"]) for v in x.get("vulnerabilities") or [] if not v.get("withdrawn"))
    return seen,matches
def prep(archives,out,work):
    out.mkdir(mode=0o700,parents=True,exist_ok=False);work.mkdir(mode=0o700,parents=True,exist_ok=False)
    z={k:verify_archive(archives/v[0],*v[1:]) for k,v in A.items()}
    b,c,p,j=(z[k] for k in ("baseline","component","publisher","joint"))
    g=graph(b,Y+"candidate-npm.json");gc=graph(c,"adm-candidate-npm.json")
    require(g==graph(b,Y+"restored-npm.json")==graph(c,"repair42-native-npm.json")==graph(j,Y+"candidate-npm.json"),"accepted repair42 graph")
    require(len(g)==len(gc)==2177 and g.keys()==gc.keys() and {k for k in g if g[k]!=gc[k]}=={("adm-zip",)} and g[("adm-zip",)]=="0.5.16" and gc[("adm-zip",)]=="0.6.1","strict target delta")
    for n in (J+"candidate-npm.json",J+"restored-npm.json",E+"r31-anythingllm-installed-npm.json"):
        require(graph(j,n)==gc,"actual joint graph "+n)
    orig=physical(b,Y+"candidate-physical.json",1045)
    require(orig==physical(b,Y+"restored-physical.json",1045)==physical(j,Y+"candidate-physical.json",1045),"accepted repair42 physical manifests")
    actual=physical(j,J+"candidate-physical.json",1045);native=physical(c,"adm-candidate-inventory.json",1042)
    require(orig.keys()==actual.keys() and {k for k in orig if orig[k]!=actual[k]}=={".","node_modules/adm-zip"},"actual target-only manifest delta")
    require(actual==physical(j,J+"restored-physical.json",1045)==physical(j,E+"r79-tar-fs/actual-physical-inventory.json",1045),"restored actual physical manifests")
    require(all(actual[k]==native[k] for k in native if k!=".") and len(actual.keys()-native.keys())==3 and len(ids(actual))==922 and ids(actual)==ids(native),"native and joint scope")
    require(j.read(J+"candidate-npm.json")==j.read(J+"restored-npm.json") and j.read(J+"candidate-physical.json")==j.read(J+"restored-physical.json"),"restored raw bytes")
    root_old=b.read(E+"r83-mcp/original-package.json");root_new=c.read("adm-candidate-package.json")+b"\n"
    x,y=json.loads(root_old),json.loads(root_new);require(x["dependencies"]["adm-zip"]=="^0.5.16","root selector");x["dependencies"]["adm-zip"]="^0.6.1";require(x==y,"only direct declaration")
    require(sha(root_old)==orig["."][2] and sha(root_new)==actual["."][2],"root manifest hashes")
    require(sha(p.read("adm-zip-0.6.1.tgz"))=="8625031e89912267a5a093fc1e322022d5028b73b45c3274781bc1cf74ee4e82","official archive")
    patch=load(j,J+"patch-proof.json");require(patch["publisher_bytes_verified"] and patch["accepted_yaml_retained"] and patch["non_target_bytes_and_metadata_equal"] and patch["old_files"]==19 and patch["new_files"]==20 and patch["non_target_tree"]["entries"]==67907 and patch["non_target_tree"]["sha256"]=="29270ef166470f11e3cd25be26e24c476484140e2dd2012014e506b5bf4ca001","actual non-target image proof")
    require(patch["candidate_lock_sha256"]==sha(c.read("adm-candidate.lock")) and patch["candidate_root_manifest_sha256"]==actual["."][2] and patch["original_root_manifest_sha256"]==orig["."][2],"root and lock hashes")
    require(all(load(j,J+"image-config-proof.json").get(k) is True for k in ("image_config_equal","os_package_inventory_equal","only_expected_root_and_lock_updated")),"image configuration")
    require(j.read(J+"image-id.txt")==j.read(E+"r86-unified/running-image-after-recovery.txt"),"restored image identity")
    require(j.read(J+"restored-frozen.sha256")==j.read(E+"installed-frozen.sha256")==j.read(E+"r44-loaded-merged.sha256"),"restored frozen sources")
    scope=load(c,"adm-scope.json");require(ids(actual)=={tuple(x) for x in scope["merged-intelligence"]},"actual application scope")
    expected={tuple(k) for v in scope.values() for k in v};old={tuple(k) for k in load(b,Y+"findings.json")};new={tuple(k) for k in load(c,"adm-findings.json")}
    prior={tuple(k) for k in load(b,Y+"scan-expected.json")}
    require(len(prior)==2285 and len(expected)==2284 and prior-expected=={("npm","adm-zip","0.5.16")} and not expected-prior and ("npm","yaml","2.8.3") in expected,"global identity delta")
    require(len(old)==169 and len(new)==161 and len(old-new)==8 and all(x[:3]==("npm","adm-zip","0.5.16") for x in old-new) and not new-old,"expected benefit")
    require(findings(load(b,Y+"osv-result.json"))==(prior,old) and findings(load(j,Y+"osv-result.json"))==(prior,old),"accepted YAML scan retained")
    require(expected=={tuple(k) for k in load(j,J+"scan-expected.json")} and new=={tuple(k) for k in load(j,J+"findings.json")},"joint actual scope")
    require(findings(load(j,J+"osv-result.json"))==(expected,new),"actual archived scanner result")
    require(not re.search(r"could not load db|Error during extraction|failed to load",j.read(J+"osv-stderr.txt").decode(),re.I),"archived scan error")
    for n in ("original-import-probe.txt","restored-image-import-probe.txt"):
        raw=j.read(J+n).decode();v=json.loads(raw.splitlines()[-1])
        require("Loaded existing key & salt" in raw and "successfully imported plugin" in raw and "Self-assigning key" not in raw,"native encryption and import output")
        require(v["version"]=="0.6.1" and not v["formal_repair"] and all(v.get(k) is True for k in ("preassigned_ephemeral_encryption","encryption_roundtrip","env_file_unchanged","read_only_root","nonroot_capabilityless","yaml42_retained","actual_imported_plugin_flow","synthetic_loopback_only","import_default_inactive","missing_manifest_denied","archive_removed","plugin_deleted")),"actual business and isolation controls "+n)
    d=P+"anything-llm/docker/"
    history=[load(j,d+n)["history"] for n in ("r10-history-before.json","r10-history-after.json","r15-history-restored.json")]
    require(history[0] and history[0]==history[1]==history[2],"actual chat recovery")
    def ranked(n):return [(x["id"],x["text"]) for x in load(j,d+n)["results"]]
    require(ranked("r20-memory-before.json")==ranked("r20-memory-after.json") and ranked("r20-memory-before.json") and not ranked("r20-memory-deleted.json"),"memory persistence and deletion")
    require(set(x[0] for x in ranked("r20-memory-before.json")).isdisjoint(x[0] for x in ranked("r20-other-workspace.json")),"memory scope")
    a=ranked("r21-ranking-before.json");require(len(a)==2 and a==ranked("r21-ranking-restored.json") and "CEDAR-ORBIT-2047" in a[0][1],"ranking recovery")
    require(ranked("r25-experience-before.json")==ranked("r25-experience-after.json") and len(ranked("r25-experience-before.json"))==2,"experience recovery")
    for n in ("r26-experience-answer-before.json","r26-experience-answer-restored.json"):
        a=load(j,d+n);require(a["type"]=="textResponse" and a["error"] is None and a["textResponse"].strip()=="48373208920" and any("48373208920" in (x.get("text") or x.get("chunk") or "") for x in a["sources"]),"actual source-backed model answer")
    a=load(j,d+"r26-empty-experience-control.json");require(not a["sources"] and "48373208920" not in (a.get("textResponse") or ""),"empty workspace control")
    require(load(j,P+"gitea/r23-governance-before.json")==load(j,P+"gitea/r23-governance-after-denial.json"),"governance denial")
    require(j.read(E+"r34-evolution/input-before.sha256")==j.read(E+"r34-evolution/input-after.sha256"),"evolution immutable input")
    require(b"denied actual seven" in j.read(E+"r34-evolution/cross-uid-result.txt") and b"Both actual MFA project and chat routes denied on OPA outage and recovered" in j.read(E+"r28-chain-result.txt"),"native security evidence")
    a=load(j,E+"r80-lgpl/relinked-app-probe.json");live=load(j,E+"r86-unified/live-relinked-probe.json")
    require(all(a[k]==live[k] for k in ("results","addonFiles","libraryFiles")) and live["maps"] and all("/opt/lysle-lgpl-relink/lib/" in x for x in live["maps"]),"native relink recovery")
    n=load(j,J+"restored-yaml-native.json");require(n["version"]=="2.8.3" and n["actual_langchain_yaml_resolution"] and n["native_assertions"]==7 and n["after_recovery"],"actual restored YAML consumer")
    a=load(j,E+"r86-unified/summary.json");v=load(j,J+"summary.json")
    require(a["original_joint_gates_passed"] and a["same_running_image_after_recovery"] and a["three_signed_runtime_library_hashes_passed"] and v["original_joint_gates_passed"] and v["original_import_probe_passed"] and v["adm_zip_publisher_version"]=="0.6.1" and v["independent_acceptance_required"] and not v["formal_repair"] and not v["production_clearance"] and not v["distribution_clearance"],"original joint gates")
    for k in ("scanner","db"):
        dst=work/k;dst.mkdir()
        for n in z[k].namelist():
            q=dst.joinpath(*pathlib.PurePosixPath(n).parts);q.parent.mkdir(parents=True,exist_ok=True)
            with z[k].open(n) as i,q.open("xb") as f:shutil.copyfileobj(i,f)
    scanner=work/"scanner/osv-scanner";scanner.chmod(0o500)
    require(file_sha(scanner)=="fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8" and file_sha(scanner)==(work/"db/scanner.sha256").read_text().split()[0],"scanner identity")
    (out/"scan-input.json").write_text(json.dumps({"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(expected)]}]}))
    (out/"expected.json").write_text(json.dumps(sorted(expected)));(out/"expected-findings.json").write_text(json.dumps(sorted(new)))
    (out/"evidence-verdict.json").write_text(json.dumps({"originals_verified":6,"zip_members":597,"inner_hashes_where_complete":103,"actual_logical_paths":2177,"actual_physical_roots":1045,"actual_application_identities":922,"non_target_graph_differences":0,"non_target_manifest_differences":0,"actual_restored_graph_and_physical_inventory_equal":True,"actual_image_after_recovery_equal":True,"archived_scan_verified":True,"model_answers_verified":2,"empty_workspace_negative_control_verified":True,"history_memory_ranking_experience_recovery_verified":True,"security_and_evolution_evidence_verified":True,"native_library_recovery_verified":True,"restored_native_yaml_assertions":7,"actual_import_probes_verified":2,"original_encryption_and_read_only_controls_verified":True,"production_clearance":False},indent=2))
    print((out/"evidence-verdict.json").read_text())
def finish(out):
    require(not re.search(r"could not load db|Error during extraction|failed to load",(out/"independent-stderr.txt").read_text(),re.I),"independent scan error")
    seen,new=findings(json.loads((out/"independent-osv.json").read_text()))
    require(seen=={tuple(k) for k in json.loads((out/"expected.json").read_text())} and new=={tuple(k) for k in json.loads((out/"expected-findings.json").read_text())},"independent actual scan mismatch")
    v=json.loads((out/"evidence-verdict.json").read_text())
    require(v["actual_restored_graph_and_physical_inventory_equal"] and v["archived_scan_verified"],"evidence verdict")
    v.update({"independent_same_snapshot_scan_passed":True,"identities_scanned":len(seen),"remaining_matches":len(new),"removed_matches":8,"introduced_matches":0,"component_joint_acceptance_candidate":True,"formal_ledger_promotion_required":True,"full_system_acceptance":False,"distribution_clearance":False})
    (out/"summary.json").write_text(json.dumps(v,indent=2));print(json.dumps(v))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(lambda x:pathlib.Path(x).resolve(),sys.argv[2:]))
    elif sys.argv[1]=="finish":finish(pathlib.Path(sys.argv[2]).resolve())
    else:raise ValueError("mode")
