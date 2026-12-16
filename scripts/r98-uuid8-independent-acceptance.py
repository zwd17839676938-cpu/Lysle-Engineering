#!/usr/bin/env python3
"""Independent repair48: revalidate accepted47 originals, actual UUID deployment,
recovery, frozen replay and fresh offline scanner; never promote the ledger here."""
import pathlib,sys,importlib.util,json,hashlib,base64,tarfile,io,re
spec=importlib.util.spec_from_file_location("prior47",pathlib.Path(__file__).with_name("r98-css-dual-independent-acceptance.py"))
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
m=p.m;R=p.R;E=p.E;C=p.C;X=p.X;K=p.K;U=E+"r98-uuid-joint/"
F="r98-uuid8-frozen-replay/";N="r98-uuid8-native/"
OLD=("npm","uuid","8.3.2");NEW=("npm","uuid","11.1.1")
P={"exceljs","@azure/msal-node","uuid-apikey"}
T={"node_modules/"+n+"/node_modules/uuid" for n in P}
CHANGED=T|{"node_modules/"+n for n in P}
DELTA={("exceljs","uuid"),("mssql","tedious","@azure/identity","@azure/msal-node","uuid"),("uuid-apikey","uuid")}
A={
 "accepted47":("16951223092.zip",356925,"b6e875ee7f00aef0c5752a1a6bf7b2f4ab079c264c5492069f963da6f4599796",34,33),
 "fixture48":("16952848985.zip",5039531,"803056427aede016d8ce29c31a7dac07495d3cc9a9baed1038143b2e7eb694a3",18,17),
 "native48":("17003856930.zip",4143665,"cf7b5fa0aaa7806f364e7e24a52fd6c9cc3087d4d573bd41eb53190852cf4075",120,None),
 "ordinary48":("17004950559.zip",4235109,"81e06e3383db500ea924ac10aaae95d59f827dd0310fc8bbde2a7d851375208c",126,None),
 "explicit48":("17005961174.zip",4663280,"b423ce8fa7f95228f9c809a2a67b5be3b21e74c429b63ff19790a5038be0d4e8",144,None),
 "hardened48":("17006964093.zip",4666700,"2b16d364399c9baf2027f1d4e89f23fd43b82f531eec3d1e690a5dbfc1333a2a",146,None),
 "joint48":("17015474038.zip",7060058,"1914757b937abb097c4402315b336f5b04f609a64b1ce206aa9c666a50a29e61",453,None)}
