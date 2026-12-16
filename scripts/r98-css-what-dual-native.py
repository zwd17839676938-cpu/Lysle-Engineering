#!/usr/bin/env python3
"""Stage and verify full dual-scope candidate on independent copied roots.
Baseline graphs and exact physical manifests must survive, except CSS target/parents.
Actual freeze and runtime gates are separate from fixture success."""
import pathlib,sys,importlib.util,json,hashlib,copy,os,shutil
s=importlib.util.spec_from_file_location("fixture",pathlib.Path(__file__).with_name("r98-css-what-dual-consumer.py"))
f=importlib.util.module_from_spec(s);s.loader.exec_module(f);m=f.m;R=m.R
E=m.prior.E;OLD=f.OLD;NEW=f.NEW
def prep(orig,out,ctx):
    out.mkdir();ctx.mkdir()
    j=m.prior.verify_archive(orig/"16947426641.zip",5354194,"002d29cab66b296d630a3826d5405453985a10a6132763112fe01a02ca9c2d30",370,None)
    i=m.prior.verify_archive(orig/"16946782659.zip",347513,"2964009bdf6b18d2057bde7d0430f3bd0257250bfea96a9d9a3893c6db90a8ba",23,22)
    v=m.prior.verify_archive(orig/"16945914706.zip",106046,"c54fd0017e88f5c5cb7b9fcfbd9b74b0664e0cdce9945d2e75fa467216fa4a2c",20,19)
    r=m.prior.verify_archive(orig/"16947643768.zip",472995,"3ea2a2963cf5be36d1a09b09e56a845a59eff135feb88b003992c8fe6119e507",14,13)
    R(m.prior.load(v,"fixture-verdict.json")["both_actual_consumer_fixtures_passed"],"actual dual consumer prerequisite")
    ids,fs=m.prior.findings(m.prior.load(i,"independent-osv.json"));scope=m.prior.load(r,"baseline-scope.json")
    R(ids=={tuple(x) for v in scope.values() for x in v} and len(ids)==2283 and len(fs)==156,"exact accepted46 raw scope")
    R((ids,fs)==m.prior.findings(m.prior.load(j,E+"r98-css-joint/restored-osv-result.json")),"actual recovered scan")
    m.write(out/"control-scope.json",scope);m.write(out/"control-findings.json",sorted(fs))
    for label,graph,lock in [("red",E+"r98-katex-joint/restored/actual-native-npm.json",E+"r98-katex-joint/restored/candidate-package-lock.json"),("ren",E+"r55-renovate/deployed-native-npm.json",E+"r34-evolution/renovate-package-lock.json")]:
        (ctx/(label+"-graph.json")).write_bytes(j.read(graph));(ctx/(label+"-lock.json")).write_bytes(j.read(lock))
    (ctx/"red-physical.json").write_bytes(j.read(E+"r98-katex-joint/restored/actual-physical.json"))
    for name in v.namelist():
        if name.endswith(".tgz") or name in ("fixture-verdict.json","publisher-records.json","red-original-probe.json","red-candidate-probe.json","ren-original-probe.json","ren-candidate-probe.json"):
            (ctx/name).write_bytes(v.read(name))
    specs={("css-what","6.2.2"),("css-what","8.1.0")} | {(name,v) for entries in f.P.values() for name,(v,_) in entries.items()}
    for name,version in sorted(specs):
        rec=m.pub.fetch(name,version,ctx)
        R(rec==m.read(ctx/"publisher-records.json")[name+"@"+version],"exact fixture publisher "+name)
def physical(root,label,ctx):
    # The original Node-RED workspace has six measured source fixtures. The
    # Renovate tool root has no package identity: inventory its real installed packages.
    fixtures={}
    if label=="red":
        fixtures={x["path"]:x for x in m.read(ctx/"red-physical.json")["exact_source_fixture_exclusions"]}
    rows={};excluded={}
    for d,dirs,files in os.walk(root,followlinks=False):
        dirs.sort();q=pathlib.Path(d);parts=q.relative_to(root).parts
        if "package.json" not in files:continue
        if not (label=="red" and not parts or len(parts)>=2 and parts[-2]=="node_modules" or len(parts)>=3 and parts[-3]=="node_modules" and parts[-2].startswith("@")):continue
        p=q/"package.json";R(not p.is_symlink(),"no package manifest symlinks")
        a=m.read(p);k=q.relative_to(root).as_posix()
        R(a.get("name") and a.get("version") and k not in rows,"exact physical identity "+k)
        x={"path":k,"name":a["name"],"version":a["version"],"manifest_sha256":m.fs(p)}
        if k in fixtures:
            R(x==fixtures[k],"exact retained source fixture");excluded[k]=x
        else:rows[k]=x
    R(excluded==fixtures,"all original source fixture records retained")
    return rows
