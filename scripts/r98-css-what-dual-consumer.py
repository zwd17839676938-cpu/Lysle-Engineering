#!/usr/bin/env python3
"""Repair47: reconstruct exact consumer closures of both native archives.
Authenticate every package against original npm lock integrity; never promote fixtures."""
import pathlib,sys,importlib.util,json,shutil,re,os,hashlib
s=importlib.util.spec_from_file_location("native",pathlib.Path(__file__).with_name("r98-css-what-native-candidate.py"))
m=importlib.util.module_from_spec(s);s.loader.exec_module(m);R=m.R
E=m.prior.E
OLD=("npm","css-what","6.2.2");NEW=("npm","css-what","8.1.0")
P={"red":{"css-select":("4.3.0","^6.0.1"),"cheerio-select":("1.6.0","^6.0.1")},"ren":{"css-select":("5.2.2","^6.1.0")}}
def flatten(n,chain=()):
    r={}
    for name,b in (n.get("dependencies") or {}).items():
        k=chain+(name,);R(k not in r and "version" in b and not b.get("invalid") and not b.get("problems"),"exact fixture graph record")
        r[k]=b["version"];r.update(flatten(b,k))
    return r
def resolve(lock,parent,name):
    p=pathlib.PurePosixPath(parent)
    while True:
        k=(p/"node_modules"/name).as_posix()
        if k in lock:return k
        if p==pathlib.PurePosixPath("."):break
        p=p.parent
    raise RuntimeError("unresolved actual lock edge "+parent+" "+name)
