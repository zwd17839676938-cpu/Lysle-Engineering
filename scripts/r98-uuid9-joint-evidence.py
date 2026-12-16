#!/usr/bin/env python3
"""Repair49: authenticated native replay, retained UUID48 control, and actual joint image scope."""
import pathlib,sys,importlib.util,json,hashlib,zipfile,posixpath,shutil
def module(name):
    sp=importlib.util.spec_from_file_location(name,pathlib.Path(__file__).with_name(name+".py"));m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
q=module("r98-uuid8-joint-evidence");n=module("r98-uuid9-native-candidate")
R=q.R;sha=q.sha;load=q.load;write=q.write;graph=q.graph;rows=q.rows;ids=q.ids;scope=q.scope
OLD=("npm","uuid","9.0.1")
F="r98-uuid9-frozen-replay/";N="r98-uuid9-native/";J=q.J+"r98-uuid-joint/"
C={"","node_modules/uuid",*("node_modules/"+k for k in n.p.P)}
def get(z,k):return json.loads(z.read(k))
def prepare(orig,ctx,out):
    ctx.mkdir();out.mkdir();ni=ctx/"native-input";n.prep(orig/"17026456160.zip",ni)
    z=q.archive(orig/"17028091132.zip","137649538d4d6fa2ac9e0f4361716c7a7ff36395eca9858024832d56ff3cfa47",203)
    j=q.archive(orig/"17015474038.zip","1914757b937abb097c4402315b336f5b04f609a64b1ce206aa9c666a50a29e61",453)
    i=q.archive(orig/"17021816739.zip","f58b2675c79d57c8154cef40feaf3643058a9ec5073d537286d8f592e733404c",51)
    for name in z.namelist():
        if name.endswith("SHA256SUMS"):
            seen=set();pre=posixpath.dirname(name)
            for line in z.read(name).decode().splitlines():
                h,k=line.split(maxsplit=1);R(k.startswith("./") and ".." not in pathlib.PurePosixPath(k).parts,"safe inner path")
                k=posixpath.normpath(posixpath.join(pre,k));R(k not in seen and sha(z.read(k))==h,"inner hash "+k);seen.add(k)
            expected={k for k in z.namelist() if k.startswith(pre+"/")} if pre else set(z.namelist())
            excluded={name} if pre else {k for k in expected if k.endswith("SHA256SUMS")}
            R(seen|excluded==expected,"exact hash coverage "+name)
    v=get(z,F+"summary.json");p=get(z,F+"placement-proof.json")
    R(v["explicit_frozen_placement_reconstruction_verified"] and not v["ordinary_frozen_candidate_reinstall_verified"] and v["actual_offline_lifecycle"] and v["actual_original_server_passed"] and v["actual_remaining_matches"]==151,"explicit replay")
    R(p["reference_payloads_unchanged"] and p["ordinary_payload_sources_only"] and p["all_untouched_payloads_equal"] and p["physical_inventory_equal"] and len(p["exact_installed_payloads"])==47 and len(p["removed_extra"])==28 and p["unchanged_package_payload_count"]==994 and p["uuid_cli_links_verified"]==9 and len(p["uuid_cli_link_repairs"])==3 and p["new_dangling_bin_links"]==0,"actual placement")
    a,b=graph(get(j,J+"restored-npm.json")),graph(get(z,F+"candidate-npm.json"))
    R(len(a)==len(b)==2177 and a.keys()==b.keys() and sum(v is None for v in b.values())==159 and graph(get(z,N+"candidate-npm.json"))==b,"exact logical topology")
    R({k for k in a if a[k]!=b[k]}==n.p.DELTA and all(a[k]=="9.0.1" and b[k]=="11.1.1" for k in n.p.DELTA),"six exact target edges")
    old=get(j,J+"restored-physical.json");x,y=rows(old),rows(get(z,F+"candidate-physical.json"))
    extra={"node_modules/protobufjs/node_modules/@protobufjs/utf8","node_modules/@huggingface/transformers/node_modules/@protobufjs/utf8","node_modules/nice-grpc/node_modules/@protobufjs/utf8"}
    R(len(x)==1045 and len(y)==1042 and x.keys()-y.keys()==extra|{""} and y.keys()-x.keys()=={"."},"retain three extra joint roots")
    R(all(x[k]==("@protobufjs/utf8","1.1.1","0487ccf34c45f9a65ebc1cc553a9898df191e3f9cd530bf2aea7ad341c02afdc") for k in extra),"exact extra roots")
    R(x[""][2]=="0e8384de9c2ef21d055c6d92e92f73aba04025c6f75be266ae73db9c1a0f4bb4","actual joint root differs from native")
    e=dict(x)
    for k in C-{""}:e[k]=y[k]
    R(all(e[k]==y[k] for k in y if k!=".") and {k for k in x if x[k]!=e[k]}==C-{""} and len(ids(e))==921,"six nonroot changes; bind joint root later")
    oldscope=scope(load(ni/"control-scope.json"));newscope=scope(get(z,F+"scope.json"))
    R(ids(x)==oldscope["merged-intelligence"] and ids(e)==newscope["merged-intelligence"] and oldscope.keys()==newscope.keys() and all(newscope[k]==(oldscope[k]-{OLD} if k=="merged-intelligence" else oldscope[k]) for k in oldscope),"scope delta")
    control=n.m.prior.findings(get(i,"independent-osv.json"));candidate=n.m.prior.findings(get(z,F+"osv-result.json"))
    R(control==n.m.prior.findings(get(j,J+"osv-result.json")) and candidate==n.m.prior.findings(get(z,N+"osv-result.json"))==n.m.prior.findings(load(ni/"prospective-osv.json")),"three candidate and two control scans")
    R(len(control[0])==2282 and len(candidate[0])==2281 and control[0]-candidate[0]=={OLD} and not candidate[0]-control[0] and len(control[1])==152 and len(candidate[1])==151 and control[1]-candidate[1]=={(*OLD,"GHSA-w5hq-g745-h8pq")} and not candidate[1]-control[1],"exact scan delta")
    proof=get(z,N+"patch-proof.json");R(proof["actual_native_graft"] and proof["non_target_tree_equal"] and proof["non_target_lock_bytes_equal"] and proof["previous_nested_uuid_payloads_unchanged"] and len(proof["target_cli_links"])==6,"actual native patch")
    for k in ("original.lock","candidate.lock"):shutil.copyfile(ni/k,ctx/k)
    R(sha((ctx/"original.lock").read_bytes())==proof["original_lock_sha256"] and sha((ctx/"candidate.lock").read_bytes())==proof["candidate_lock_sha256"] and z.read(N+"candidate.lock")== (ctx/"candidate.lock").read_bytes(),"exact lock")
    def extract(files,d):
        d.mkdir()
        for k,(b,mode) in files.items():
            p=d/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(mode)
    for ver,label in (("9.0.1","old-target"),("11.1.1","new-target")):
        rec,files=n.package(ni,"uuid",ver);extract(files,ctx/label)
    for a,edit in enumerate(proof["parent_edits"]):
        rec,files=n.package(ni,edit["parent"],edit["version"]);extract(files,ctx/("parent-"+str(a)))
        arc=(ni/edit["local_archive"]).read_bytes();R(sha(arc)==edit["local_sha256"],"local archive")
        (ctx/edit["local_archive"]).write_bytes(arc);mf=n.m.members(arc)["package.json"][0];R(sha(mf)==edit["candidate_manifest_sha256"],"local manifest");(ctx/("parent-"+str(a)+".json")).write_bytes(mf)
    proof["target_paths"]=["node_modules/uuid"];write(ctx/"proof.json",proof)
    write(out/"control-physical.json",old);write(out/"candidate-physical.json",{"rows":[{"path":k,"name":v[0],"version":v[1],"manifest_sha256":v[2]} for k,v in sorted(e.items())],"gaps":[]})
    write(out/"control-npm.json",get(j,J+"restored-npm.json"));write(out/"candidate-npm.json",get(z,F+"candidate-npm.json"))
    write(out/"control-scope.json",{k:sorted(v) for k,v in oldscope.items()});write(out/"scope.json",{k:sorted(v) for k,v in newscope.items()})
    for label,v in (("control",control),("candidate",candidate)):
        write(out/(label+"-identities.json"),sorted(v[0]));write(out/(label+"-findings.json"),sorted(v[1]))
    for label in ("original","candidate"):
        for suffix in ("-probe.json","-uuid8-probe.json"):
            R(z.read(F+label+suffix)==z.read(N+label+suffix),"actual replay consumer equality")
            (out/(label+suffix)).write_bytes(z.read(F+label+suffix))
    (out/"accepted48-joint-probe.json").write_bytes(j.read(J+"candidate-probe.json"))