def stage(root,ctx,out,label):
    p=out/label;p.mkdir()
    lock=m.read(root/"package-lock.json");original=copy.deepcopy(lock);pkgs=lock["packages"]
    R((root/"package-lock.json").read_bytes()==(ctx/(label+"-lock.json")).read_bytes(),"exact accepted frozen lock "+label)
    # The actual original graph is measured before this command by the workflow.
    a=m.graph((out/(label+"-control-npm.json")).read_bytes());b=m.graph((ctx/(label+"-graph.json")).read_bytes())
    R(a==b and len(a)==(1715 if label=="red" else 1208),"exact accepted logical graph "+label)
    before=physical(root,label,ctx)
    if label=="red":R(before=={x["path"]:x for x in m.read(ctx/"red-physical.json")["rows"]} and len(before)==1013,"original full Node-RED physical inventory")
    baseline=m.read(out/"control-scope.json");scope="Node-RED native archive" if label=="red" else "Renovate native archive"
    R(m.ids(before)=={tuple(x) for x in baseline[scope]},"actual original physical identities "+label)
    m.write(p/"control-physical.json",before)
    rec=m.read(ctx/"publisher-records.json");proof=m.read(ctx/"fixture-verdict.json")["scopes"][label];local=root/"r98-local";local.mkdir(exist_ok=True)
    target=pkgs["node_modules/css-what"]
    R(target["version"]=="6.2.2" and target["integrity"]==rec["css-what@6.2.2"]["integrity"],"exact target original lock")
    R({k for k in pkgs if k.endswith("/css-what")}=={"node_modules/css-what"},"single target lock")
    R({k for k,x in pkgs.items() if "css-what" in x.get("dependencies",{})}=={"node_modules/"+k for k in f.P[label]},"all incoming selectors")
    raw=(ctx/"css-what-6.2.2.tgz").read_bytes();m.original_package(root/"node_modules/css-what",m.members(raw))
    changes={}
    for x in proof["parent_edits"]:
        name=x["parent"];k="node_modules/"+name;v=x["version"];r=rec[name+"@"+v]
        R(pkgs[k]["version"]==v and pkgs[k]["integrity"]==r["integrity"] and pkgs[k]["dependencies"]["css-what"]==x["selector_before"],"original parent lock")
        R(before[k]["manifest_sha256"]==x["original_manifest_sha256"],"original installed parent manifest")
        m.original_package(root/k,m.members((ctx/(name+"-"+v+".tgz")).read_bytes()))
        arc=(ctx/x["local_archive"]).read_bytes();R(m.sha(arc)==x["local_sha256"] and m.integrity(arc)==x["local_integrity"],"exact proven local tar")
        files=m.members(arc);R(m.sha(files["package.json"][0])==x["candidate_manifest_sha256"],"exact local manifest")
        rel="r98-local/"+x["local_archive"];(root/rel).write_bytes(arc)
        pkgs[k]["resolved"]="file:"+rel;pkgs[k]["integrity"]=x["local_integrity"];pkgs[k]["dependencies"]["css-what"]="8.1.0"
        changes[k]=dict(before[k],manifest_sha256=x["candidate_manifest_sha256"])
    nr=rec["css-what@8.1.0"];nm=nr["manifest"];old=rec["css-what@6.2.2"]["manifest"]
    for field in ("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies","license"):
        R((nm.get(field) or {})==(old.get(field) or {}),"unchanged target closure "+field)
    for field in ("engines","funding"):R(target[field]==old[field],"exact original target lock metadata")
    target.update(version="8.1.0",resolved=nr["url"],integrity=nr["integrity"],engines=nm["engines"],funding=nm["funding"])
    changes["node_modules/css-what"]=dict(before["node_modules/css-what"],version="8.1.0",manifest_sha256=m.sha(m.members((ctx/"css-what-8.1.0.tgz").read_bytes())["package.json"][0]))
    inverse=copy.deepcopy(lock)
    for k in changes:inverse["packages"][k]=original["packages"][k]
    R(inverse==original,"all non-target lock values retained")
    rootsha=m.fs(root/"package.json");m.write(root/"package-lock.json",lock)
    m.write(p/"expected-physical.json",dict(before,**changes))
    m.write(p/"stage.json",{"label":label,"root_sha256":rootsha,"candidate_lock_sha256":m.fs(root/"package-lock.json"),"original_lock_sha256":m.fs(ctx/(label+"-lock.json")),"changed_physical_paths":sorted(changes),"formal_repair":False})
    shutil.copyfile(root/"package-lock.json",p/"candidate-package-lock.json")
    shutil.copyfile(root/"package.json",p/"candidate-package.json")
