#!/usr/bin/env python3
"""Independent repair49 acceptance; revalidate all accepted48 originals,
actual UUID49 installed and recovered scope, and freshly rescan offline."""
import pathlib,sys,importlib.util,json,hashlib,base64,tarfile,io,re,posixpath
spec=importlib.util.spec_from_file_location("prior48",pathlib.Path(__file__).with_name("r98-uuid8-independent-acceptance.py"))
p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
m=p.m;R=p.R;E=p.E;C=p.C;X=p.X;K=p.K;U=E+"r98-uuid9-joint/";V=p.U
F="r98-uuid9-frozen-replay/";N="r98-uuid9-native/"
OLD=("npm","uuid","9.0.1")
P={"@langchain/community","@langchain/core","langchain","langsmith","weaviate-client"}
T={"node_modules/"+n+"/node_modules/uuid" for n in ("exceljs","@azure/msal-node","uuid-apikey")}
CHANGED={".","node_modules/uuid",*("node_modules/"+n for n in P)}
DELTA={("@langchain/community","langsmith","uuid"),("@langchain/community","uuid"),("@langchain/core","uuid"),("langchain","uuid"),("uuid",),("weaviate-client","uuid")}
A={
 "accepted48":("17021816739.zip",383638,"f58b2675c79d57c8154cef40feaf3643058a9ec5073d537286d8f592e733404c",51,50),
 "residual49":("17024112777.zip",471668,"b5983284bb00f53c1eaf61cecb496880457382357d864f66e58651053a83fda1",14,13),
 "publisher49":("17026456160.zip",5260528,"4b61073e6c7b78ee76b46e45689411bcc770450ec891d9d203ee35951a3a1ebe",32,31),
 "ordinary49":("17024838863.zip",5408591,"cea4abdb39ddee4dd7a9c2c61d588d2fa63b8df63cd2098dd22c14d701b399f6",178,None),
 "explicit49":("17028091132.zip",5930424,"137649538d4d6fa2ac9e0f4361716c7a7ff36395eca9858024832d56ff3cfa47",203,None),
 "joint49":("17033781953.zip",7935784,"3a7eda67fbe37237af325d312b9b307b44498fa8fea73a812e934131b5580cdb",480,None)}