def prep(orig,out,root):
    out.mkdir();root.mkdir();cache=root/"publisher";cache.mkdir()
    j=m.prior.verify_archive(orig/"16947426641.zip",5354194,"002d29cab66b296d630a3826d5405453985a10a6132763112fe01a02ca9c2d30",370,None)
    n=m.prior.verify_archive(orig/"16925107062.zip",694996,"c54b31726d95f7aaf88fdd8aca85fddf72b05bafc24e7bce211293769a76a87d",42,41)
    i=m.prior.verify_archive(orig/"16946782659.zip",347513,"2964009bdf6b18d2057bde7d0430f3bd0257250bfea96a9d9a3893c6db90a8ba",23,22)
    v=m.prior.verify_archive(orig/"16947643768.zip",472995,"3ea2a2963cf5be36d1a09b09e56a845a59eff135feb88b003992c8fe6119e507",14,13)
    ids,fs=m.prior.findings(m.prior.load(i,"independent-osv.json"))
    R(len(ids)==2283 and len(fs)==156 and sum(x[:3]==OLD for x in fs)==3 and NEW in ids,"accepted actual scan")
    R(fs=={tuple(x) for x in m.prior.load(v,"baseline-findings.json")},"actual residual review")
    row=next(x for x in m.prior.load(v,"candidate-review.json") if x["name"]=="css-what")
    R(row["before"]=="6.2.2" and row["after"]=="8.1.0" and row["candidate_matches"]==0 and row["all_paths_mapped"] and not row["dependency_field_changes"] and not row["lifecycle_changes"],"exact prospective proof")
    scope=m.prior.load(v,"baseline-scope.json")
    R({k for k,x in scope.items() if list(OLD) in x}=={"Node-RED native archive","Renovate native archive"},"two exact scopes")
    records={};proof={}
    def fetch(name,version):
        key=name+"@"+version
        if key not in records:records[key]=m.pub.fetch(name,version,cache)
        r=records[key];a=(cache/(name.replace("/","_")+"-"+version+".tgz")).read_bytes()
        R(m.sha(a)==r["sha256"] and m.integrity(a)==r["integrity"],"authenticated publisher bytes")
        return r,m.members(a)
    for label,lock,raw,chain in [
        ("red",m.prior.load(n,"candidate-package-lock.json")["packages"],m.prior.load(j,E+"r98-katex-joint/restored/actual-native-npm.json"),("cheerio",)),
        ("ren",m.prior.load(j,E+"r34-evolution/renovate-package-lock.json")["packages"],m.prior.load(j,E+"r55-renovate/deployed-native-npm.json"),("renovate","node-html-parser"))]:
        node=raw;parent="."
        for name in chain:parent=resolve(lock,parent,name);node=node["dependencies"][name]
        R(parent=="node_modules/"+chain[-1] and node["version"]==lock[parent]["version"],"real consumer placement")
        wanted={};edges=[]
        def walk(p,name,b,k):
            x=lock[p];R(x["version"]==b["version"] and x.get("integrity","").startswith("sha512-"),"exact original lock and graph binding")
            v=b["version"];rec,files=fetch(name,v)
            R(rec["integrity"]==x["integrity"],"actual original publisher lock integrity "+p)
            wanted[p]=(name,v,files)
            for dep,q in (b.get("dependencies") or {}).items():
                pp=resolve(lock,p,dep);edges.append({"path":list(k+(dep,)),"parent":p,"resolved":pp,"version":q["version"]})
                walk(pp,dep,q,k+(dep,))
        walk(parent,chain[-1],node,(chain[-1],))
        a=root/(label+"-original");a.mkdir()
        m.write(a/"package.json",{"name":"r98-repair47-"+label,"version":"1.0.0","private":True,"dependencies":{chain[-1]:node["version"]}})
        for p,(name,v,files) in sorted(wanted.items()):
            dst=a/p;dst.mkdir(parents=True,exist_ok=True)
            for k,(b,mode) in files.items():
                q=dst/k;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b);q.chmod(mode)
        original={ (chain[-1],):node["version"],**flatten(node,(chain[-1],))}
        m.write(out/(label+"-expected-graph.json"),[[list(k),v] for k,v in sorted(original.items())])
        m.write(out/(label+"-edges.json"),edges)
        oldrec,old=fetch("css-what","6.2.2");newrec,new=fetch("css-what","8.1.0")
        R(newrec["sha256"]=="4875cfe1d74d81e3b1a0efeaa4407b099410ff7ffbabb1adc163d989bf71b33c","accepted46 publisher target")
        for field in ("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies"):
            R((oldrec["manifest"].get(field) or {})==(newrec["manifest"].get(field) or {}),"unchanged target declared closure")
        b=root/(label+"-candidate");shutil.copytree(a,b,symlinks=True)
        dst=b/"node_modules/css-what";m.original_package(dst,old);shutil.rmtree(dst);dst.mkdir()
        for k,(data,mode) in new.items():
            q=dst/k;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(data);q.chmod(mode)
        edits=[]
        for name,(ver,selector) in P[label].items():
            rec,files=fetch(name,ver);p=b/"node_modules"/name;m.original_package(p,files)
            raw,mode=files["package.json"];obj=json.loads(raw);R(obj["dependencies"]["css-what"]==selector,"exact parent selector")
            pat=rb'("css-what"\s*:\s*)"'+re.escape(selector.encode())+b'"'
            data,count=re.subn(pat,lambda x:x[1]+b'"8.1.0"',raw);obj["dependencies"]["css-what"]="8.1.0"
            R(count==1 and json.loads(data)==obj,"one parent declaration change")
            (p/"package.json").write_bytes(data);files["package.json"]=(data,mode)
            arc=m.tar(files);R(m.members(arc)==files,"exact deterministic local archive")
            namefile=label+"-"+name+"-"+ver+"-local.tgz";(out/namefile).write_bytes(arc)
            edits.append({"parent":name,"version":ver,"selector_before":selector,"selector_after":"8.1.0","original_manifest_sha256":m.sha(raw),"candidate_manifest_sha256":m.sha(data),"local_archive":namefile,"local_sha256":m.sha(arc),"local_integrity":m.integrity(arc),"local_adaptation_not_upstream":True})
        def tree(r):
            excluded={"node_modules/css-what",*(f"node_modules/{name}/package.json" for name in P[label])}
            return {p.relative_to(r).as_posix():[m.fs(p),p.stat().st_mode&0o777] for p in r.rglob("*") if p.is_file() and not any(p.relative_to(r).as_posix()==k or p.relative_to(r).as_posix().startswith(k+"/") for k in excluded)}
        R(tree(a)==tree(b),"all non-target fixture file bytes and modes equal")
        proof[label]={"consumer":chain[-1],"original_physical_packages":len(wanted),"logical_paths":len(original),"target_paths":sum(k[-1]=="css-what" for k in original),"non_target_files":len(tree(a)),"parent_edits":edits,"old_target_files":len(old),"new_target_files":len(new)}
    m.write(out/"publisher-records.json",records);m.write(out/"fixture-provenance.json",proof)
    m.write(out/"projection.json",{"before_identities":2283,"before_matches":156,"projected_after_identities":2282,"projected_after_matches":153,"target_already_present_in_intelligence":True,"requires_both_full_native_scopes":True,"formal_repair":False})
def verify(out,root):
    proof=m.read(out/"fixture-provenance.json")
    for label,p in proof.items():
        a=m.graph((out/(label+"-original-npm.json")).read_bytes());b=m.graph((out/(label+"-candidate-npm.json")).read_bytes())
        expected={tuple(k):v for k,v in m.read(out/(label+"-expected-graph.json"))}
        R(a==expected and a.keys()==b.keys() and len(a)==p["logical_paths"],"actual fixture logical graph "+label)
        delta={k for k in a if a[k]!=b[k]}
        R(delta=={k for k,v in a.items() if k[-1]=="css-what" and v=="6.2.2"} and len(delta)==p["target_paths"] and all(b[k]=="8.1.0" for k in delta),"only exact CSS graph changes")
        x=m.read(out/(label+"-original-probe.json"));y=m.read(out/(label+"-candidate-probe.json"))
        R(x["version"]=="6.2.2" and y["version"]=="8.1.0" and x["assertions"]>0 and {k:v for k,v in x.items() if k!="version"}=={k:v for k,v in y.items() if k!="version"},"actual functional results equal "+label)
        p["actual_consumer_assertions_each"]=x["assertions"]
        p["actual_non_target_graph_differences"]=0
    m.write(out/"fixture-verdict.json",{"both_actual_consumer_fixtures_passed":True,"scopes":proof,"full_native_installation":False,"formal_repair":False})
    print(json.dumps(m.read(out/"fixture-verdict.json")),flush=True)
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="verify":verify(*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