def verify(root,ctx,out,label):
    p=out/label;v=m.read(p/"stage.json")
    R(m.fs(root/"package.json")==v["root_sha256"] and m.fs(root/"package-lock.json")==v["candidate_lock_sha256"],"frozen inputs unchanged")
    a=m.graph((out/(label+"-control-npm.json")).read_bytes());b=m.graph((p/"actual-npm.json").read_bytes())
    delta={k for k,v in a.items() if k[-1]=="css-what" and v=="6.2.2"}
    R(len(delta)==(2 if label=="red" else 1) and b=={k:("8.1.0" if k in delta else v) for k,v in a.items()},"exact native graph delta "+label)
    actual=physical(root,label,ctx);expected=m.read(p/"expected-physical.json")
    m.write(p/"actual-physical.json",actual)
    diff=[k for k in sorted(actual.keys()|expected.keys()) if actual.get(k)!=expected.get(k)]
    m.write(p/"physical-delta.json",diff);R(not diff,"exact native physical manifest delta "+label)
    proof=m.read(ctx/"fixture-verdict.json")["scopes"][label]
    for x in proof["parent_edits"]:
        arc=(root/"r98-local"/x["local_archive"]).read_bytes();R(m.sha(arc)==x["local_sha256"],"retained local archives")
        m.original_package(root/"node_modules"/x["parent"],m.members(arc))
    m.original_package(root/"node_modules/css-what",m.members((ctx/"css-what-8.1.0.tgz").read_bytes()))
    for stage in ("original","candidate"):
        x=m.read(p/(stage+"-probe.json"));y=m.read(ctx/(label+"-"+stage+"-probe.json"))
        R(x==y,"exact actual full consumer result")
    scope="Node-RED native archive" if label=="red" else "Renovate native archive";old={tuple(x) for x in m.read(out/"control-scope.json")[scope]}
    R(m.ids(actual)==(old-{OLD})|{NEW},"actual candidate identities")
    if label=="red":R(m.fs(root/"packages/node_modules/@node-red/editor-client/public/vendor/mermaid/mermaid.min.js")=="63953147a00dc7d6a343a8f25582c8763b526ccc1feba1f300124764e88d2947","retained exact KaTeX editor asset")
    m.write(p/"verdict.json",{"actual_logical_paths":len(b),"actual_physical_roots":len(actual),"actual_identities":len(m.ids(actual)),"actual_target_changes":len(delta),"non_target_graph_differences":0,"non_target_manifest_differences":0,"actual_consumer_assertions_each":proof["actual_consumer_assertions_each"],"formal_repair":False})
def scope(out):
    s=m.read(out/"control-scope.json")
    for label,key in (("red","Node-RED native archive"),("ren","Renovate native archive")):
        R(m.read(out/label/"verdict.json")["non_target_graph_differences"]==0,"actual native candidate")
        s[key]=sorted(m.ids(m.read(out/label/"actual-physical.json")))
    ids={tuple(x) for v in s.values() for x in v};R(len(ids)==2282 and OLD not in ids and NEW in ids,"actual combined candidate scope")
    m.write(out/"scope.json",s);m.write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ids)]}]})
def scan(out):
    ids,fs=m.prior.findings(m.read(out/"osv-result.json"));old={tuple(x) for x in m.read(out/"control-findings.json")}
    R(ids=={tuple(x) for v in m.read(out/"scope.json").values() for x in v} and len(ids)==2282 and len(fs)==153 and old-fs=={x for x in old if x[:3]==OLD} and len(old-fs)==3 and not fs-old,"actual exact historical scan")
    m.write(out/"scan-verdict.json",{"actual_identities":len(ids),"remaining_matches":len(fs),"removed":sorted(old-fs),"introduced":sorted(fs-old),"formal_repair":False})
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="prepare":prep(*map(pathlib.Path,sys.argv[2:]))
    elif mode in ("stage","verify"):globals()[mode](*map(pathlib.Path,sys.argv[2:5]),sys.argv[5])
    elif mode in ("scope","scan"):globals()[mode](pathlib.Path(sys.argv[2]))
    else:raise ValueError("mode")
