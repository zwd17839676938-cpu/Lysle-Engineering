#!/usr/bin/env python3
"""Actual repair49 native candidate. Copy only to a disposable candidate root;
retain every previously accepted dependency placement. Frozen replay is separate."""
import pathlib,sys,importlib.util,json,hashlib,os,shutil,re,stat
sp=importlib.util.spec_from_file_location("publisher49",pathlib.Path(__file__).with_name("r98-uuid9-publisher-candidate.py"))
p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p);u=p.u;f=p.f;m=p.m;R=p.R
def prep(archive,ctx):
    z=m.prior.verify_archive(archive,5260528,"4b61073e6c7b78ee76b46e45689411bcc770450ec891d9d203ee35951a3a1ebe",32,31)
    proof=m.prior.load(z,"preparation-proof.json");v=m.prior.load(z,"prospective-verdict.json")
    R(proof["publisher_pairs_verified"] and proof["publisher_identities"]==7 and proof["non_target_lock_bytes_equal"] and not proof["native_installed"] and not proof["formal_repair"] and v["expected_installed_scope_scan_identities"]==2281 and v["prospective_remaining_matches"]==151 and not v["introduced"],"exact preparatory evidence")
    ctx.mkdir(mode=0o700)
    for n in z.namelist():
        q=ctx/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(z.read(n))
def package(ctx,n,v):
    rec=m.read(ctx/"publisher-records.json")[n+"@"+v];arc=(ctx/"publisher"/f.keyfile(n,v)).read_bytes()
    R(m.sha(arc)==rec["sha256"] and m.integrity(arc)==rec["integrity"],"exact publisher digest "+n)
    return rec,f.publisher_members(arc,n,v)[0]
def apply(root,ctx,out):
    out.mkdir(mode=0o700)
    proof=m.read(ctx/"preparation-proof.json")
    R((root/"package.json").read_bytes()==(ctx/"original-package.json").read_bytes() and (root/"yarn.lock").read_bytes()==(ctx/"original.lock").read_bytes(),"exact accepted48 root and lock")
    inv=m.rows(m.inventory(root));R(inv==m.rows(m.read(ctx/"original-physical.json")) and len(inv)==1042,"exact complete accepted48 native inventory")
    old,of=package(ctx,"uuid","9.0.1");new,nf=package(ctx,"uuid","11.1.1")
    target=root/"node_modules/uuid";R(not (target/"node_modules").exists(),"no unexpected target descendants")
    m.original_package(target,of)
    for k in proof["retained_nested_uuid_roots"]:m.original_package(root/k,nf)
    local=root/"r98-local";R(local.is_dir(),"existing local accepted archives")
    excluded={"package.json","yarn.lock","node_modules/uuid",*("node_modules/"+n+"/package.json" for n in p.P),*("r98-local/"+x["local_archive"] for x in proof["parent_edits"])}
    links=[]
    for d,dirs,files in os.walk(root,followlinks=False):
        for name in dirs+files:
            q=pathlib.Path(d)/name
            if q.is_symlink() and q.resolve()==(target/old["manifest"]["bin"]["uuid"]).resolve():
                R(q.name=="uuid" and q.parent.name==".bin","only actual UUID CLI links")
                k=q.relative_to(root).as_posix();before=os.readlink(q);after=os.path.relpath(target/new["manifest"]["bin"]["uuid"],q.parent)
                R(not os.path.isabs(before),"relative link")
                links.append({"path":k,"before":before,"after":after});excluded.add(k)
    R(any(x["path"]=="node_modules/.bin/uuid" for x in links),"actual root UUID CLI link")
    before=u.tree(root,excluded)
    for x in proof["parent_edits"]:
        n=x["parent"];rec,ff=package(ctx,n,x["version"]);q=root/"node_modules"/n;m.original_package(q,ff)
        raw,mode=ff["package.json"];changed=p.adapt(raw,x["selector_before"]);ff["package.json"]=(changed,mode)
        arc=(ctx/x["local_archive"]).read_bytes()
        R(m.sha(raw)==x["original_manifest_sha256"] and m.sha(changed)==x["candidate_manifest_sha256"] and m.tar(ff)==arc and m.sha(arc)==x["local_sha256"] and m.integrity(arc)==x["local_integrity"],"exact publisher and local parent adaptation")
        dest=local/x["local_archive"];R(not dest.exists(),"no existing asset overwrite");dest.write_bytes(arc);(q/"package.json").write_bytes(changed)
    shutil.rmtree(target);target.mkdir()
    for k,(b,mode) in nf.items():
        dest=target/k;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);dest.chmod(mode)
    m.original_package(target,nf)
    for x in links:
        q=root/x["path"];R(os.readlink(q)==x["before"],"exact original CLI link");q.unlink();q.symlink_to(x["after"]);R(q.resolve().is_file() and os.access(q,os.X_OK),"actual candidate CLI link")
    for n in ("package.json","yarn.lock"):
        source=ctx/("candidate-package.json" if n=="package.json" else "candidate.lock");(root/n).write_bytes(source.read_bytes())
    R(u.tree(root,excluded)==before,"all non-target file tree bytes and metadata exact")
    for k in proof["retained_nested_uuid_roots"]:m.original_package(root/k,nf)
    m.write(out/"patch-proof.json",dict(proof,actual_native_graft=True,non_target_tree=before,non_target_tree_equal=True,target_cli_links=links,previous_nested_uuid_payloads_unchanged=True,formal_repair=False))
    for src,dst in (("candidate.lock","candidate.lock"),("candidate-package.json","candidate-package.json")):shutil.copyfile(ctx/src,out/dst)
