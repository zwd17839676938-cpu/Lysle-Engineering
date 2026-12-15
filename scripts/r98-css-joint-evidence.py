#!/usr/bin/env python3
"""Bind a separate CSS joint image to exact accepted repair45 and native46 evidence.
No formal promotion; the original diff and KaTeX controls remain distinct."""
import pathlib,sys,json,importlib.util
def mod(name):
    s=importlib.util.spec_from_file_location(name,pathlib.Path(__file__).with_name(name+".py"))
    x=importlib.util.module_from_spec(s);s.loader.exec_module(x);return x
m=mod("r98-css-what-native-candidate");R=m.R
d=mod("r98-diff-joint-evidence")
P=m.prior.E;J=P+"r98-diff-joint/";K=P+"r98-katex-joint/"
N="r98-css-native/"
def read(z,n):return m.prior.load(z,n)
def rows(raw):return d.physical(raw,len(raw["rows"]))
def prep(orig,ctx,out):
    ctx.mkdir();out.mkdir()
    n=m.prior.verify_archive(orig/"16941945850.zip",3463426,"b0b104ebc3cc89f0a4a09416e1198543f2df5a4dc1cb3b8ceac01e846b7a1d15",100,None)
    j=m.prior.verify_archive(orig/"16928720334.zip",4647775,"8f4415180c8fb24ce7f24ed3fae9d8f3bc1294d9ddebc060e2ec1a6242d43d39",348,None)
    f=m.prior.verify_archive(orig/"16929644274.zip",54531,"2bf79cd88ce3a40ae81285d822120c20f60b559dcc2521ee69b5d95bb652cb52",16,15)
    replay=m.prior.verify_archive(orig/"16943075627.zip",849125,"4d9f42ce975a4deb6adf27909922f4d9b0f7d07b1990ea1ae084e71a875915a6",36,35)
    q=read(replay,"replay-verdict.json");R(q["explicit_historical_layout_replay_passed"] and not q["direct_frozen_gate_passed"] and q["actual_logical_paths"]==2177 and q["actual_physical_roots"]==1042 and q["actual_identities"]==922 and q["original_empty_records"]==159 and q["non_target_graph_differences"]==q["non_target_manifest_differences"]==0,"actual complete frozen layout replay")
    R(d.graph(read(replay,"replayed-npm.json"))==d.graph(read(n,N+"candidate-npm.json")) and rows(read(replay,"replayed-physical.json"))==rows(read(n,N+"candidate-physical.json")),"independent actual replay graph and inventory")
    R(m.prior.findings(read(replay,"osv-result.json"))==m.prior.findings(read(n,N+"osv-result.json")) and read(replay,"replayed-probe.json")==read(n,N+"candidate-probe.json"),"actual independent replay scan and consumer")
    p=read(n,N+"patch-proof.json");R(read(n,N+"summary.json")["native_candidate_gate"],"native candidate passed")
    old=d.graph(read(j,J+"restored-npm.json"));new=d.graph(read(n,N+"candidate-npm.json"))
    R(len(old)==len(new)==2177 and old.keys()==new.keys() and {k for k in old if old[k]!=new[k]}=={k for k in old if k[-1]=="css-what" and old[k]=="6.1.0"} and sum(old[k]!=new[k] for k in old)==2 and all(new[k]=="8.1.0" for k in old if old[k]!=new[k]),"exact CSS graph delta")
    R(sum(v is None for v in old.values())==159 and {k for k,v in old.items() if v is None}=={k for k,v in new.items() if v is None},"original empty paths")
    control=rows(read(j,J+"restored-physical.json"));native=rows(read(n,N+"candidate-physical.json"))
    R(len(control)==1045 and len(native)==1042 and len(control.keys()-native.keys())==3,"distinct joint roots")
    targets={"node_modules/css-what",*(f"node_modules/{name}" for name in m.P)}
    expected=dict(control)
    for k in targets:expected[k]=native[k]
    R(all(expected[k]==native[k] for k in native if k!=".") and {k for k in control if control[k]!=expected[k]}==targets and len(d.ids(expected))==922,"exact joint physical delta")
    oldscope=read(j,K+"restored/scope.json");scope=read(n,N+"scope.json")
    R(oldscope.keys()==scope.keys(),"scope keys")
    for k in scope:
        a={tuple(x) for x in oldscope[k]};b={tuple(x) for x in scope[k]};R(b==((a-{m.OLD})|{m.NEW}) if k=="merged-intelligence" else a==b,"exact scope delta "+k)
    before,of=m.prior.findings(read(j,K+"restored/osv-result.json"));after,nf=m.prior.findings(read(n,N+"osv-result.json"))
    R(len(before)==len(after)==2283 and len(of)==159 and len(nf)==156 and of-nf=={x for x in of if x[:3]==m.OLD} and len(of-nf)==3 and not nf-of,"exact native scan delta")
    oldlock=n.read("diff-candidate.lock");newlock=n.read(N+"candidate.lock")
    R(m.sha(oldlock)==p["original_lock_sha256"] and m.sha(newlock)==p["candidate_lock_sha256"],"native lock digests")
    (ctx/"original.lock").write_bytes(oldlock);(ctx/"candidate.lock").write_bytes(newlock)
    recs=read(f,"publisher-records.json");cache=ctx/"publisher";cache.mkdir()
    specs=[("css-what","6.1.0","old-target"),("css-what","8.1.0","new-target"),*((k,v,k) for k,v in m.P.items())]
    for name,v,dest in specs:
        r=m.pub.fetch(name,v,cache);R(r==recs[name+"@"+v],"authenticated exact fixture publisher")
        files=m.members((cache/(name+"-"+v+".tgz")).read_bytes());q=ctx/dest;q.mkdir()
        for k,(raw,mode) in files.items():
            z=q/k;z.parent.mkdir(parents=True,exist_ok=True);z.write_bytes(raw);z.chmod(mode)
        if name in m.P:
            x=next(x for x in p["local_parents"] if x["name"]==name);raw,mode=files["package.json"]
            new,count=m.re.subn(rb'("css-what"\s*:\s*)"\^6\.1\.0"',lambda a:a[1]+b'"8.1.0"',raw)
            R(count==1 and m.sha(new)==x["candidate_manifest_sha256"],"exact local parent")
            (ctx/(name+".manifest.json")).write_bytes(new)
            files["package.json"]=(new,mode);archive=m.tar(files);R(m.sha(archive)==x["local_sha256"] and m.integrity(archive)==x["local_integrity"],"exact local parent archive")
            (ctx/pathlib.Path(x["local_archive"]).name).write_bytes(archive)
    m.write(ctx/"proof.json",p)
    m.write(out/"control-physical.json",{"rows":[{"path":k,"name":v[0],"version":v[1],"manifest_sha256":v[2]} for k,v in sorted(control.items())],"gaps":[]})
    m.write(out/"image-physical.json",{"rows":[{"path":k,"name":v[0],"version":v[1],"manifest_sha256":v[2]} for k,v in sorted(expected.items())],"gaps":[]})
    (out/"control-npm.json").write_bytes(j.read(J+"restored-npm.json"))
    (out/"actual-npm.json").write_bytes(n.read(N+"candidate-npm.json"))
    (out/"physical-inventory.json").write_bytes(n.read(N+"candidate-physical.json"))
    m.write(out/"combined-identity-input.json",scope);m.write(out/"control-scope.json",oldscope)
    m.write(out/"findings.json",sorted(nf));m.write(out/"baseline-findings.json",sorted(of));m.write(out/"expected.json",sorted(after))
    (out/"candidate-probe.json").write_bytes(n.read(N+"candidate-probe.json"))
    (out/"original-probe.json").write_bytes(n.read(N+"original-probe.json"))