load=p.load;write=p.write;graph=p.graph;inv=p.inv;coverage=p.coverage
def prepare(orig,out,work):
    p.prepare(orig,out,work)
    b=m.verify_archive(orig/p.A["joint48"][0],*p.A["joint48"][1:])
    a,r,f,o,h,j=(m.verify_archive(orig/v[0],*v[1:]) for v in A.values())
    sub=("r98-css-native/","r98-uuid8-native/","r98-uuid8-frozen-replay/",N)
    for z,pre,num,extra in ((o,"",173,tuple(x+"SHA256SUMS" for x in sub)),(h,"",197,tuple(x+"SHA256SUMS" for x in (*sub,F))),*( (z,pre,count,()) for z in (o,h) for pre,count in zip(sub,(20,19,25,23)) ),(h,F,32,()),(j,U,37,()),(j,C,27,()),(j,X,61,()),(j,K,78,()),(j,E+"r80-lgpl/runtime-closure/",10,())):
        coverage(z,pre,num,extra)
    v=load(a,"summary.json")
    R(v["component_joint_acceptance_candidate"] and v["independent_same_snapshot_scan_passed"] and v["identities_scanned"]==2282 and v["remaining_matches"]==152,"accepted48 independent")
    oi,of=m.findings(load(a,"independent-osv.json"))
    R(oi=={tuple(x) for x in json.loads((out/"expected.json").read_text())} and of=={tuple(x) for x in json.loads((out/"expected-findings.json").read_text())},"revalidated accepted48 scope")
    old=graph(b,V+"restored-npm.json");new=graph(o,N+"candidate-npm.json")
    R(len(old)==len(new)==2177 and old.keys()==new.keys() and {k for k in old if old[k]!=new[k]}==DELTA and all(old[k]=="9.0.1" and new[k]=="11.1.1" for k in DELTA),"six exact UUID edges")
    R(sum(v is None for v in old.values())==159 and {k for k,v in old.items() if v is None}=={k for k,v in new.items() if v is None},"159 empty records")
    before=inv(b,V+"restored-physical.json",1045);after=inv(j,U+"restored-physical.json",1045);native=inv(o,N+"candidate-physical.json",1042)
    R(before.keys()==after.keys() and {k for k in before if before[k]!=after[k]}==CHANGED and len(m.ids(after))==len(m.ids(native))==921,"seven exact manifest changes")
    R(all(after[k]==native[k] for k in native if k!=".") and set(after)-set(native)=={"node_modules/protobufjs/node_modules/@protobufjs/utf8","node_modules/@huggingface/transformers/node_modules/@protobufjs/utf8","node_modules/nice-grpc/node_modules/@protobufjs/utf8"} and all(before[k]==after[k] for k in T),"three retained joint UTF8 and three nested UUID roots")
    for x in (U+"candidate-npm.json",U+"restored-npm.json",E+"r31-anythingllm-installed-npm.json"):
        R(graph(j,x)==new,"actual joint graph "+x)
    R(inv(j,U+"candidate-physical.json",1045)==after==inv(j,E+"r79-tar-fs/actual-physical-inventory.json",1045),"actual running and restored manifests")
    for x in ("npm.json","physical.json","probe.json","uuid8-probe.json"):
        R(j.read(U+"candidate-"+x)==j.read(U+"restored-"+x),"actual recovered byte equality "+x)
    for x in ("npm.json","physical.json"):
        R(j.read(U+"control-"+x)==j.read(U+"retained48-"+x)==b.read(V+"restored-"+x),"separate measured UUID48 control")
    R(graph(h,F+"candidate-npm.json")==new and inv(h,F+"candidate-physical.json",1042)==native and h.read(F+"candidate-physical.json")==o.read(N+"candidate-physical.json"),"actual explicit replay equality")
    v=load(h,F+"summary.json");q=load(h,F+"placement-proof.json")
    R(v["explicit_frozen_placement_reconstruction_verified"] and not v["ordinary_frozen_candidate_reinstall_verified"] and v["actual_offline_lifecycle"] and v["actual_original_server_passed"] and q["ordinary_payload_sources_only"] and q["reference_payloads_unchanged"] and q["all_untouched_payloads_equal"] and q["physical_inventory_equal"] and q["unchanged_package_payload_count"]==994 and len(q["exact_installed_payloads"])==47 and len(q["removed_extra"])==28 and q["uuid_cli_links_verified"]==9 and len(q["uuid_cli_link_repairs"])==3 and q["new_dangling_bin_links"]==0,"actual exact placement and link proof")
    oa=graph(o,F+"candidate-npm.json");ob=inv(o,F+"candidate-physical.json",1025)
    R(len(oa)==2144 and len(new.keys()-oa.keys())==39 and len(oa.keys()-new.keys())==6 and all(oa[k]==new[k] for k in oa.keys()&new.keys()),"ordinary logical failure")
    missing=native.keys()-ob.keys();extra=ob.keys()-native.keys();changed={k for k in native.keys()&ob.keys() if native[k]!=ob[k]}
    R(len(missing)==45 and len(extra)==28 and len(changed)==2 and T<=missing and set(native.values())==set(ob.values()) and len(set(native.values()))==921,"ordinary physical failure")
    R({x["destination"] for x in q["exact_installed_payloads"]}==missing|changed and set(q["removed_extra"])==extra,"exact actual placed paths")
    R(all(x["source"] in ob and ob[x["source"]]==native[x["destination"]] for x in q["exact_installed_payloads"]),"fresh ordinary payload identities")
    for x in ("candidate-npm.json","candidate-physical.json","physical-delta.json","logical-delta.json","ordinary-verdict.json"):
        R(h.read(F+"ordinary-"+x)==o.read(F+x),"ordinary exact failed evidence "+x)
    np=load(o,N+"patch-proof.json");jp=load(j,U+"patch-proof.json")
    R(np["non_target_tree_equal"] and np["non_target_tree"]["entries"]==68036 and jp["non_target_bytes_and_metadata_equal"] and jp["non_target_tree"]["entries"]==68330 and jp["publisher_bytes_verified"] and jp["only_root_uuid_selector_changed"] and jp["target_roots"]==1 and jp["local_parent_manifests"]==5 and jp["retained_nested_uuid_roots"]==3 and jp["verified_uuid_cli_links"]==9,"actual native and image patch evidence")
    lock=o.read(N+"candidate.lock");R(m.sha(lock)==np["candidate_lock_sha256"]==jp["candidate_lock_sha256"] and lock==h.read(N+"candidate.lock")==f.read("candidate.lock"),"frozen lock bytes")
    for edit in np["parent_edits"]:
        k="node_modules/"+edit["parent"];arc=f.read(edit["local_archive"])
        R(edit["local_adaptation_not_upstream"] and m.sha(arc)==edit["local_sha256"] and "sha512-"+base64.b64encode(hashlib.sha512(arc).digest()).decode()==edit["local_integrity"],"exact local archive")
        with tarfile.open(fileobj=io.BytesIO(arc),mode="r:gz") as t:raw=t.extractfile("package/package.json").read()
        R(m.sha(raw)==after[k][2]==edit["candidate_manifest_sha256"] and before[k][2]==edit["original_manifest_sha256"] and json.loads(raw)["dependencies"]["uuid"]=="11.1.1" and edit["local_integrity"].encode() in lock,"exact adapted manifest and frozen integrity")
    pub=load(f,"publisher-records.json")
    for ver,hashval in (("9.0.1","9fa6f415a7d9f7f8ea48e45beeb567686261da85cd395901c54c3515589e3f7e"),("11.1.1","82739fc18cf288807d2314f6f52fe8887c6359751569a8252572f16abb151141")):
        R(m.sha(f.read("publisher/uuid-"+ver+".tgz"))==pub["uuid@"+ver]["sha256"]==hashval,"exact target publisher tar")
    for label,version in (("original","9.0.1"),("candidate","11.1.1")):
        v=load(j,U+label+"-probe.json");w=load(o,N+label+"-probe.json")
        R(v["assertions"]==w["assertions"]==149 and v["version"]==version and v["node"]=="v24.24.0" and v["actual_five_parent_modules_executed"] and not v["external_chroma_service_tested"],"actual complete root consumer")
        R({k:x for k,x in v.items() if k!="node"}=={k:x for k,x in w.items() if k!="node"} and h.read(F+label+"-probe.json")==o.read(N+label+"-probe.json"),"actual functional outputs")
        nested=load(j,U+label+"-uuid8-probe.json");oldnested=load(o,N+label+"-uuid8-probe.json")
        R(nested["assertions"]==54 and oldnested["assertions"]==51 and nested["versions"]==["11.1.1"]*3 and nested==load(b,V+"candidate-probe.json") and {k:x for k,x in nested.items() if k not in ("node","assertions")}=={k:x for k,x in oldnested.items() if k not in ("node","assertions")} and h.read(F+label+"-uuid8-probe.json")==o.read(N+label+"-uuid8-probe.json"),"retained actual nested consumers")
    v=load(j,U+"image-config-proof.json")
    R(v["image_config_equal"] and v["os_package_inventory_equal"] and v["only_expected_root_and_lock_updated"] and v["actual_consumer_assertions_each"]==149 and v["retained_nested_assertions_each"]==54,"actual config and OS proof")
    R(j.read(U+"image-id.txt")==j.read(E+"r86-unified/running-image-after-recovery.txt") and j.read(U+"image-id.txt")!=j.read(V+"image-id.txt") and j.read(U+"image-id.txt")!=j.read(C+"image-id.txt"),"actual UUID49 image not control")
    R(j.read(U+"restored-frozen.sha256")==j.read(E+"installed-frozen.sha256")==j.read(E+"r44-loaded-merged.sha256"),"actual frozen source bytes")
    rootold=j.read(U+"original-joint-package.json");rootnew=j.read(U+"candidate-joint-package.json")
    ro=json.loads(rootold);rn=json.loads(rootnew);R(ro["dependencies"]["uuid"]=="^9.0.0" and rn["dependencies"]["uuid"]=="11.1.1","root selector")
    ro["dependencies"]["uuid"]="11.1.1";R(ro==rn and m.sha(rootold)==before["."][2] and m.sha(rootnew)==after["."][2] and jp["original_root_manifest_sha256"]==before["."][2] and jp["candidate_root_manifest_sha256"]==after["."][2],"exact root manifest delta")
    prev=j.read(U+"before-installed-frozen.sha256")
    for oldhash,newhash,n in ((m.sha(rootold),m.sha(rootnew),"package.json"),(np["original_lock_sha256"],np["candidate_lock_sha256"],"yarn.lock")):
        R(prev.count((oldhash+"  "+n).encode())==1,"one exact frozen input "+n)
        prev=prev.replace((oldhash+"  "+n).encode(),(newhash+"  "+n).encode())
    R(prev==j.read(U+"restored-frozen.sha256"),"only expected frozen inputs changed")
    for label in ("red","ren"):
        for stage in ("deployed","restored"):
            for name in ("actual-npm.json","actual-physical.json","candidate-probe.json","verdict.json","binding.json"):
                q=X+label+"/"+stage+"-"+name
                R(j.read(q)==b.read(q),"actual dual deployment unchanged "+q)
    for name in ("anythingllm-actual-dpkg.tsv","llama-actual-dpkg.tsv","envoy-actual-dpkg.tsv","summary.json"):
        R(j.read(E+"r51-os-combined/"+name)==b.read(E+"r51-os-combined/"+name),"actual signed OS inventory")
    for name in ("restored-npm.json","restored-physical.json","restored-probe.json","restored-osv-result.json"):
        R(j.read(C+name)==b.read(C+name),"separate CSS control retained")
    s=p.p.p.scope(j,U+"actual-retained48-scope.json")
    R(s==p.p.p.scope(f,"control-scope.json") and set().union(*s.values())==oi and m.ids(before)==s["merged-intelligence"],"actual retained48 scope")
    base=p.p.p.scope(j,X+"scope.json");R(all(s[k]==base[k] for k in s if k!="merged-intelligence"),"actual restored dual scope")
    s["merged-intelligence"]=m.ids(after);R(s==p.p.p.scope(h,F+"scope.json"),"actual recovered six scopes")
    ni=set().union(*s.values());R(len(ni)==2281 and oi-ni=={OLD} and not ni-oi,"exact identity delta")
    ids,fs=m.findings(load(j,U+"osv-result.json"))
    R(m.findings(load(j,U+"control-osv-result.json"))==(oi,of) and ids==ni and len(fs)==151 and of-fs=={(*OLD,"GHSA-w5hq-g745-h8pq")} and not fs-of,"exact actual recovered scanner delta")
    for z,pre in ((o,N),(h,F)):R(m.findings(load(z,pre+"osv-result.json"))==(ids,fs),"actual native and replay scanner equality")
    R(m.findings(load(f,"prospective-osv.json"))==(ids,fs),"actual prospective equality")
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
    R(all(v[k] for k in ("original_joint_gates_passed","actual_uuid49_candidate_used_for_joint_runtime_and_recovery","retained_uuid48_separate_control_only","actual_post_recovery_full_scan","actual_dual_node_red_running_after_recovery","actual_protected_renovate_extraction_after_recovery","explicit_frozen_placement_reconstruction_verified","independent_acceptance_required")) and v["actual_restored_root_consumer_assertions"]==149 and v["actual_restored_nested_consumer_assertions"]==54 and v["same_snapshot_matches"]==151 and not any(v[k] for k in ("ordinary_yarn_only_gate_passed","formal_repair","production_clearance","distribution_clearance")),"actual recovered joint verdict")
    prior=json.loads((out/"evidence-verdict.json").read_text());write(out/"accepted48-evidence-verdict.json",prior)
    write(out/"expected.json",sorted(ni));write(out/"expected-findings.json",sorted(fs));write(out/"removed.json",sorted(of-fs))
    write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":a,"name":b,"version":c}} for a,b,c in sorted(ni)]}]})
    prior.update({"originals_verified":prior["originals_verified"]+len(A),"zip_members":prior["zip_members"]+sum(x[3] for x in A.values()),"actual_uuid49_joint_recovery_verified":True,"actual_uuid49_root_assertions_each":149,"actual_uuid49_nested_assertions_each":54,"actual_uuid49_joint_physical_roots":1045,"actual_uuid49_native_physical_roots":1042,"actual_uuid49_logical_paths":2177,"actual_uuid49_identities":921,"actual_uuid49_empty_records":159,"actual_uuid49_manifest_changes":7,"actual_uuid49_logical_changes":6,"actual_uuid49_non_target_tree_entries":68330,"ordinary_yarn_strict_gate_passed":False,"actual_uuid49_explicit_placement_verified":True,"actual_uuid49_placements":47,"actual_uuid49_untouched_packages":994,"actual_uuid49_cli_links":9,"actual_uuid49_cli_repairs":3,"removed_identity_count":1,"introduced_identity_count":0})
    write(out/"evidence-verdict.json",prior);print(json.dumps(prior))
def finish(out):
    R(not re.search(r"could not load db|Error during extraction|failed to load",(out/"independent-stderr.txt").read_text(),re.I),"independent scanner errors")
    ids,fs=m.findings(json.loads((out/"independent-osv.json").read_text()))
    R(ids=={tuple(x) for x in json.loads((out/"expected.json").read_text())} and fs=={tuple(x) for x in json.loads((out/"expected-findings.json").read_text())} and len(ids)==2281 and len(fs)==151,"actual fresh independent scan")
    v=json.loads((out/"evidence-verdict.json").read_text());R(v["actual_uuid49_joint_recovery_verified"],"actual joint evidence")
    v.update({"independent_same_snapshot_scan_passed":True,"identities_scanned":len(ids),"remaining_matches":len(fs),"removed_matches":1,"introduced_matches":0,"component_joint_acceptance_candidate":True,"formal_ledger_promotion_required":True})
    write(out/"summary.json",v);print(json.dumps(v))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare(*map(lambda x:pathlib.Path(x).resolve(),sys.argv[2:]))
    elif sys.argv[1]=="finish":finish(pathlib.Path(sys.argv[2]).resolve())
    else:raise ValueError("mode")
