#!/usr/bin/env python3
"""Bind a separate UUID8 joint image and actual recovered scope to accepted47 and hardened replay."""
import pathlib,sys,json,hashlib,zipfile,importlib.util,shutil,re
def R(x,msg):
    if not x:raise RuntimeError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def load(p):return json.loads(p.read_bytes())
def write(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2)+"\n")
def graph(x):
    out={}
    def walk(v,p=()):
        R(not v.get("problems") and not v.get("invalid"),"invalid graph")
        for n,c in (v.get("dependencies") or {}).items():
            k=p+(n,);R(k not in out,"duplicate graph");out[k]=c.get("version");walk(c,k)
    walk(x);return out
def rows(x):
    R(not x["gaps"],"inventory gaps")
    a={r["path"]:(r["name"],r["version"],r["manifest_sha256"]) for r in x["rows"]}
    R(len(a)==len(x["rows"]),"duplicate physical root");return a
def ids(a):return {("npm",v[0],v[1]) for v in a.values()}
def scope(x):return {k:{tuple(t) for t in v} for k,v in x.items()}
OLD=("npm","uuid","8.3.2");NEW=("npm","uuid","11.1.1")
P=("exceljs","@azure/msal-node","uuid-apikey")
T={"node_modules/"+n+"/node_modules/uuid" for n in P}
C=T|{"node_modules/"+n for n in P}
F="r98-uuid8-frozen-replay/"
J="Lysle-Engineering/Lysle-Engineering/r26-source-evidence/"
def archive(p,digest,count):
    R(sha(p.read_bytes())==digest,"exact ZIP digest "+str(p))
    z=zipfile.ZipFile(p);R(len(z.namelist())==count and len(set(z.namelist()))==count and z.testzip() is None,"ZIP integrity")
    return z
def prepare(orig,ctx,out,program):
    spec=importlib.util.spec_from_file_location("native48",program);n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
    out.mkdir();ctx.mkdir()
    n.prep(orig,ctx/"native-input")
    ni=ctx/"native-input"
    z=archive(orig/"17006964093.zip","2b16d364399c9baf2027f1d4e89f23fd43b82f531eec3d1e690a5dbfc1333a2a",146)
    j=archive(orig/"16952445250.zip","869f4d32990e55e2189c9e3cc50fc985efd32ba60483811b5c9d5e21f15fc807",432)
    for name in z.namelist():
        if name.endswith("SHA256SUMS"):
            prefix=name.rsplit("/",1)[0]+"/" if "/" in name else ""
            for line in z.read(name).decode().splitlines():
                h,k=line.split(maxsplit=1);R(k.startswith("./") and ".." not in pathlib.PurePosixPath(k).parts and sha(z.read(prefix+k[2:]))==h,"inner hash "+name)
    def get(a,b):return json.loads(a.read(b))
    q=get(z,F+"summary.json");v=get(z,F+"placement-proof.json")
    R(q["explicit_frozen_placement_reconstruction_verified"] and not q["ordinary_frozen_candidate_reinstall_verified"] and q["actual_original_server_passed"] and q["actual_remaining_matches"]==152,"hardened replay")
    R(v["reference_payloads_unchanged"] and v["ordinary_payload_sources_only"] and v["all_untouched_payloads_equal"] and v["physical_inventory_equal"] and len(v["exact_installed_payloads"])==44 and len(v["removed_extra"])==28 and v["unchanged_package_payload_count"]==997 and v["new_dangling_bin_links"]==0,"actual placement")
    oldgraph=get(j,J+"r98-css-joint/restored-npm.json");newgraph=get(z,F+"candidate-npm.json")
    a,b=graph(oldgraph),graph(newgraph)
    R(len(a)==len(b)==2177 and a.keys()==b.keys() and sum(v is None for v in a.values())==159,"exact joint graph")
    delta={k for k in a if a[k]!=b[k]}
    R(delta=={chain+("uuid",) for chain in n.f.CHAINS} and all(a[k]=="8.3.2" and b[k]=="11.1.1" for k in delta),"only three target edges")
    old=get(j,J+"r98-css-joint/restored-physical.json");native=get(z,F+"candidate-physical.json");x,y=rows(old),rows(native)
    extra={"node_modules/protobufjs/node_modules/@protobufjs/utf8","node_modules/@huggingface/transformers/node_modules/@protobufjs/utf8","node_modules/nice-grpc/node_modules/@protobufjs/utf8"}
    R(len(x)==1045 and len(y)==1042 and x.keys()-y.keys()==extra|{""} and y.keys()-x.keys()=={"."},"exact historical joint placement")
    R(all(x[k]==(" @protobufjs/utf8".strip(),"1.1.1","0487ccf34c45f9a65ebc1cc553a9898df191e3f9cd530bf2aea7ad341c02afdc") for k in extra),"retained three UTF8 roots")
    e=dict(x)
    for k in C:e[k]=y[k]
    R(all(e[k]==y[k] for k in y if k!=".") and {k for k in x if x[k]!=e[k]}==C and len(ids(e))==922,"exact six physical changes")
    oldscope=scope(get(j,J+"r98-css-dual-joint/scope.json"));newscope=scope(get(z,F+"scope.json"))
    R(oldscope.keys()==newscope.keys() and all(newscope[k]==((oldscope[k]-{OLD})|{NEW}) if k=="merged-intelligence" else newscope[k]==oldscope[k] for k in oldscope),"exact full scope")
    R(ids(e)==newscope["merged-intelligence"],"actual joint candidate identities")
    control=n.m.prior.findings(get(j,J+"r98-css-dual-joint/osv-result.json"));candidate=n.m.prior.findings(get(z,F+"osv-result.json"))
    R(len(control[0])==len(candidate[0])==2282 and len(control[1])==153 and len(candidate[1])==152 and control[1]-candidate[1]=={("npm","uuid","8.3.2","GHSA-w5hq-g745-h8pq")} and not candidate[1]-control[1],"exact scan delta")
    proof=get(z,F+"patch-proof.json");R(set(proof["target_paths"])==T and proof["non_target_tree_equal"] and proof["non_target_lock_bytes_equal"],"actual native patch")
    (ctx/"original.lock").write_bytes((ni/"original.lock").read_bytes());(ctx/"candidate.lock").write_bytes(z.read("r98-uuid8-native/candidate.lock"))
    R(sha((ctx/"original.lock").read_bytes())==proof["original_lock_sha256"] and sha((ctx/"candidate.lock").read_bytes())==proof["candidate_lock_sha256"],"lock proof")
    def extract(files,d):
        d.mkdir()
        for k,(b,mode) in files.items():
            p=d/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);p.chmod(mode)
    for ver,label in (("8.3.2","old-target"),("11.1.1","new-target")):
        rec,files=n.package(ni,"uuid",ver);extract(files,ctx/label)
    for i,edit in enumerate(proof["parent_edits"]):
        name=edit["parent"];rec,files=n.package(ni,name,edit["version"]);extract(files,ctx/("parent-"+str(i)))
        arc=(ni/edit["local_archive"]).read_bytes();R(sha(arc)==edit["local_sha256"],"exact local archive")
        (ctx/edit["local_archive"]).write_bytes(arc);mf=n.m.members(arc)["package.json"][0];R(sha(mf)==edit["candidate_manifest_sha256"],"exact local parent")
        (ctx/("parent-"+str(i)+".json")).write_bytes(mf)
    write(ctx/"proof.json",proof)
    write(out/"control-physical.json",old);write(out/"candidate-physical.json",{"rows":[{"path":k,"name":v[0],"version":v[1],"manifest_sha256":v[2]} for k,v in sorted(e.items())],"gaps":[]})
    write(out/"control-npm.json",oldgraph);write(out/"candidate-npm.json",newgraph)
    write(out/"control-scope.json",{k:sorted(v) for k,v in oldscope.items()});write(out/"scope.json",{k:sorted(v) for k,v in newscope.items()})
    write(out/"control-findings.json",sorted(control[1]));write(out/"candidate-findings.json",sorted(candidate[1]));write(out/"candidate-identities.json",sorted(candidate[0]))
    for label in ("original","candidate"):(out/(label+"-probe.json")).write_bytes(z.read(F+label+"-probe.json"))
