#!/usr/bin/env python3
"""Repair50 independent evidence acceptance, retaining repair49 verification and fresh scan.
Never grants production, distribution, Owner or full-system clearance."""
import hashlib, json, pathlib, posixpath, re, sys, zipfile
from collections import Counter

E="Lysle-Engineering/Lysle-Engineering/r26-source-evidence/"
J=E+"r98-ajv8-joint/"
U=E+"r98-uuid9-joint/"
N="r98-ajv8-native/"
F="r98-ajv8-frozen-replay/"
OLD=("npm","ajv","8.13.0")
REM=(*OLD,"GHSA-2g4f-4pwh-qvx6")
A={
"independent49":(17034391561,398812,"9f7ebe691775a2080e53f81333e5b23ef40081b0bf37ecf345c4935daccdf0f9",64),
"publisher50":(17039282710,2007921,"817d50c7c39a444a6c170232871b4198cea761677ab4e9ae8813fed1c4167b58",38),
"native50":(17044621375,6707246,"079cb6a93ab5c9da3ba6e7ae6b1b95e147f25c2f0f06f7b7b7d772b49bdbf2d0",242),
"repeat50":(17046377258,6707212,"ee80c36b0896a780c3fc07dbae34b0c8f0916ac05745b77fbde943ed6679656e",242),
"explicit50":(17047207024,7264914,"c0d40a0af4963ff16fdf03056dad520bbbb7276f750cc5748f8734f259141599",272),
"joint50":(17051460613,8119364,"9c53e570159925a3cf32badb871671acf7f34ac92f68181a66d0d319ce2b2f15",501),
}
def require(v,label):
    if not v: raise RuntimeError(label)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(z,n):return json.loads(z.read(n))
def write(path,v):path.write_text(json.dumps(v,sort_keys=True,indent=2)+"\n")
def hashes(z):
    names=set(z.namelist()); result={}; missing=set()
    for n in sorted(names):
        if not n.endswith("SHA256SUMS"):continue
        rows=z.read(n).decode().splitlines(); paths=set()
        for row in rows:
            m=re.fullmatch(r"([0-9a-f]{64}) [ *](.+)",row)
            require(m is not None,"invalid hash row "+n)
            h,q=m.groups()
            require(not q.startswith("/") and ".." not in pathlib.PurePosixPath(q).parts,"unsafe hash path")
            q=posixpath.normpath(posixpath.join(posixpath.dirname(n),q))
            require(q not in paths,"duplicate hash path "+q);paths.add(q)
            if q not in names:missing.add((n,q,h))
            else:require(sha(z.read(q))==h,"hash mismatch "+q)
        result[n]=len(rows)
    require(result,"no internal hashes")
    return result,missing
def archive(orig,key):
    i,size,digest,members=A[key]; p=orig/(str(i)+".zip")
    actual_size=p.stat().st_size; actual_sha=sha(p.read_bytes())
    require(actual_size==size and actual_sha==digest,f"archive bytes {key}: measured {actual_size}/{actual_sha}; expected {size}/{digest}")
    z=zipfile.ZipFile(p); names=z.namelist()
    require(len(names)==len(set(names))==members and z.testzip() is None,"archive CRC "+key)
    require(all(not n.startswith("/") and ".." not in pathlib.PurePosixPath(n).parts for n in names),"archive path")
    return z
def findings(d):
    ids=set(); fs=set()
    for group in d["results"]:
        for row in group["packages"]:
            x=row["package"]; k=(x["ecosystem"],x["name"],x["version"])
            ids.add(k)
            for v in row.get("vulnerabilities",[]):fs.add((*k,v["id"]))
    return ids,fs
def graph(d):
    require(not d.get("problems"),"npm graph problems")
    g={}
    def walk(v,p):
        for k,x in v.get("dependencies",{}).items():
            path=(*p,k);g[path]=x.get("version");walk(x,path)
    walk(d,());return g
def inventory(d):
    rows=d["rows"]; v={r["path"]:(r["name"],r["version"],r["manifest_sha256"]) for r in rows}
    require(len(v)==len(rows) and not d["gaps"],"physical inventory")
    return v
