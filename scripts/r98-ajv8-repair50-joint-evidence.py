#!/usr/bin/env python3
"""Repair50: authenticate actual native/replay, prior joint49 and independent49,
and independently reconcile physical and historical scope of the actual new image."""
import pathlib,sys,importlib.util,json,hashlib,shutil
def module(name):
    sp=importlib.util.spec_from_file_location(name,pathlib.Path(__file__).with_name(name+".py"));m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
q=module("r98-uuid8-joint-evidence");n=module("r98-ajv8-repair50-native-candidate")
R=q.R;sha=q.sha;load=q.load;write=q.write;graph=q.graph;rows=q.rows;ids=q.ids;scope=q.scope
OLD=n.p.OLD;URI=n.URI;T=n.p.T;O=n.ORPHAN
F="r98-ajv8-frozen-replay/";N="r98-ajv8-native/";J=q.J+"r98-uuid9-joint/"
def get(z,k):return json.loads(z.read(k))
def prepare(orig,ctx,out):
    ctx.mkdir();out.mkdir();ni=ctx/"native-input";ni.mkdir()
    a=n.m.prior.verify_archive(orig/"17039282710.zip",2007921,"817d50c7c39a444a6c170232871b4198cea761677ab4e9ae8813fed1c4167b58",38,37)
    for k in a.namelist():
        pp=pathlib.PurePosixPath(k);R(not pp.is_absolute() and ".." not in pp.parts,"safe publisher evidence")
        p=ni/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(a.read(k))
    z=n.m.prior.verify_archive(orig/"17047207024.zip",7264914,"c0d40a0af4963ff16fdf03056dad520bbbb7276f750cc5748f8734f259141599",272,None)
    for k,count in (("SHA256SUMS",264),("r98-css-native/SHA256SUMS",20),("r98-uuid8-native/SHA256SUMS",19),("r98-uuid8-frozen-replay/SHA256SUMS",25),("r98-uuid9-native/SHA256SUMS",23),("r98-uuid9-frozen-replay/SHA256SUMS",32),(N+"SHA256SUMS",30),(F+"SHA256SUMS",37)):n.p.verify_sums(z,k,count)
    j=n.m.prior.verify_archive(orig/"17033781953.zip",7935784,"3a7eda67fbe37237af325d312b9b307b44498fa8fea73a812e934131b5580cdb",480,None)
    n.p.verify_sums(j,J+"SHA256SUMS",37)
    i=n.m.prior.verify_archive(orig/"17034391561.zip",398812,"9f7ebe691775a2080e53f81333e5b23ef40081b0bf37ecf345c4935daccdf0f9",64,63)
    v=get(z,F+"summary.json");p=get(z,F+"placement-proof.json")
    R(v["explicit_frozen_placement_reconstruction_verified"] and not v["ordinary_frozen_candidate_reinstall_verified"] and v["actual_offline_lifecycle"] and v["actual_original_server_passed"] and v["actual_remaining_matches"]==150 and v["actual_full_scan_identities"]==2280,"actual explicit replay")
    R(p["reference_payloads_unchanged"] and p["ordinary_payload_sources_only"] and p["all_untouched_payloads_equal"] and p["physical_inventory_equal"] and len(p["exact_installed_payloads"])==48 and len(p["removed_extra"])==28 and p["unchanged_package_payload_count"]==992 and p["uuid_cli_links_verified"]==9 and len(p["uuid_cli_link_repairs"])==3 and p["new_dangling_bin_links"]==0,"actual exact placements")
    R({T,*("node_modules/"+k+"/node_modules/uuid" for k in ("exceljs","@azure/msal-node","uuid-apikey"))}<={r["destination"] for r in p["exact_installed_payloads"]},"four restored nested roots")
    v=get(z,N+"patch-proof.json");R(v["non_target_tree_equal"] and v["non_target_tree"]["entries"]==67688 and v["actual_orphan_removed"]==O and v["root_and_parent_unchanged"] and v["shared_punycode_retained"],"actual native patch")
    old,want=n.expected(ni)
    A,B=graph(get(j,J+"restored-npm.json")),graph(get(z,F+"candidate-npm.json"))
    R(A==old and B==want and B==graph(get(z,N+"candidate-npm.json")),"strict expected native and joint logical delta")
    x=rows(get(j,J+"restored-physical.json"));y=rows(get(z,F+"candidate-physical.json"))
    R(y==rows(get(z,N+"candidate-physical.json")),"actual native and replay physical")
    orig_native=rows(load(ni/"original-physical.json"))
    extra={"node_modules/protobufjs/node_modules/@protobufjs/utf8","node_modules/@huggingface/transformers/node_modules/@protobufjs/utf8","node_modules/nice-grpc/node_modules/@protobufjs/utf8"}
    R(len(x)==1045 and len(y)==1041 and x.keys()-orig_native.keys()==extra|{""} and orig_native.keys()-x.keys()=={"."},"exact inherited joint/native difference")
    R(all(x[k]==orig_native[k] for k in orig_native if k!=".") and all(x[k]==("@protobufjs/utf8","1.1.1","0487ccf34c45f9a65ebc1cc553a9898df191e3f9cd530bf2aea7ad341c02afdc") for k in extra),"all inherited nonroot manifests")
    R(x[""][2]=="1068c3b5993a0fa17135aa9bdb37f536c2d293894155ba4009da27c813287ed2","actual accepted49 joint root")
    e=dict(x);e.pop(O);e[T]=y[T]
    R(len(e)==1044 and len(ids(e))==919 and all(e[k]==y[k] for k in y if k!=".") and e.keys()-y.keys()==extra|{""} and y.keys()-e.keys()=={"."},"exact joint expected inventory")
    oldscope=scope(load(ni/"control-scope.json"));newscope=scope(get(z,F+"scope.json"))
    R(ids(x)==oldscope["merged-intelligence"] and ids(e)==newscope["merged-intelligence"] and oldscope.keys()==newscope.keys() and all(newscope[k]==(oldscope[k]-{OLD,URI} if k=="merged-intelligence" else oldscope[k]) for k in oldscope),"exact scope delta")
    R([k for k in newscope if URI in newscope[k]]==["Node-RED native archive"] and all(("npm","punycode","2.3.1") in newscope[k] for k in ("merged-intelligence","Node-RED native archive","Renovate native archive")),"retained URI and punycode")
    control=n.m.prior.findings(get(i,"independent-osv.json"));candidate=n.m.prior.findings(get(z,F+"osv-result.json"))
    R(control==n.m.prior.findings(get(j,J+"osv-result.json")) and candidate==n.m.prior.findings(get(z,N+"osv-result.json"))==n.m.prior.findings(load(ni/"prospective-osv.json")),"actual scans and publisher prospective set")
    R(len(control[0])==2281 and len(candidate[0])==2280 and control[0]-candidate[0]=={OLD} and not candidate[0]-control[0] and len(control[1])==151 and len(candidate[1])==150 and control[1]-candidate[1]=={(*OLD,"GHSA-2g4f-4pwh-qvx6")} and not candidate[1]-control[1],"exact full scan delta")
    for k in ("original.lock","candidate.lock"):shutil.copyfile(ni/k,ctx/k)
    R(sha((ctx/"original.lock").read_bytes())==v["original_lock_sha256"] and sha((ctx/"candidate.lock").read_bytes())==v["candidate_lock_sha256"] and z.read(N+"candidate.lock")== (ctx/"candidate.lock").read_bytes(),"exact lock")
    def extract(files,d):
        d.mkdir()
        for k,(b,mode) in files.items():
            p=d/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(mode)
    closure={}
    for k,row in sorted(load(ni/"physical-closure.json").items()):
        R(orig_native[k]==(row["name"],row["version"],row["manifest_sha256"]),"actual publisher closure")
        rec,files=n.package(ni,row["name"],row["version"]);label="publisher-"+str(len(closure));extract(files,ctx/label);closure[k]=label
    rec,files=n.package(ni,"ajv","8.18.0");extract(files,ctx/"new-target")
    write(ctx/"proof.json",{"original_lock_sha256":v["original_lock_sha256"],"candidate_lock_sha256":v["candidate_lock_sha256"],"root_sha256":x[""][2],"target":T,"orphan":O,"closure":closure,"control_paths":sorted(x),"benchmark":get(z,N+"benchmark-reference-proof.json")})
    write(out/"control-physical.json",get(j,J+"restored-physical.json"));write(out/"candidate-physical.json",{"rows":[{"path":k,"name":v[0],"version":v[1],"manifest_sha256":v[2]} for k,v in sorted(e.items())],"gaps":[]})
    write(out/"control-npm.json",get(j,J+"restored-npm.json"));write(out/"candidate-npm.json",get(z,F+"candidate-npm.json"))
    write(out/"control-scope.json",{k:sorted(v) for k,v in oldscope.items()});write(out/"scope.json",{k:sorted(v) for k,v in newscope.items()})
    for label,v in (("control",control),("candidate",candidate)):
        write(out/(label+"-identities.json"),sorted(v[0]));write(out/(label+"-findings.json"),sorted(v[1]))
    for label in ("original","candidate"):
        for suffix in ("-probe.json","-uuid9-probe.json","-uuid8-probe.json"):
            R(z.read(F+label+suffix)==z.read(N+label+suffix),"actual replay consumer equality")
            (out/(label+suffix)).write_bytes(z.read(F+label+suffix))
    for src,dst in (("candidate-probe.json","accepted49-uuid9-joint-probe.json"),("candidate-uuid8-probe.json","accepted49-uuid8-joint-probe.json")):
        (out/dst).write_bytes(j.read(J+src))