def load(z,n):return p.p.load(z,n)
def write(q,v):p.p.write(q,v)
def graph(z,n):return p.p.graph(z,n)
def inv(z,n,count):return m.physical(z,n,count)
def coverage(z,prefix,count,exclude=()):p.p.coverage(z,prefix,count,exclude)
def prepare(orig,out,work):
    p.prepare(orig,out,work)
    b=m.verify_archive(orig/p.EXTRA["joint"][0],*p.EXTRA["joint"][1:])
    a,f,n,o,e,h,j=(m.verify_archive(orig/v[0],*v[1:]) for v in A.values())
    for z,pre,num,extra in ((n,"",117,(N+"SHA256SUMS","r98-css-native/SHA256SUMS")),(n,N,19,()),(o,"",123,(N+"SHA256SUMS","r98-css-native/SHA256SUMS")),(e,"",140,(F+"SHA256SUMS",N+"SHA256SUMS","r98-css-native/SHA256SUMS")),(h,"",142,(F+"SHA256SUMS",N+"SHA256SUMS","r98-css-native/SHA256SUMS")),(n,"r98-css-native/",20,()),(o,N,19,()),(o,"r98-css-native/",20,()),(e,F,23,()),(e,N,19,()),(e,"r98-css-native/",20,()),(h,F,25,()),(h,N,19,()),(h,"r98-css-native/",20,()),(j,U,20,()),(j,C,27,()),(j,X,61,()),(j,K,78,())):
        coverage(z,pre,num,extra)
    v=load(a,"summary.json")
    R(v["component_joint_acceptance_candidate"] and v["independent_same_snapshot_scan_passed"] and v["identities_scanned"]==2282 and v["remaining_matches"]==153,"accepted47 independent")
    oi,of=m.findings(load(a,"independent-osv.json"))
    R(oi=={tuple(x) for x in json.loads((out/"expected.json").read_text())} and of=={tuple(x) for x in json.loads((out/"expected-findings.json").read_text())},"revalidated accepted47 scope")
    old=graph(b,C+"restored-npm.json");new=graph(n,N+"candidate-npm.json")
    R(len(old)==len(new)==2177 and old.keys()==new.keys() and {k for k in old if old[k]!=new[k]}==DELTA and all(old[k]=="8.3.2" and new[k]=="11.1.1" for k in DELTA),"three exact UUID edges")
    R(sum(v is None for v in old.values())==159 and {k for k,v in old.items() if v is None}=={k for k,v in new.items() if v is None},"159 empty records")
    before=inv(b,C+"restored-physical.json",1045);after=inv(j,U+"restored-physical.json",1045);native=inv(n,N+"candidate-physical.json",1042)
    R(before.keys()==after.keys() and {k for k in before if before[k]!=after[k]}==CHANGED and len(m.ids(after))==922,"six exact manifest changes")
    R(all(after[k]==native[k] for k in native if k!=".") and {k for k in before if k not in native and k!=""}=={"node_modules/protobufjs/node_modules/@protobufjs/utf8","node_modules/@huggingface/transformers/node_modules/@protobufjs/utf8","node_modules/nice-grpc/node_modules/@protobufjs/utf8"},"three retained joint roots")
    for x in (U+"candidate-npm.json",U+"restored-npm.json",E+"r31-anythingllm-installed-npm.json"):
        R(graph(j,x)==new,"actual joint graph "+x)
    R(inv(j,U+"candidate-physical.json",1045)==after==inv(j,E+"r79-tar-fs/actual-physical-inventory.json",1045),"actual running and restored manifests")
    for x in ("npm.json","physical.json","probe.json"):
        R(j.read(U+"candidate-"+x)==j.read(U+"restored-"+x),"actual recovered byte equality "+x)
    for z in (e,h):
        R(graph(z,F+"candidate-npm.json")==new and inv(z,F+"candidate-physical.json",1042)==native,"actual explicit replay equality")
        v=load(z,F+"summary.json");r=load(z,F+"placement-proof.json")
        R(v["explicit_frozen_placement_reconstruction_verified"] and not v["ordinary_frozen_candidate_reinstall_verified"] and v["actual_offline_lifecycle"] and v["actual_original_server_passed"] and r["unchanged_package_payload_count"]==997 and len(r["exact_installed_payloads"])==44 and len(r["removed_extra"])==28 and r["new_dangling_bin_links"]==0 and r["all_untouched_payloads_equal"],"actual placement")
    q=load(h,F+"placement-proof.json");R(q["ordinary_payload_sources_only"] and q["reference_payloads_unchanged"],"hardened provenance")
    oa=graph(o,F+"candidate-npm.json");ob=inv(o,F+"candidate-physical.json",1028)
    R(len(oa)==2144 and len(new.keys()-oa.keys())==39 and len(oa.keys()-new.keys())==6 and all(oa[k]==new[k] for k in oa.keys()&new.keys()),"ordinary logical failure")
    R(len(native.keys()-ob.keys())==42 and len(ob.keys()-native.keys())==28 and sum(native[k]!=ob[k] for k in native.keys()&ob.keys())==2 and set(native.values())==set(ob.values()),"ordinary physical failure")
    R(h.read(F+"ordinary-candidate-npm.json")==o.read(F+"candidate-npm.json") and h.read(F+"ordinary-candidate-physical.json")==o.read(F+"candidate-physical.json"),"ordinary exact failed evidence")
    np=load(n,N+"patch-proof.json");jp=load(j,U+"patch-proof.json")
    R(np["non_target_tree_equal"] and np["non_target_tree"]["entries"]==67536 and jp["non_target_bytes_and_metadata_equal"] and jp["non_target_tree"]["entries"]==67824 and jp["publisher_bytes_verified"] and jp["original_root_manifest_unchanged"] and jp["target_roots"]==jp["local_parent_manifests"]==3,"actual native and image patch evidence")
    lock=n.read(N+"candidate.lock");R(m.sha(lock)==np["candidate_lock_sha256"]==jp["candidate_lock_sha256"] and lock==h.read(N+"candidate.lock"),"frozen lock bytes")
    for edit in np["parent_edits"]:
        k="node_modules/"+edit["parent"];arc=f.read(edit["local_archive"])
        R(edit["local_adaptation_not_upstream"] and m.sha(arc)==edit["local_sha256"] and "sha512-"+base64.b64encode(hashlib.sha512(arc).digest()).decode()==edit["local_integrity"],"exact local archive")
        with tarfile.open(fileobj=io.BytesIO(arc),mode="r:gz") as t:raw=t.extractfile("package/package.json").read()
        R(m.sha(raw)==after[k][2]==edit["candidate_manifest_sha256"] and before[k][2]==edit["original_manifest_sha256"] and json.loads(raw)["dependencies"]["uuid"]=="11.1.1" and edit["local_integrity"].encode() in lock,"exact adapted manifest and frozen integrity")
    pub=load(f,"publisher-records.json")
    for ver,hashval in (("8.3.2","f630703647a5821c735a542edcf8d26c989724efe9d9912ab6f6836a1e79924a"),("11.1.1","82739fc18cf288807d2314f6f52fe8887c6359751569a8252572f16abb151141")):
        R(m.sha(f.read("uuid-"+ver+".tgz"))==pub["uuid@"+ver]["sha256"]==hashval,"exact target publisher tar")
    for label,version in (("original","8.3.2"),("candidate","11.1.1")):
        v=load(j,U+label+"-probe.json");w=load(n,N+label+"-probe.json")
        R(v["assertions"]==54 and w["assertions"]==51 and v["versions"]==[version]*3 and v["node"]=="v24.24.0","actual full consumer count")
        R({k:x for k,x in v.items() if k not in ("node","assertions")}=={k:x for k,x in w.items() if k not in ("node","assertions")},"all actual functional outputs")
        R(load(h,F+label+"-probe.json")==w and load(f,label+"-probe.json")==w,"native and fixture consumer proof")
    v=load(j,U+"image-config-proof.json")
    R(v["image_config_equal"] and v["os_package_inventory_equal"] and v["only_expected_lock_updated"] and v["actual_consumer_assertions_each"]==54,"actual config and OS proof")
    R(j.read(U+"image-id.txt")==j.read(E+"r86-unified/running-image-after-recovery.txt") and j.read(U+"image-id.txt")!=j.read(C+"image-id.txt"),"actual UUID image not CSS control")
    R(j.read(U+"restored-frozen.sha256")==j.read(E+"installed-frozen.sha256")==j.read(E+"r44-loaded-merged.sha256"),"actual frozen source bytes")
    prev=j.read(U+"before-installed-frozen.sha256");R(prev.count(np["original_lock_sha256"].encode()+b"  yarn.lock")==1 and prev.replace(np["original_lock_sha256"].encode()+b"  yarn.lock",np["candidate_lock_sha256"].encode()+b"  yarn.lock")==j.read(U+"restored-frozen.sha256"),"only expected lock changed")
    for label in ("red","ren"):
        for stage in ("deployed","restored"):
            for name in ("actual-npm.json","actual-physical.json","candidate-probe.json","verdict.json","binding.json"):
                q=X+label+"/"+stage+"-"+name
                R(j.read(q)==b.read(q),"actual dual deployment unchanged "+q)
    for name in ("anythingllm-actual-dpkg.tsv","llama-actual-dpkg.tsv","envoy-actual-dpkg.tsv","summary.json"):
        R(j.read(E+"r51-os-combined/"+name)==b.read(E+"r51-os-combined/"+name),"actual signed OS inventory")
    for name in ("restored-npm.json","restored-physical.json","restored-probe.json","restored-osv-result.json"):
        R(j.read(C+name)==b.read(C+name),"separate CSS control retained")
    s=p.p.scope(j,X+"scope.json");R(s==p.p.scope(b,X+"scope.json") and set().union(*s.values())==oi and m.ids(before)==s["merged-intelligence"],"actual CSS control scope")
    s["merged-intelligence"]=m.ids(after);R(s==p.p.scope(h,F+"scope.json"),"actual recovered six scopes")
    ni=set().union(*s.values());R(len(ni)==2282 and oi-ni=={OLD} and ni-oi=={NEW},"exact identity delta")
    ids,fs=m.findings(load(j,U+"osv-result.json"))
    R(ids==ni and len(fs)==152 and of-fs=={(*OLD,"GHSA-w5hq-g745-h8pq")} and not fs-of,"exact actual recovered scanner delta")
    for z,pre in ((n,N),(e,F),(h,F)):R(m.findings(load(z,pre+"osv-result.json"))==(ids,fs),"actual native and replay scanner equality")
    for name in (E+"r34-evolution/native-extract.log",X+"restored-evolution.log"):
        txt=j.read(name).decode();R(re.search(r"NoNewPrivs:\s+1",txt),"actual protected extraction")
        records=[json.loads(l) for l in txt.splitlines() if l.startswith("{") and '"msg":"Dependency extraction complete"' in l]
        R(len(records)==1 and records[0]["stats"]["total"]=={"fileCount":7,"depCount":65},"actual evolution 7/65")
    R(j.read(E+"r34-evolution/input-before.sha256")==j.read(E+"r34-evolution/input-after.sha256")==j.read(X+"restored-evolution-input.sha256"),"protected evolution input")
    R(b"denied actual seven" in j.read(E+"r34-evolution/cross-uid-result.txt") and b"Both actual MFA project and chat routes denied on OPA outage and recovered" in j.read(E+"r28-chain-result.txt"),"actual security isolation and recovery")
    d=m.P+"anything-llm/docker/"
    hh=[load(j,d+x)["history"] for x in ("r10-history-before.json","r10-history-after.json","r15-history-restored.json")]
    R(hh[0] and hh[0]==hh[1]==hh[2],"actual chat recovery")
    def ranked(x):return [(a["id"],a["text"]) for a in load(j,d+x)["results"]]
    R(ranked("r20-memory-before.json") and ranked("r20-memory-before.json")==ranked("r20-memory-after.json") and not ranked("r20-memory-deleted.json"),"actual memory recovery")
    R(set(x[0] for x in ranked("r20-memory-before.json")).isdisjoint(x[0] for x in ranked("r20-other-workspace.json")),"memory isolation")
    v=ranked("r21-ranking-before.json");R(len(v)==2 and v==ranked("r21-ranking-restored.json") and "CEDAR-ORBIT-2047" in v[0][1],"ranking")
    R(ranked("r25-experience-before.json")==ranked("r25-experience-after.json") and len(ranked("r25-experience-before.json"))==2,"experience recovery")
    for name in ("r26-experience-answer-before.json","r26-experience-answer-restored.json"):
        v=load(j,d+name);R(v["type"]=="textResponse" and v["error"] is None and v["textResponse"].strip()=="48373208920" and any("48373208920" in (x.get("text") or x.get("chunk") or "") for x in v["sources"]),"source-backed answer")
    R(load(j,m.P+"gitea/r23-governance-before.json")==load(j,m.P+"gitea/r23-governance-after-denial.json"),"governance")
    for name,ver in (("import","0.6.1"),("filesystem","8.0.4")):
        v=json.loads(j.read(C+"restored-image-"+name+"-probe.txt").decode().splitlines()[-1])
        R(v.pop("formal_repair") is False and v.pop("version")==ver and v and all(x is True for x in v.values()),"actual restored legacy consumer")
    v=load(j,U+"summary.json")
    R(all(v[k] for k in ("original_joint_gates_passed","actual_uuid_candidate_used_for_joint_runtime_and_recovery","actual_post_recovery_full_scan","actual_dual_node_red_running_after_recovery","actual_protected_renovate_extraction_after_recovery","explicit_frozen_placement_reconstruction_verified","independent_acceptance_required")) and v["actual_restored_uuid_consumer_assertions"]==54 and v["same_snapshot_matches"]==152 and not any(v[k] for k in ("ordinary_yarn_only_gate_passed","formal_repair","production_clearance","distribution_clearance")),"actual recovered joint verdict")
    prior=json.loads((out/"evidence-verdict.json").read_text());write(out/"accepted47-evidence-verdict.json",prior)
    write(out/"expected.json",sorted(ni));write(out/"expected-findings.json",sorted(fs));write(out/"removed.json",sorted(of-fs))
    write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":a,"name":b,"version":c}} for a,b,c in sorted(ni)]}]})
    prior.update({"originals_verified":len(p.p.A)+len(p.EXTRA)+len(A),"zip_members":sum(x[3] for x in p.p.A.values())+sum(x[3] for x in p.EXTRA.values())+sum(x[3] for x in A.values()),"actual_uuid_joint_recovery_verified":True,"actual_uuid_consumer_assertions_each":54,"actual_uuid_restored_assertions":54,"actual_uuid_joint_physical_roots":1045,"actual_uuid_native_physical_roots":1042,"actual_uuid_logical_paths":2177,"actual_uuid_identities":922,"actual_uuid_empty_records":159,"actual_uuid_manifest_changes":6,"actual_uuid_logical_changes":3,"actual_uuid_non_target_tree_entries":67824,"ordinary_yarn_strict_gate_passed":False,"hardened_explicit_placement_verified":True,"removed_identity_count":1,"introduced_identity_count":1})
    write(out/"evidence-verdict.json",prior);print(json.dumps(prior))
def finish(out):
    R(not re.search(r"could not load db|Error during extraction|failed to load",(out/"independent-stderr.txt").read_text(),re.I),"independent scanner errors")
    ids,fs=m.findings(json.loads((out/"independent-osv.json").read_text()))
    R(ids=={tuple(x) for x in json.loads((out/"expected.json").read_text())} and fs=={tuple(x) for x in json.loads((out/"expected-findings.json").read_text())} and len(ids)==2282 and len(fs)==152,"actual fresh independent scan")
    v=json.loads((out/"evidence-verdict.json").read_text());R(v["actual_uuid_joint_recovery_verified"],"actual joint evidence")
    v.update({"independent_same_snapshot_scan_passed":True,"identities_scanned":len(ids),"remaining_matches":len(fs),"removed_matches":1,"introduced_matches":0,"component_joint_acceptance_candidate":True,"formal_ledger_promotion_required":True})
    write(out/"summary.json",v);print(json.dumps(v))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare(*map(lambda x:pathlib.Path(x).resolve(),sys.argv[2:]))
    elif sys.argv[1]=="finish":finish(pathlib.Path(sys.argv[2]).resolve())
    else:raise ValueError("mode")