def measure(root,ctx,out):
    proof=m.read(ctx/"preparation-proof.json")
    R((root/"package.json").read_bytes()==(ctx/"candidate-package.json").read_bytes() and (root/"yarn.lock").read_bytes()==(ctx/"candidate.lock").read_bytes(),"exact candidate frozen inputs")
    actual=m.inventory(root);m.write(out/"candidate-physical.json",actual);a=m.rows(actual);b=m.rows(m.read(ctx/"expected-physical.json"))
    R(a==b and len(a)==1042 and len(m.ids(a))==921,"exact actual candidate physical inventory")
    expected={tuple(k):v for k,v in m.read(ctx/"expected-graph.json")};actual_graph=m.graph((out/"candidate-npm.json").read_bytes())
    R(actual_graph==expected and len(actual_graph)==2177 and sum(v is None for v in actual_graph.values())==159,"exact actual candidate logical graph")
    rec,ff=package(ctx,"uuid","11.1.1");m.original_package(root/"node_modules/uuid",ff)
    for k in proof["retained_nested_uuid_roots"]:m.original_package(root/k,ff)
    for x in proof["parent_edits"]:
        arc=(root/"r98-local"/x["local_archive"]).read_bytes();R(m.sha(arc)==x["local_sha256"],"exact retained local archive");m.original_package(root/"node_modules"/x["parent"],m.members(arc))
    x=m.read(out/"original-probe.json");y=m.read(out/"candidate-probe.json")
    R(x["version"]=="9.0.1" and y["version"]=="11.1.1" and x["assertions"]==y["assertions"] and x["assertions"]>=100 and x["actual_five_parent_modules_executed"] and y["actual_five_parent_modules_executed"] and {k:v for k,v in x.items() if k!="version"}=={k:v for k,v in y.items() if k!="version"},"actual root and five parent consumer equality")
    R(m.read(out/"original-uuid8-probe.json")==m.read(out/"candidate-uuid8-probe.json") and m.read(out/"candidate-uuid8-probe.json")["versions"]==["11.1.1"]*3 and m.read(out/"candidate-uuid8-probe.json")["assertions"]==51,"retained accepted nested consumers")
    scope=m.read(ctx/"control-scope.json");scope["merged-intelligence"]=sorted(m.ids(a));R({k:{tuple(t) for t in v} for k,v in scope.items()}=={k:{tuple(t) for t in v} for k,v in m.read(ctx/"expected-scope.json").items()},"actual exact full scope")
    ids={tuple(t) for v in scope.values() for t in v};R(len(ids)==2281,"actual full identity count")
    m.write(out/"scope.json",scope);m.write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ids)]}]})
    m.write(out/"native-verdict.json",{"actual_logical_paths":2177,"actual_physical_roots":1042,"actual_app_identities":921,"original_empty_records":159,"target_logical_changes":6,"target_physical_manifest_changes_including_root":7,"non_target_graph_differences":0,"non_target_manifest_differences":0,"actual_consumer_assertions_each":x["assertions"],"retained_uuid8_assertions_each":51,"frozen_candidate_reinstall_verified":False,"formal_repair":False})
def scan(ctx,out):
    ids,fs=m.prior.findings(m.read(out/"osv-result.json"));a={tuple(t) for v in m.read(out/"scope.json").values() for t in v};old={tuple(t) for t in m.read(ctx/"control-findings.json")}
    R(ids==a and len(ids)==2281 and len(fs)==151 and old-fs=={(*p.OLD,"GHSA-w5hq-g745-h8pq")} and not fs-old,"actual exact full installed historical scan")
    R((ids,fs)==m.prior.findings(m.read(ctx/"prospective-osv.json")),"actual installed scope equals prospective result")
    m.write(out/"scan-verdict.json",{"actual_identities":len(ids),"remaining_matches":len(fs),"removed":sorted(old-fs),"introduced":sorted(fs-old),"formal_repair":False})
if __name__=="__main__":
    mode=sys.argv[1]
    if mode in ("prepare","apply","verify","scan"):globals()[{"prepare":"prep","verify":"measure"}.get(mode,mode)](*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