def ids(v):return {("npm",n,ver) for n,ver,h in v.values()}
def scope(d):return {k:{tuple(x) for x in v} for k,v in d.items()}
def union(s):return set().union(*s.values())
def exact_delta(g,h,v,w,old_roots,new_roots):
    a=("@pinecone-database/pinecone","ajv")
    require(len(g)==2177 and len(h)==2176 and sum(x is None for x in g.values())==sum(x is None for x in h.values())==159,"logical counts")
    require(set(g)-set(h)=={a+("uri-js",),a+("uri-js","punycode")} and set(h)-set(g)=={a+("fast-uri",)},"exact logical removals/addition")
    require({k:(g[k],h[k]) for k in g.keys()&h.keys() if g[k]!=h[k]}=={a:("8.13.0","8.18.0")},"exact version delta")
    target="node_modules/@pinecone-database/pinecone/node_modules/ajv"
    require(len(v)==old_roots and len(w)==new_roots and set(v)-set(w)=={"node_modules/uri-js"} and not set(w)-set(v),"exact physical removal")
    require({k for k in v.keys()&w.keys() if v[k]!=w[k]}=={target} and v[target][:2]==("ajv","8.13.0") and w[target][:2]==("ajv","8.18.0"),"exact physical target")
    require(len(ids(w))==919 and len(ids(v))==921,"application identities")
