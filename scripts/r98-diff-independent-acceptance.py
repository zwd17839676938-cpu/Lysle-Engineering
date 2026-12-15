#!/usr/bin/env python3
"""Independent evidence checks for repair44, retaining prior acceptance requirements."""
import importlib.util
import pathlib, json, sys, shutil, re
spec=importlib.util.spec_from_file_location("prior",pathlib.Path(__file__).with_name("r98-adm-independent-acceptance.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
R=m.require
E=m.E
B=E+"r98-adm-joint/"
J=E+"r98-diff-joint/"
A={
 "baseline":("16911140929-r98-adm-three-core-joint-evidence.zip",2825560,"3ebd356448fcda6a52300dbfed9825aec6b9320fca607238311ed6b9fda279a6",253,None),
 "native":("16910953457-r98-diff-direct-root-repair.zip",2758837,"b3a804a8504fd3b9b75be70aec7c77823d9dc8692b9895298f085b5ef0c5300a",79,78),
 "prior":("16909836672-r98-adm-independent-acceptance.zip",342463,"5083daefbd9f7312d91f0b51bf3fc6c1c98a2d45a8fe9968ebba5cb6c4432041",18,17),
 "joint":("16913168782-r98-diff-three-core-joint-evidence.zip",3243604,"a18fc9955f3b2ae08172a7297686de6a11ec04ee26be86cd0984cd3162cbf1a5",269,None),
 "scanner":m.A["scanner"],"db":m.A["db"]}
def prep(archives,out,work):
    out.mkdir(mode=0o700);work.mkdir(mode=0o700)
    z={k:m.verify_archive(archives/v[0],*v[1:]) for k,v in A.items()}
    b,c,p,j=(z[k] for k in ("baseline","native","prior","joint"))
    g=m.graph(b,B+"candidate-npm.json");n=m.graph(c,"diff-candidate-npm.json")
    R(g==m.graph(b,B+"restored-npm.json")==m.graph(c,"repair43-native-npm.json")==m.graph(j,B+"candidate-npm.json"),"accepted baseline graph")
    R(len(g)==len(n)==2177 and g.keys()==n.keys() and {k for k in g if g[k]!=n[k]}=={("diff",)} and g[("diff",)]=="7.0.0" and n[("diff",)]=="8.0.4","only target graph delta")
    R(all(m.graph(j,k)==n for k in (J+"candidate-npm.json",J+"restored-npm.json",E+"r31-anythingllm-installed-npm.json")),"actual runtime graph")
    old=m.physical(b,B+"candidate-physical.json",1045);new=m.physical(j,J+"candidate-physical.json",1045);native=m.physical(c,"diff-candidate-inventory.json",1042)
    R(old==m.physical(b,B+"restored-physical.json",1045)==m.physical(j,B+"candidate-physical.json",1045),"accepted physical layout")
    R(old.keys()==new.keys() and {k for k in old if old[k]!=new[k]}=={".","node_modules/diff"},"only expected manifest changes")
    R(new==m.physical(j,J+"restored-physical.json",1045)==m.physical(j,E+"r79-tar-fs/actual-physical-inventory.json",1045),"actual restored physical layout")
    R(all(new[k]==native[k] for k in native if k!=".") and len(new.keys()-native.keys())==3 and m.ids(new)==m.ids(native) and len(m.ids(new))==922,"native scope")
    for n1,n2 in (("candidate-npm.json","restored-npm.json"),("candidate-physical.json","restored-physical.json")):
        R(j.read(J+n1)==j.read(J+n2),"restored raw bytes")
    r0=c.read("adm-candidate-package.json")+b"\n";r1=c.read("diff-candidate-package.json")+b"\n"
    x,y=json.loads(r0),json.loads(r1);R(x["dependencies"]["diff"]=="7.0.0","old declaration");x["dependencies"]["diff"]="8.0.4";R(x==y,"only direct declaration")
    R(m.sha(r0)==old["."][2] and m.sha(r1)==new["."][2],"root digest")
    R(m.sha(c.read("diff-publisher/diff-8.0.4.tgz"))=="ef51327ad58243cf533326219f5ebaa5029280bd0fafcc11f7c23156639593d6","publisher")
    v=m.load(j,J+"patch-proof.json")
    R(all(v[k] for k in ("publisher_bytes_verified","non_target_bytes_and_metadata_equal","accepted_yaml_retained","accepted_adm_zip_retained")) and v["old_files"]==31 and v["new_files"]==136 and v["non_target_tree"]=={"entries":67893,"sha256":"f02cca8b01535a55e7063659c50b0fc1c52e6895a716943f42be9b6986c58b16"},"patch proof")
    R(v["candidate_lock_sha256"]==m.sha(c.read("diff-candidate.lock")) and v["original_root_manifest_sha256"]==old["."][2] and v["candidate_root_manifest_sha256"]==new["."][2],"lock and root")
    R(all(m.load(j,J+"image-config-proof.json").values()),"image configuration")
    R(j.read(J+"image-id.txt")==j.read(E+"r86-unified/running-image-after-recovery.txt"),"image recovery")
    R(j.read(J+"restored-frozen.sha256")==j.read(E+"installed-frozen.sha256")==j.read(E+"r44-loaded-merged.sha256"),"frozen recovery")
    scope=m.load(c,"diff-scope.json");R(m.ids(new)=={tuple(x) for x in scope["merged-intelligence"]},"actual inventory")
    expected={tuple(x) for v in scope.values() for x in v}
    prior,oldf=m.findings(m.load(b,B+"osv-result.json"));actual,newf=m.findings(m.load(j,J+"osv-result.json"))
    R((prior,oldf)==m.findings(m.load(j,B+"osv-result.json")),"retained baseline scan")
    R(len(prior)==2284 and len(actual)==2283 and prior-actual=={("npm","diff","7.0.0")} and not actual-prior and actual==expected,"identity delta")
    R(len(oldf)==161 and len(newf)==160 and oldf-newf=={("npm","diff","7.0.0","GHSA-73rr-hh4g-fpgx")} and not newf-oldf,"finding delta")
    R(newf=={tuple(x) for x in m.load(c,"diff-findings.json")}=={tuple(x) for x in m.load(j,J+"findings.json")},"actual findings")
    R(expected=={tuple(x) for x in m.load(j,J+"scan-expected.json")} and (expected,newf)==m.findings(m.load(c,"diff-osv-result.json")),"actual native and joint scan scope")
    R(not re.search(r"could not load db|Error during extraction|failed to load",j.read(J+"osv-stderr.txt").decode(),re.I),"archived scanner error")
    R({tuple(x) for x in m.load(p,"expected.json")}==prior and {tuple(x) for x in m.load(p,"expected-findings.json")}==oldf and m.load(p,"summary.json")["independent_same_snapshot_scan_passed"],"prior independent acceptance")
    for name in ("original-filesystem-probe.txt","restored-image-filesystem-probe.txt","original-import-probe.txt","restored-image-import-probe.txt"):
        v=json.loads(j.read(J+name).decode().splitlines()[-1])
        R(v.pop("formal_repair") is False,"not pre-promoted")
        R(v.pop("version")==("8.0.4" if "filesystem" in name else "0.6.1"),"native version")
        keys=("actual_filesystem_consumer dry_run_unchanged unified_diff_roundtrip actual_edit_crlf_preserved missing_edit_denied outside_path_denied outside_symlink_denied outside_fixture_unchanged temporary_files_cleaned read_only_root nonroot_capabilityless env_file_unchanged yaml42_retained adm43_retained" if "filesystem" in name else "preassigned_ephemeral_encryption encryption_roundtrip env_file_unchanged read_only_root nonroot_capabilityless yaml42_retained actual_imported_plugin_flow synthetic_loopback_only import_default_inactive missing_manifest_denied archive_removed plugin_deleted").split()
        R(set(v)==set(keys) and all(x is True for x in v.values()),"original consumer evidence "+name)
    d=m.P+"anything-llm/docker/"
    history=[m.load(j,d+n)["history"] for n in ("r10-history-before.json","r10-history-after.json","r15-history-restored.json")]
    R(history[0] and history[0]==history[1]==history[2],"chat recovery")
    def ranked(n):return [(x["id"],x["text"]) for x in m.load(j,d+n)["results"]]
    R(ranked("r20-memory-before.json")==ranked("r20-memory-after.json") and ranked("r20-memory-before.json") and not ranked("r20-memory-deleted.json"),"memory recovery")
    R(set(x[0] for x in ranked("r20-memory-before.json")).isdisjoint(x[0] for x in ranked("r20-other-workspace.json")),"memory scope")
    a=ranked("r21-ranking-before.json");R(len(a)==2 and a==ranked("r21-ranking-restored.json") and "CEDAR-ORBIT-2047" in a[0][1],"ranking")
    R(ranked("r25-experience-before.json")==ranked("r25-experience-after.json") and len(ranked("r25-experience-before.json"))==2,"experience")
    for n in ("r26-experience-answer-before.json","r26-experience-answer-restored.json"):
        a=m.load(j,d+n);R(a["type"]=="textResponse" and a["error"] is None and a["textResponse"].strip()=="48373208920" and any("48373208920" in (x.get("text") or x.get("chunk") or "") for x in a["sources"]),"source-backed answer")
    a=m.load(j,d+"r26-empty-experience-control.json");R(not a["sources"] and "48373208920" not in (a.get("textResponse") or ""),"empty control")
    R(m.load(j,m.P+"gitea/r23-governance-before.json")==m.load(j,m.P+"gitea/r23-governance-after-denial.json"),"governance")
    R(j.read(E+"r34-evolution/input-before.sha256")==j.read(E+"r34-evolution/input-after.sha256"),"evolution")
    R(b"denied actual seven" in j.read(E+"r34-evolution/cross-uid-result.txt") and b"Both actual MFA project and chat routes denied on OPA outage and recovered" in j.read(E+"r28-chain-result.txt"),"security")
    a=m.load(j,E+"r80-lgpl/relinked-app-probe.json");live=m.load(j,E+"r86-unified/live-relinked-probe.json")
    R(all(a[k]==live[k] for k in ("results","addonFiles","libraryFiles")) and live["maps"] and all("/opt/lysle-lgpl-relink/lib/" in x for x in live["maps"]),"native relink")
    R(m.load(j,J+"restored-yaml-native.json")=={"version":"2.8.3","actual_langchain_yaml_resolution":True,"native_assertions":7,"after_recovery":True},"restored YAML")
    a=m.load(j,E+"r86-unified/summary.json");v=m.load(j,J+"summary.json")
    R(a["original_joint_gates_passed"] and a["same_running_image_after_recovery"] and a["three_signed_runtime_library_hashes_passed"] and all(v[k] for k in ("original_joint_gates_passed","original_import_probe_passed","original_filesystem_probe_passed","same_image_after_recovery","independent_acceptance_required")) and not any(v[k] for k in ("formal_repair","production_clearance","distribution_clearance")),"original joint gates")
    for k in ("scanner","db"):
        dst=work/k;dst.mkdir()
        for n in z[k].namelist():
            q=dst.joinpath(*pathlib.PurePosixPath(n).parts);q.parent.mkdir(parents=True,exist_ok=True)
            with z[k].open(n) as i,q.open("xb") as f:shutil.copyfileobj(i,f)
    scanner=work/"scanner/osv-scanner";scanner.chmod(0o500)
    R(m.file_sha(scanner)=="fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8" and m.file_sha(scanner)==(work/"db/scanner.sha256").read_text().split()[0],"scanner identity")
    (out/"scan-input.json").write_text(json.dumps({"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(expected)]}]}))
    (out/"expected.json").write_text(json.dumps(sorted(expected)));(out/"expected-findings.json").write_text(json.dumps(sorted(newf)))
    (out/"evidence-verdict.json").write_text(json.dumps({"originals_verified":6,"zip_members":644,"inner_hashes_where_complete":118,"actual_logical_paths":2177,"actual_physical_roots":1045,"actual_application_identities":922,"non_target_graph_differences":0,"non_target_manifest_differences":0,"actual_restored_graph_and_physical_inventory_equal":True,"actual_image_after_recovery_equal":True,"archived_scan_verified":True,"model_answers_verified":2,"empty_workspace_negative_control_verified":True,"history_memory_ranking_experience_recovery_verified":True,"security_and_evolution_evidence_verified":True,"native_library_recovery_verified":True,"restored_native_yaml_assertions":7,"actual_import_probes_verified":2,"actual_filesystem_probes_verified":2,"production_clearance":False},indent=2))
    print((out/"evidence-verdict.json").read_text())
def finish(out):
    R(not re.search(r"could not load db|Error during extraction|failed to load",(out/"independent-stderr.txt").read_text(),re.I),"independent scanner error")
    seen,new=m.findings(json.loads((out/"independent-osv.json").read_text()))
    R(seen=={tuple(x) for x in json.loads((out/"expected.json").read_text())} and new=={tuple(x) for x in json.loads((out/"expected-findings.json").read_text())},"independent actual scan mismatch")
    R(len(seen)==2283 and len(new)==160,"actual result")
    v=json.loads((out/"evidence-verdict.json").read_text())
    R(v["actual_restored_graph_and_physical_inventory_equal"] and v["archived_scan_verified"],"evidence verdict")
    v.update({"independent_same_snapshot_scan_passed":True,"identities_scanned":len(seen),"remaining_matches":len(new),"removed_matches":1,"introduced_matches":0,"component_joint_acceptance_candidate":True,"formal_ledger_promotion_required":True,"full_system_acceptance":False,"distribution_clearance":False})
    (out/"summary.json").write_text(json.dumps(v,indent=2));print(json.dumps(v))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(lambda x:pathlib.Path(x).resolve(),sys.argv[2:]))
    elif sys.argv[1]=="finish":finish(pathlib.Path(sys.argv[2]).resolve())
    else:raise ValueError("mode")