def compare(expected,bg,bi,ag,ai,out,live):
    a,b=d.graph(m.read(bg)),d.graph(m.read(ag));x,y=rows(m.read(bi)),rows(m.read(ai))
    R(b==d.graph(m.read(expected/"actual-npm.json")) and y==rows(m.read(expected/"image-physical.json")),"strict candidate joint graph and physical inventory")
    if live:R(a==b and x==y,"exact recovered graph and physical inventory")
    else:
        R(a==d.graph(m.read(expected/"control-npm.json")) and x==rows(m.read(expected/"control-physical.json")),"actual accepted intelligence control")
        R(a.keys()==b.keys() and sum(a[k]!=b[k] for k in a)==2 and {k for k in a if a[k]!=b[k]}=={k for k in a if k[-1]=="css-what" and a[k]=="6.1.0"} and x.keys()==y.keys() and {k for k in x if x[k]!=y[k]}=={"node_modules/css-what",*(f"node_modules/{n}" for n in m.P)},"only exact CSS target and two parent records")
    R(len(b)==2177 and len(y)==1045 and len(d.ids(y))==922,"actual joint counts")
    m.write(out,{"actual_paths":2177,"physical_roots":1045,"app_identities":922,"strict_non_target_graph_differences":0,"only_target_and_two_local_parent_manifests_changed":True,"exact_actual_candidate_manifests":True,"after_recovery":live,"formal_repair":False})
def scope(expected,actual,red,out):
    s={k:{tuple(x) for x in v} for k,v in m.read(expected/"combined-identity-input.json").items()}
    ctrl={k:{tuple(x) for x in v} for k,v in m.read(red).items()}
    R(ctrl=={k:{tuple(x) for x in v} for k,v in m.read(expected/"control-scope.json").items()},"actual prior Node-RED scope")
    i=d.ids(rows(m.read(actual)));R(i==s["merged-intelligence"] and len(i)==922,"actual restored intelligence inventory")
    for k in s:
        if k!="merged-intelligence":R(s[k]==ctrl[k],"all other actual scope retained")
    ids=set().union(*s.values());R(ids=={tuple(x) for x in m.read(expected/"expected.json")} and len(ids)==2283,"complete scope")
    m.write(out,{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ids)]}]})
def scan(expected,actual,out):
    ids,fs=m.prior.findings(m.read(actual));old={tuple(x) for x in m.read(expected/"baseline-findings.json")}
    R(ids=={tuple(x) for x in m.read(expected/"expected.json")} and fs=={tuple(x) for x in m.read(expected/"findings.json")} and len(fs)==156 and len(old-fs)==3 and not fs-old,"actual same snapshot scan exact")
    m.write(out,{"identities":len(ids),"remaining_matches":len(fs),"removed":sorted(old-fs),"introduced":sorted(fs-old),"same_snapshot":True,"formal_repair":False})
if __name__=="__main__":
    mode=sys.argv[1];p=list(map(pathlib.Path,sys.argv[2:]))
    if mode=="prepare":prep(*p)
    elif mode in ("image","live"):compare(*p,live=mode=="live")
    elif mode=="scope":scope(*p)
    elif mode=="scan":scan(*p)
    else:raise ValueError(mode)