def verify(out,oldg,oldp,newg,newp,dest,stage):
    a,b=graph(load(oldg)),graph(load(newg));x,y=rows(load(oldp)),rows(load(newp))
    R(b==graph(load(out/"candidate-npm.json")) and y==rows(load(out/"candidate-physical.json")),"strict actual candidate joint inventory")
    if stage=="image":
        R(a==graph(load(out/"control-npm.json")) and x==rows(load(out/"control-physical.json")) and x.keys()-y.keys()=={O} and not y.keys()-x.keys() and {k for k in y if x[k]!=y[k]}=={T},"exact joint target changes")
    else:R(stage=="restored" and a==b and x==y,"exact recovered topology")
    R(len(b)==2176 and len(y)==1044 and len(ids(y))==919 and sum(v is None for v in b.values())==159,"exact joint counts")
    write(dest,{"stage":stage,"logical_paths":2176,"physical_roots":1044,"identities":919,"empty_records":159,"target_version_changes":1,"target_removed_logical_paths":2,"target_added_logical_paths":1,"target_physical_manifest_changes":1,"target_physical_roots_removed":1,"non_target_graph_differences":0,"non_target_manifest_differences":0,"formal_repair":False})
def make_scope(out,actual,old,dest,label):
    s=scope(load(old));control=scope(load(out/"control-scope.json"))
    R(s.keys()==control.keys() and all(s[k]==control[k] for k in s if k!="merged-intelligence"),"actual restored dual and historical non-intelligence scopes")
    a=rows(load(actual));R(a==rows(load(out/(label+"-physical.json"))),"actual measured "+label)
    s["merged-intelligence"]=ids(a);R(s==scope(load(out/("scope.json" if label=="candidate" else "control-scope.json"))),"exact full scope")
    i=set().union(*s.values());R(len(i)==(2280 if label=="candidate" else 2281),"identity count")
    write(dest,{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(i)]}]})
def scan(out,actual,dest,label):
    i,f=n.m.prior.findings(load(actual));R(i=={tuple(x) for x in load(out/(label+"-identities.json"))} and f=={tuple(x) for x in load(out/(label+"-findings.json"))},"exact independently measured scan")
    old={tuple(x) for x in load(out/"control-findings.json")}
    R((len(i),len(f))==((2280,150) if label=="candidate" else (2281,151)) and old-f==({(*OLD,"GHSA-2g4f-4pwh-qvx6")} if label=="candidate" else set()) and not f-old,"exact scan delta")
    write(dest,{"identities":len(i),"remaining_matches":len(f),"removed":sorted(old-f),"introduced":sorted(f-old),"formal_repair":False})
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="prepare":prepare(*map(pathlib.Path,sys.argv[2:]))
    elif mode in ("verify","scope","scan"):globals()["make_scope" if mode=="scope" else mode](*map(pathlib.Path,sys.argv[2:-1]),sys.argv[-1])
    else:raise ValueError(mode)