def bind(ctx,out,root):
    raw=root.read_bytes();p=load(ctx/"proof.json");a=rows(load(out/"control-physical.json"))
    R(sha(raw)==a[""][2],"actual accepted48 joint root digest")
    new=n.p.adapt(raw,"^9.0.0")
    (ctx/"original-joint-package.json").write_bytes(raw);(ctx/"candidate-joint-package.json").write_bytes(new)
    p.update({"original_joint_root_sha256":sha(raw),"candidate_joint_root_sha256":sha(new)});write(ctx/"proof.json",p)
    v=load(out/"candidate-physical.json")
    for row in v["rows"]:
        if row["path"]=="":row["manifest_sha256"]=sha(new)
    write(out/"candidate-physical.json",v)
def verify(out,oldg,oldp,newg,newp,dest,stage):
    a,b=graph(load(oldg)),graph(load(newg));x,y=rows(load(oldp)),rows(load(newp))
    R(b==graph(load(out/"candidate-npm.json")) and y==rows(load(out/"candidate-physical.json")),"strict candidate joint inventory")
    if stage=="image":R(a==graph(load(out/"control-npm.json")) and x==rows(load(out/"control-physical.json")) and x.keys()==y.keys() and {k for k in x if x[k]!=y[k]}==C,"seven exact manifest changes")
    else:R(stage=="restored" and a==b and x==y,"exact recovered topology")
    R(len(b)==2177 and len(y)==1045 and len(ids(y))==921 and sum(v is None for v in b.values())==159,"exact joint counts")
    write(dest,{"stage":stage,"logical_paths":2177,"physical_roots":1045,"identities":921,"empty_records":159,"target_logical_changes":6,"target_physical_manifest_changes_including_root":7,"non_target_graph_differences":0,"non_target_manifest_differences":0,"formal_repair":False})