def prepare(orig,prev,out):
    out.mkdir(parents=True,exist_ok=True)
    prior=json.loads((prev/"summary.json").read_text())
    require(prior["component_joint_acceptance_candidate"] and prior["independent_same_snapshot_scan_passed"] and prior["actual_uuid49_joint_recovery_verified"] and prior["identities_scanned"]==2281 and prior["remaining_matches"]==151 and prior["originals_verified"]==27 and prior["zip_members"]==3555,"fresh full inherited repair49 acceptance")
    old,pub,native,repeat,replay,joint=(archive(orig,k) for k in A)
    oldjoint=zipfile.ZipFile(orig/"17033781953.zip")
    require(sha((orig/"17033781953.zip").read_bytes())=="3a7eda67fbe37237af325d312b9b307b44498fa8fea73a812e934131b5580cdb","old joint exact")
    count={}
    for k,z,expected in (("independent49",old,63),("publisher50",pub,37),("native50",native,235),("repeat50",repeat,235),("explicit50",replay,264)):
        hs,missing=hashes(z);require(not missing and hs.get("SHA256SUMS")==expected,"complete inner hashes "+k);count[k]=sum(hs.values())
    require(count=={"independent49":63,"publisher50":37,"native50":384,"repeat50":384,"explicit50":450},"full nested hash counts")
    hs,missing=hashes(joint);_,historical_missing=hashes(oldjoint)
    require(missing==historical_missing and len(missing)==77,"only exact inherited external archive references absent")
    require(hs[J+"SHA256SUMS"]==42 and hs[E+"r98-css-dual-joint/SHA256SUMS"]==61 and hs[E+"r98-css-joint/SHA256SUMS"]==27 and hs[E+"r98-katex-joint/SHA256SUMS"]==78 and hs[E+"r80-lgpl/runtime-closure/SHA256SUMS"]==10,"joint inner coverage")
    oi,of=findings(load(old,"independent-osv.json"))
    require((oi,of)==findings(json.loads((prev/"independent-osv.json").read_text())) and len(oi)==2281 and len(of)==151,"old independent and fresh inherited raw sets")
    ni,nf=findings(load(joint,J+"osv-result.json"))
    require(len(ni)==2280 and len(nf)==150 and oi-ni=={OLD} and of-nf=={REM} and not ni-oi and not nf-of,"exact actual recovered historical scan delta")
    require(findings(load(joint,J+"control-osv-result.json"))==(oi,of) and findings(load(joint,J+"candidate-osv-result.json"))==(ni,nf),"joint control and pre/post scan")
    require(findings(load(pub,"prospective-osv.json"))==(ni,nf),"publisher candidate set")
    for z,pre in ((native,N),(repeat,N),(replay,N),(replay,F)):
        require(findings(load(z,pre+"osv-result.json"))==(ni,nf),"native/replay actual raw sets")
    # Independent explicit native graph, physical inventory and earlier ordinary failure are retained.
    for z in (native,repeat,replay):
        v=load(z,N+"native-verdict.json")
        require(v["actual_physical_roots"]==1041 and v["actual_logical_paths"]==2176 and v["actual_app_identities"]==919 and v["original_empty_records"]==159 and v["non_target_graph_differences"]==v["non_target_manifest_differences"]==0,"native gate")
        proof=load(z,N+"patch-proof.json")
        require(proof["non_target_tree_equal"] and proof["non_target_tree"]["entries"]==67688 and proof["root_and_parent_unchanged"] and proof["retained_root_ajv_payload_unchanged"] and proof["shared_punycode_retained"],"within-build byte equality")
        require(graph(load(z,N+"candidate-npm.json"))==graph(load(replay,F+"candidate-npm.json")) and inventory(load(z,N+"candidate-physical.json"))==inventory(load(replay,F+"candidate-physical.json")),"explicit actual native equality")
    q=load(replay,F+"placement-proof.json")
    require(q["explicit_placement_reconstruction"] and not q["ordinary_yarn_only_gate_passed"] and q["ordinary_payload_sources_only"] and q["all_untouched_payloads_equal"] and q["reference_payloads_unchanged"] and q["physical_inventory_equal"],"explicit placement conditions")
    require((q["ordinary_missing"],q["ordinary_extra"],q["ordinary_changed"],len(q["exact_installed_payloads"]),len(q["removed_extra"]),q["unchanged_package_payload_count"],q["uuid_cli_links_verified"],len(q["uuid_cli_link_repairs"]),q["new_dangling_bin_links"])==(46,28,2,48,28,992,9,3,0),"actual explicit placement coverage")
    require({x["path"] for x in q["uuid_cli_link_repairs"]}=={"node_modules/@azure/msal-node/node_modules/.bin/uuid","node_modules/exceljs/node_modules/.bin/uuid","node_modules/uuid-apikey/node_modules/.bin/uuid"} and all(x["after"]=="../uuid/dist/esm/bin/uuid" for x in q["uuid_cli_link_repairs"]),"exact three repaired UUID CLI links")
    require(not load(replay,F+"ordinary-verdict.json")["strict_ordinary_topology_gate_passed"],"ordinary gate remains failed")
    for key in ("candidate-npm.json","candidate-physical.json","ordinary-verdict.json"):
        require(native.read(F+key)==repeat.read(F+key),"reproduced ordinary failure "+key)
    r=load(replay,F+"original-server-verdict.json")
    require(all(r[k] for k in ("original_server_entrypoint","disconnected_loopback","prisma_generate","prisma_migrate","ping","malformed_json_400","embed_size_413","unauthorized_workspace_403","sqlite_integrity")),"actual recovered original server")
    for key in ("candidate-probe.json","candidate-uuid8-probe.json","candidate-uuid9-probe.json"):
        require(replay.read(F+key)==replay.read(N+key),"explicit actual consumer equality "+key)
    # Exact measured joint control, deployed and restored inventory, graph and scope.
    for name in ("npm.json","physical.json"):
        require(joint.read(J+"control-"+name)==joint.read(J+"retained49-"+name)==oldjoint.read(U+"restored-"+name),"retained49 exact "+name)
        require(joint.read(J+"candidate-"+name)==joint.read(J+"restored-"+name),"restored exact "+name)
    g=graph(load(joint,J+"control-npm.json"));h=graph(load(joint,J+"restored-npm.json"))
    v=inventory(load(joint,J+"control-physical.json"));w=inventory(load(joint,J+"restored-physical.json"))
    exact_delta(g,h,v,w,1045,1044)
    require(h==graph(load(replay,F+"candidate-npm.json")),"joint and replay graph")
    base=scope(load(joint,J+"actual-retained49-scope.json"))
    require(union(base)==oi and base["merged-intelligence"]==ids(v),"retained49 actual scope")
    base["merged-intelligence"]=ids(w)
    require(base==scope(load(replay,F+"scope.json")) and union(base)==ni,"six scopes reconstructed from actual inventory")
    require(("npm","uri-js","4.4.1") in base["Node-RED native archive"] and ("npm","uri-js","4.4.1") not in base["merged-intelligence"],"URI retained in Node-RED only")
    for k in ("merged-intelligence","Node-RED native archive","Renovate native archive"):
        require(("npm","punycode","2.3.1") in base[k],"shared punycode "+k)
    require(findings(load(joint,J+"candidate-scan-input.json"))[0]==ni,"actual scanner input identity set")
    require(joint.read(J+"original-joint-package.json")==joint.read(J+"candidate-joint-package.json"),"root frozen unchanged")
    before=joint.read(J+"before-installed-frozen.sha256")
    oldhash=sha(pub.read("original.lock"));newhash=sha(pub.read("candidate.lock"))
    require(before.count((oldhash+"  yarn.lock").encode())==1 and before.replace((oldhash+"  yarn.lock").encode(),(newhash+"  yarn.lock").encode())==joint.read(J+"restored-frozen.sha256")==joint.read(E+"installed-frozen.sha256"),"only expected frozen lock changed")
    for key,n in (("probe.json",67),("uuid8-probe.json",54),("uuid9-probe.json",149)):
        require(joint.read(J+"candidate-"+key)==joint.read(J+"restored-"+key) and load(joint,J+"restored-"+key)["assertions"]==n,"actual restored consumer "+key)
    pp=load(joint,J+"patch-proof.json")
    require(pp["publisher_bytes_verified"] and pp["root_and_parent_unchanged"] and pp["non_target_bytes_and_metadata_equal"] and pp["non_target_tree"]["entries"]==67982 and pp["shared_punycode_retained"] and not pp["benchmark_execution_accepted"],"joint patch exact bounded proof")
    ip=load(joint,J+"image-config-proof.json")
    require(all(ip[k] for k in ("image_config_equal","os_package_inventory_equal","root_manifest_unchanged","only_expected_lock_updated")),"joint image configuration")
    for stage in ("strict-image-verdict.json","restored-topology.json"):
        s=load(joint,J+stage);require(s["physical_roots"]==1044 and s["logical_paths"]==2176 and s["identities"]==919 and s["empty_records"]==159 and s["non_target_graph_differences"]==s["non_target_manifest_differences"]==0,"joint topology "+stage)
    # Recheck the actually restored dual scopes and signed system inventories, not just summary booleans.
    X=E+"r98-css-dual-joint/"
    for label in ("red","ren"):
        for stage in ("deployed","restored"):
            for name in ("actual-npm.json","actual-physical.json","candidate-probe.json","verdict.json","binding.json"):
                q=X+label+"/"+stage+"-"+name
                require(joint.read(q)==oldjoint.read(q),"dual actual preserved "+q)
    for name in ("anythingllm-actual-dpkg.tsv","llama-actual-dpkg.tsv","envoy-actual-dpkg.tsv","summary.json"):
        q=E+"r51-os-combined/"+name;require(joint.read(q)==oldjoint.read(q),"signed OS inventory "+q)
    for name in (E+"r34-evolution/native-extract.log",X+"restored-evolution.log"):
        txt=joint.read(name).decode();require(re.search(r"NoNewPrivs:\s+1",txt),"protected evolution")
        records=[json.loads(l) for l in txt.splitlines() if l.startswith("{") and '"msg":"Dependency extraction complete"' in l]
        require(len(records)==1 and records[0]["stats"]["total"]=={"fileCount":7,"depCount":65},"protected evolution 7/65")
    require(joint.read(E+"r34-evolution/input-before.sha256")==joint.read(E+"r34-evolution/input-after.sha256")==joint.read(X+"restored-evolution-input.sha256"),"protected evolution input")
    require(b"denied actual seven" in joint.read(E+"r34-evolution/cross-uid-result.txt") and b"Both actual MFA project and chat routes denied on OPA outage and recovered" in joint.read(E+"r28-chain-result.txt"),"actual security isolation and recovery")
    d="Lysle-Engineering/Lysle-Engineering/anything-llm/docker/"
    hh=[load(joint,d+x)["history"] for x in ("r10-history-before.json","r10-history-after.json","r15-history-restored.json")]
    require(hh[0] and hh[0]==hh[1]==hh[2],"actual chat recovery")
    def ranked(x):return [(a["id"],a["text"]) for a in load(joint,d+x)["results"]]
    require(ranked("r20-memory-before.json") and ranked("r20-memory-before.json")==ranked("r20-memory-after.json") and not ranked("r20-memory-deleted.json"),"memory recovery")
    require(set(x[0] for x in ranked("r20-memory-before.json")).isdisjoint(x[0] for x in ranked("r20-other-workspace.json")),"memory isolation")
    v=ranked("r21-ranking-before.json");require(len(v)==2 and v==ranked("r21-ranking-restored.json") and "CEDAR-ORBIT-2047" in v[0][1],"ranking")
    require(ranked("r25-experience-before.json")==ranked("r25-experience-after.json") and len(ranked("r25-experience-before.json"))==2,"experience recovery")
    for name in ("r26-experience-answer-before.json","r26-experience-answer-restored.json"):
        v=load(joint,d+name);require(v["type"]=="textResponse" and v["error"] is None and v["textResponse"].strip()=="48373208920" and any("48373208920" in (x.get("text") or x.get("chunk") or "") for x in v["sources"]),"source-backed answer")
    s=load(joint,J+"summary.json")
    require(all(s[k] for k in ("original_joint_gates_passed","actual_ajv50_candidate_used_for_joint_runtime_and_recovery","retained_uuid49_separate_control_only","actual_post_recovery_full_scan","actual_dual_node_red_running_after_recovery","actual_protected_renovate_extraction_after_recovery","explicit_frozen_placement_reconstruction_verified","independent_acceptance_required")) and not any(s[k] for k in ("ordinary_yarn_only_gate_passed","formal_repair","production_clearance","distribution_clearance")),"bounded actual joint summary")
    write(out/"expected.json",sorted(ni));write(out/"expected-findings.json",sorted(nf))
    write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":a,"name":b,"version":c}} for a,b,c in sorted(ni)]}]})
    write(out/"evidence-verdict.json",{"inherited49_fresh_scan":True,"originals_verified":33,"zip_members":3555+sum(x[3] for x in A.values()),"new_archive_hash_counts":count,"joint_present_hashes":sum(hs.values())-len(missing),"historical_external_hash_references_absent":len(missing),"actual_joint_recovery_verified":True,"physical_roots":1044,"logical_paths":2176,"app_identities":919,"actual_consumer_assertions":[67,149,54],"ordinary_yarn_only_gate_passed":False,"explicit_frozen_placement_reconstruction_verified":True,"formal_owner":False,"production_clearance":False,"distribution_clearance":False,"full_system_acceptance":False})
def finish(out):
    require(not re.search(r"could not load db|Error during extraction|failed to load",(out/"independent-stderr.txt").read_text(),re.I),"fresh scanner errors")
    i,f=findings(json.loads((out/"independent-osv.json").read_text()))
    require(i=={tuple(x) for x in json.loads((out/"expected.json").read_text())} and f=={tuple(x) for x in json.loads((out/"expected-findings.json").read_text())} and len(i)==2280 and len(f)==150,"fresh actual same-snapshot exact scan")
    v=json.loads((out/"evidence-verdict.json").read_text())
    require(v["actual_joint_recovery_verified"] and v["inherited49_fresh_scan"],"actual evidence")
    v.update({"independent_same_snapshot_scan_passed":True,"identities_scanned":len(i),"remaining_matches":len(f),"removed_matches":1,"introduced_matches":0,"component_joint_acceptance_candidate":True,"formal_ledger_promotion_required":True})
    write(out/"summary.json",v);print(json.dumps(v))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare(*[pathlib.Path(x).resolve() for x in sys.argv[2:]])
    elif sys.argv[1]=="finish":finish(pathlib.Path(sys.argv[2]).resolve())
    else:raise ValueError("mode")
