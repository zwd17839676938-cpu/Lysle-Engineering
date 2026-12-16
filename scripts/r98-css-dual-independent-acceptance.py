#!/usr/bin/env python3
"""Independent repair47 component acceptance; fresh offline scan required.
Revalidate all repair46 original evidence before binding the new dual deployment."""
import pathlib,sys,importlib.util,json,copy,base64,hashlib,tarfile,io,re
s=importlib.util.spec_from_file_location("control",pathlib.Path(__file__).with_name("r98-css-independent-acceptance.py"))
p=importlib.util.module_from_spec(s);s.loader.exec_module(p);m=p.m;R=p.R
E=p.E;C=p.C;K=p.K;X=E+"r98-css-dual-joint/"
OLD=("npm","css-what","6.2.2");NEW=("npm","css-what","8.1.0")
EXTRA={
"accepted46":("16946782659.zip",347513,"2964009bdf6b18d2057bde7d0430f3bd0257250bfea96a9d9a3893c6db90a8ba",23,22),
"residual":("16947643768.zip",472995,"3ea2a2963cf5be36d1a09b09e56a845a59eff135feb88b003992c8fe6119e507",14,13),
"fixture":("16945914706.zip",106046,"c54fd0017e88f5c5cb7b9fcfbd9b74b0664e0cdce9945d2e75fa467216fa4a2c",20,19),
"native":("16948472382.zip",922361,"58344f6ce28ff161e87a53d2f2b2c17e00c508d403bb56fd9cf46b4cd084ea3b",38,37),
"joint":("16952445250.zip",6576768,"869f4d32990e55e2189c9e3cc50fc985efd32ba60483811b5c9d5e21f15fc807",432,None)}
def prepare(orig,out,work):
    p.prep(orig,out,work)
    b=m.verify_archive(orig/p.A["joint"][0],*p.A["joint"][1:])
    z={k:m.verify_archive(orig/v[0],*v[1:]) for k,v in EXTRA.items()}
    a,r,f,n,j=(z[k] for k in ("accepted46","residual","fixture","native","joint"))
    p.coverage(j,X,61);p.coverage(j,C,27);p.coverage(j,K,78)
    v=p.load(a,"summary.json")
    R(v["component_joint_acceptance_candidate"] and v["independent_same_snapshot_scan_passed"] and v["identities_scanned"]==2283 and v["remaining_matches"]==156,"actual accepted46 independent")
    oi,of=m.findings(p.load(a,"independent-osv.json"))
    R(len(oi)==2283 and len(of)==156,"accepted scope")
    R(oi=={tuple(x) for x in json.loads((out/"expected.json").read_text())} and of=={tuple(x) for x in json.loads((out/"expected-findings.json").read_text())},"revalidated accepted46 scope")
    oldscope=p.scope(b,K+"restored/scope.json")
    control=p.scope(n,"control-scope.json")
    # Earlier KaTeX control contains diff-only Intelligence; the accepted46 CSS
    # identity replaces its old 6.1.0, while other scopes stay identical.
    R(control.keys()==oldscope.keys() and all(control[k]==oldscope[k] for k in control if k!="merged-intelligence"),"all prior non-intelligence scopes")
    R(set().union(*control.values())==oi and p.scope(r,"baseline-scope.json")==control and p.scope(j,X+"control-scope.json")==control,"exact accepted46 measured control scope")
    R({tuple(x) for x in p.load(n,"control-findings.json")}==of=={tuple(x) for x in p.load(j,X+"control-findings.json")},"raw control findings")
    fx=p.load(f,"fixture-verdict.json");pub=p.load(f,"publisher-records.json")
    R(fx["both_actual_consumer_fixtures_passed"] and not fx["formal_repair"] and not fx["full_native_installation"],"actual bounded fixture")
    newtarget=pub["css-what@8.1.0"];oldtarget=pub["css-what@6.2.2"]
    R(newtarget["sha256"]=="4875cfe1d74d81e3b1a0efeaa4407b099410ff7ffbabb1adc163d989bf71b33c" and oldtarget["sha256"]=="275ef51d6c04b5f6e2441d73fa3503c5ac525cd82ef4ca55f022eeacaf227ab0","exact publisher identity")
    measured=copy.deepcopy(control)
    for label,key,graphfile,lockfile,paths,roots,ids,count,delta_count in (
      ("red","Node-RED native archive",K+"restored/actual-native-npm.json",K+"restored/candidate-package-lock.json",1715,1013,900,165,2),
      ("ren","Renovate native archive",E+"r55-renovate/deployed-native-npm.json",E+"r34-evolution/renovate-package-lock.json",1208,617,610,119,1)):
        q=label+"/";jj=X+q
        aa=p.graph(b,graphfile);nn=p.graph(n,q+"actual-npm.json")
        delta={k for k in aa if k[-1]=="css-what" and aa[k]=="6.2.2"}
        R(len(aa)==len(nn)==paths and len(delta)==delta_count and nn=={k:("8.1.0" if k in delta else val) for k,val in aa.items()},"exact target-only logical graph")
        R(p.graph(n,label+"-control-npm.json")==aa and p.graph(j,X+label+"-control-npm.json")==aa,"actual original graph")
        for stage in ("deployed","restored"):
            R(p.graph(j,jj+stage+"-actual-npm.json")==nn,"actual joint graph "+stage)
        R(p.graph(j,jj+"actual-npm.json")==nn,"actual final graph")
        old=p.load(n,q+"control-physical.json");new=p.load(n,q+"actual-physical.json")
        if label=="red":
            R(old=={x["path"]:x for x in p.load(b,K+"restored/actual-physical.json")["rows"]},"original full Node-RED physical inventory")
        edits=fx["scopes"][label]["parent_edits"];changed={"node_modules/css-what",*("node_modules/"+x["parent"] for x in edits)}
        R(len(old)==len(new)==roots and old.keys()==new.keys() and {k for k in old if old[k]!=new[k]}==changed,"exact physical manifest delta")
        identity=lambda inv:{("npm",x["name"],x["version"]) for x in inv.values()}
        R(identity(old)==control[key] and identity(new)==(control[key]-{OLD})|{NEW} and len(identity(new))==ids,"actual physical identity sets")
        measured[key]=identity(new)
        R(old["node_modules/css-what"]["version"]=="6.2.2" and new["node_modules/css-what"]["version"]=="8.1.0","exact target physical version")
        ol=p.load(b,lockfile);nl=p.load(n,q+"candidate-package-lock.json");inverse=copy.deepcopy(nl)
        R(ol["packages"].keys()==nl["packages"].keys(),"exact lock package placement")
        for k in changed:inverse["packages"][k]=ol["packages"][k]
        R(inverse==ol,"exact non-target lock values")
        for x in edits:
            k="node_modules/"+x["parent"];arc=f.read(x["local_archive"])
            R(x["local_adaptation_not_upstream"] and m.sha(arc)==x["local_sha256"] and "sha512-"+base64.b64encode(hashlib.sha512(arc).digest()).decode()==x["local_integrity"],"exact local archive")
            with tarfile.open(fileobj=io.BytesIO(arc),mode="r:gz") as t:
                raw=t.extractfile("package/package.json").read()
            R(m.sha(raw)==new[k]["manifest_sha256"]==x["candidate_manifest_sha256"] and old[k]["manifest_sha256"]==x["original_manifest_sha256"],"actual parent manifest bytes")
            orig=copy.deepcopy(ol["packages"][k]);R(orig["dependencies"]["css-what"]==x["selector_before"],"original selector")
            orig.update(resolved="file:r98-local/"+x["local_archive"],integrity=x["local_integrity"]);orig["dependencies"]["css-what"]="8.1.0"
            R(orig==nl["packages"][k] and json.loads(raw)["dependencies"]["css-what"]=="8.1.0","only explicit local parent lock adaptation")
        t=copy.deepcopy(ol["packages"]["node_modules/css-what"]);R(t["integrity"]==oldtarget["integrity"] and t["version"]=="6.2.2","original publisher target lock")
        t.update(version="8.1.0",resolved=newtarget["url"],integrity=newtarget["integrity"],engines=newtarget["manifest"]["engines"],funding=newtarget["manifest"]["funding"])
        R(t==nl["packages"]["node_modules/css-what"],"exact official target lock")
        st=p.load(n,q+"stage.json")
        R(m.sha(b.read(lockfile))==st["original_lock_sha256"] and m.sha(n.read(q+"candidate-package-lock.json"))==st["candidate_lock_sha256"] and m.sha(n.read(q+"candidate-package.json"))==st["root_sha256"],"frozen raw hashes")
        for file in ("candidate-package.json","candidate-package-lock.json","control-physical.json","stage.json","actual-physical.json","verdict.json","candidate-probe.json","original-probe.json"):
            R(j.read(jj+file)==n.read(q+file),"actual native and joint bytes "+file)
        for stage in ("deployed","restored"):
            for file in ("actual-physical.json","candidate-probe.json","verdict.json"):
                R(j.read(jj+stage+"-"+file)==n.read(q+file),"actual "+stage+" bytes")
            binding=p.load(j,jj+stage+"-binding.json")
            R(all(binding[k] for k in ("actual_native_graph_equal","actual_native_physical_equal","actual_native_frozen_inputs_equal","actual_consumer_equal")) and binding["stage"]==stage,"actual binding")
        for stage in ("original","candidate"):
            x=p.load(n,q+stage+"-probe.json")
            R(x==p.load(f,label+"-"+stage+"-probe.json") and x["assertions"]==count,"actual functional results")
        v=p.load(n,q+"verdict.json")
        R(v["actual_logical_paths"]==paths and v["actual_physical_roots"]==roots and v["actual_identities"]==ids and v["actual_target_changes"]==delta_count and v["non_target_graph_differences"]==v["non_target_manifest_differences"]==0,"actual complete native verdict")
    for name in ("restored-npm.json","restored-physical.json","restored-probe.json","restored-osv-result.json","restored-frozen.sha256","image-config-proof.json","restored-yaml-native.json"):
        R(j.read(C+name)==b.read(C+name),"retained actual Intelligence "+name)
    # Only the actual runner-assigned loopback port and mkdtemp suffix differ.
    # Require exact format, all remaining text and the full assertion JSON.
    def normalize_probe(raw,name):
        text=raw.decode()
        lines=text.splitlines()
        val=json.loads(lines[-1])
        R(val.pop("formal_repair") is False and val.pop("version")==("0.6.1" if name=="import" else "8.0.4") and val and all(x is True for x in val.values()),"all actual original probe assertions "+name)
        if name=="import":
            pat=r"(?m)^(ImportedPlugin\.importCommunityItemFromUrl - downloading asset from  http://127\.0\.0\.1:)([0-9]{1,5})$"
            hits=list(re.finditer(pat,text));R(len(hits)==1 and 1<=int(hits[0][2])<=65535,"exact ephemeral loopback port")
            return re.sub(pat,lambda x:x[1]+"<ephemeral-port>",text)
        pat=r"/tmp/lysle-diff-joint-([A-Za-z0-9]{6})(?=/)"
        hits=re.findall(pat,text)
        R(len(hits)==4 and len(set(hits))==1 and text.count("[validatePath] Access denied - path outside allowed directories:")==1 and text.count("[validatePath] Access denied - symlink target outside allowed directories:")==1,"exact isolated temp prefix and both actual denials")
        return re.sub(pat,"/tmp/lysle-diff-joint-<ephemeral>",text)
    for name in ("import","filesystem"):
        file=C+"restored-image-"+name+"-probe.txt"
        before=b.read(file);after=j.read(file)
        R(before.splitlines()[-1]==after.splitlines()[-1] and normalize_probe(before,name)==normalize_probe(after,name),"exact normalized actual Intelligence probe "+name)
    for name in ("anythingllm-actual-dpkg.tsv","llama-actual-dpkg.tsv","envoy-actual-dpkg.tsv","summary.json"):
        R(j.read(E+"r51-os-combined/"+name)==b.read(E+"r51-os-combined/"+name),"actual complete OS inventory")
    for name in ("actual-native-npm.json","actual-physical.json","scope.json","native-stage.json","native-verdict.json","joint-native-comparison.json","osv-result.json"):
        R(j.read(K+"restored/"+name)==b.read(K+"restored/"+name),"retained KaTeX control "+name)
    R(measured==p.scope(n,"scope.json")==p.scope(j,X+"scope.json"),"actual six-scope equality")
    ni=set().union(*measured.values())
    R(len(ni)==2282 and oi-ni=={OLD} and not ni-oi and NEW in ni,"exact genuine identity removal")
    ids,fs=m.findings(p.load(n,"osv-result.json"))
    R(ids==ni and len(fs)==153 and of-fs=={x for x in of if x[:3]==OLD} and len(of-fs)==3 and not fs-of,"exact raw scanner delta")
    R(m.findings(p.load(j,X+"osv-result.json"))==(ids,fs) and m.findings(p.load(j,C+"restored-osv-result.json"))==(oi,of),"actual recovered candidate and separate control scans")
    for name in (E+"r34-evolution/native-extract.log",X+"restored-evolution.log"):
        txt=j.read(name).decode();R(re.search(r"NoNewPrivs:\s+1",txt),"actual protected extraction")
        records=[json.loads(l) for l in txt.splitlines() if l.startswith("{") and '"msg":"Dependency extraction complete"' in l]
        R(len(records)==1 and records[0]["stats"]["total"]=={"fileCount":7,"depCount":65},"actual 7/65 extraction")
    R(j.read(E+"r34-evolution/input-before.sha256")==j.read(E+"r34-evolution/input-after.sha256")==j.read(X+"restored-evolution-input.sha256"),"read-only evolution input preserved")
    R(b"denied actual seven" in j.read(E+"r34-evolution/cross-uid-result.txt") and b"Both actual MFA project and chat routes denied on OPA outage and recovered" in j.read(E+"r28-chain-result.txt"),"actual security isolation and recovery")
    d=m.P+"anything-llm/docker/"
    h=[p.load(j,d+x)["history"] for x in ("r10-history-before.json","r10-history-after.json","r15-history-restored.json")]
    R(h[0] and h[0]==h[1]==h[2],"actual chat recovery")
    def ranked(x):return [(a["id"],a["text"]) for a in p.load(j,d+x)["results"]]
    R(ranked("r20-memory-before.json") and ranked("r20-memory-before.json")==ranked("r20-memory-after.json") and not ranked("r20-memory-deleted.json"),"actual memory recovery")
    R(set(x[0] for x in ranked("r20-memory-before.json")).isdisjoint(x[0] for x in ranked("r20-other-workspace.json")),"memory isolation")
    a=ranked("r21-ranking-before.json");R(len(a)==2 and a==ranked("r21-ranking-restored.json") and "CEDAR-ORBIT-2047" in a[0][1],"ranking")
    R(ranked("r25-experience-before.json")==ranked("r25-experience-after.json") and len(ranked("r25-experience-before.json"))==2,"experience recovery")
    R(p.load(j,m.P+"gitea/r23-governance-before.json")==p.load(j,m.P+"gitea/r23-governance-after-denial.json"),"actual governance")
    a=p.load(j,E+"r80-lgpl/relinked-app-probe.json");live=p.load(j,E+"r86-unified/live-relinked-probe.json")
    R(all(a[k]==live[k] for k in ("results","addonFiles","libraryFiles")) and live["maps"] and all("/opt/lysle-lgpl-relink/lib/" in x for x in live["maps"]),"native library recovery")
    v=p.load(j,X+"summary.json");red=p.load(j,K+"summary.json")
    R(all(v[k] for k in ("original_joint_gates_passed","actual_dual_node_red_running_after_recovery","actual_protected_renovate_extraction_after_recovery","actual_post_recovery_full_scan","independent_acceptance_required")) and v["same_snapshot_matches"]==153 and v["identities"]==2282 and not any(v[k] for k in ("formal_repair","production_clearance","distribution_clearance")),"actual full joint verdict")
    R(red["admin_editor_disabled"] and red["anonymous_project_denied"] and red["katex_control_retained_not_running"],"actual runtime security and retained control")
    prior=json.loads((out/"evidence-verdict.json").read_text())
    p.write(out/"accepted46-evidence-verdict.json",prior)
    p.write(out/"expected.json",sorted(ni));p.write(out/"expected-findings.json",sorted(fs));p.write(out/"removed.json",sorted(of-fs))
    p.write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ni)]}]})
    prior.update({"originals_verified":len(p.A)+len(EXTRA),"zip_members":sum(x[3] for x in p.A.values())+sum(x[3] for x in EXTRA.values()),"actual_renovate_logical_paths":1208,"actual_renovate_physical_roots":617,"actual_renovate_identities":610,"actual_red_consumer_assertions_each":165,"actual_ren_consumer_assertions_each":119,"actual_protected_evolution_files":7,"actual_protected_evolution_dependencies":65,"actual_dual_native_joint_recovery_verified":True,"removed_identity_count":1,"introduced_identity_count":0})
    p.write(out/"evidence-verdict.json",prior);print(json.dumps(prior))
def finish(out):
    R(not re.search(r"could not load db|Error during extraction|failed to load",(out/"independent-stderr.txt").read_text(),re.I),"independent scanner errors")
    ids,fs=m.findings(json.loads((out/"independent-osv.json").read_text()))
    R(ids=={tuple(x) for x in json.loads((out/"expected.json").read_text())} and fs=={tuple(x) for x in json.loads((out/"expected-findings.json").read_text())} and len(ids)==2282 and len(fs)==153,"actual independent scan")
    v=json.loads((out/"evidence-verdict.json").read_text());R(v["actual_dual_native_joint_recovery_verified"],"actual joint proof")
    v.update({"independent_same_snapshot_scan_passed":True,"identities_scanned":len(ids),"remaining_matches":len(fs),"removed_matches":3,"introduced_matches":0,"component_joint_acceptance_candidate":True,"formal_ledger_promotion_required":True})
    p.write(out/"summary.json",v);print(json.dumps(v))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare(*map(lambda x:pathlib.Path(x).resolve(),sys.argv[2:]))
    elif sys.argv[1]=="finish":finish(pathlib.Path(sys.argv[2]).resolve())
    else:raise ValueError("mode")