def make_scope(out,actual,old,dest,label):
    s=scope(load(old));control=scope(load(out/"control-scope.json"))
    R(s==control,"actual retained48 scope")
    a=rows(load(actual));R(a==rows(load(out/(label+"-physical.json"))),"actual measured "+label)
    s["merged-intelligence"]=ids(a);R(s==scope(load(out/("scope.json" if label=="candidate" else "control-scope.json"))),"exact full scope")
    i=set().union(*s.values());R(len(i)==(2281 if label=="candidate" else 2282),"identity count")
    write(dest,{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(i)]}]})
def scan(out,actual,dest,label):
    i,f=n.m.prior.findings(load(actual));R(i=={tuple(x) for x in load(out/(label+"-identities.json"))} and f=={tuple(x) for x in load(out/(label+"-findings.json"))},"exact independently measured scan")
    old={tuple(x) for x in load(out/"control-findings.json")}
    R((len(i),len(f))==((2281,151) if label=="candidate" else (2282,152)) and old-f==({(*OLD,"GHSA-w5hq-g745-h8pq")} if label=="candidate" else set()) and not f-old,"exact scan delta")
    write(dest,{"identities":len(i),"remaining_matches":len(f),"removed":sorted(old-f),"introduced":sorted(f-old),"formal_repair":False})
if __name__=="__main__":
    mode=sys.argv[1]
    if mode in ("prepare","bind"):globals()[mode](*map(pathlib.Path,sys.argv[2:]))
    elif mode in ("verify","scope","scan"):globals()["make_scope" if mode=="scope" else mode](*map(pathlib.Path,sys.argv[2:-1]),sys.argv[-1])
    else:raise ValueError(mode)