def verify(expected,oldg,oldp,newg,newp,out,stage):
    a,b=graph(load(oldg)),graph(load(newg));x,y=rows(load(oldp)),rows(load(newp))
    R(b==graph(load(expected/"candidate-npm.json")) and y==rows(load(expected/"candidate-physical.json")),"strict candidate joint graph and physical inventory")
    if stage=="image":
        R(a==graph(load(expected/"control-npm.json")) and x==rows(load(expected/"control-physical.json")) and x.keys()==y.keys() and {k for k in x if x[k]!=y[k]}==C,"exact accepted control and six changes")
    else:R(stage=="restored" and a==b and x==y,"exact recovered topology")
    R(len(b)==2177 and len(y)==1045 and len(ids(y))==922 and sum(v is None for v in b.values())==159,"joint exact counts")
    write(out,{"stage":stage,"logical_paths":2177,"physical_roots":1045,"identities":922,"empty_records":159,"target_logical_changes":3,"target_physical_manifest_changes":6,"non_target_graph_differences":0,"non_target_manifest_differences":0,"formal_repair":False})
def make_scope(expected,actual,control,out):
    s=scope(load(control));old=scope(load(expected/"control-scope.json"));R(s==old,"actual restored dual scope control")
    a=rows(load(actual));R(a==rows(load(expected/"candidate-physical.json")),"actual recovered candidate inventory")
    s["merged-intelligence"]=ids(a);R(s==scope(load(expected/"scope.json")),"exact full measured scope")
    i=set().union(*s.values());R(len(i)==2282,"full identities")
    write(out,{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(i)]}]})
def scan(expected,actual,out,program):
    spec=importlib.util.spec_from_file_location("native48",program);n=importlib.util.module_from_spec(spec);spec.loader.exec_module(n)
    i,f=n.m.prior.findings(load(actual));old={tuple(x) for x in load(expected/"control-findings.json")}
    R(i=={tuple(x) for x in load(expected/"candidate-identities.json")} and f=={tuple(x) for x in load(expected/"candidate-findings.json")} and len(i)==2282 and len(f)==152 and old-f=={("npm","uuid","8.3.2","GHSA-w5hq-g745-h8pq")} and not f-old,"actual exact scan")
    write(out,{"identities":2282,"remaining_matches":152,"removed":sorted(old-f),"introduced":sorted(f-old),"formal_repair":False})
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="prepare":prepare(*map(pathlib.Path,sys.argv[2:]))
    elif mode=="verify":verify(*map(pathlib.Path,sys.argv[2:-1]),sys.argv[-1])
    elif mode=="scope":make_scope(*map(pathlib.Path,sys.argv[2:]))
    elif mode=="scan":scan(*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError(mode)
