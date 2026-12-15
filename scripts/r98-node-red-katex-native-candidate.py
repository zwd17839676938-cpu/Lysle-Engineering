#!/usr/bin/env python3
"""Stage and verify a local adapted Mermaid package in a separate Node-RED worktree.
No formal promotion; no change to the original accepted baseline.
"""
import base64,hashlib,io,json,os,pathlib,re,sys,tarfile,zipfile
def require(x,m):
    if not x:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def filehash(p):return sha(p.read_bytes())
def tar_manifest(p):
    with tarfile.open(p) as t:return t.extractfile("package/package.json").read()
def graph(raw):
    rows={}
    def walk(x,chain=()):
        require(not x.get("problems"),"npm graph problems")
        for n,v in x.get("dependencies",{}).items():
            k=chain+(n,);require(k not in rows,"duplicate path")
            rows[k]=v.get("version");walk(v,k)
    walk(json.loads(raw));return rows
def archive(p):
    require(filehash(p)=="674d70259e1cd020255b6b008be524aa74a945dd7ba4344ff1d88dff81eca9d4","accepted Node-RED archive")
    z=zipfile.ZipFile(p);require(z.testzip() is None and len(z.namelist())==len(set(z.namelist())),"original archive CRC");return z
def stage(root,baseline,local,target,runtime,out):
    out.mkdir(parents=True,exist_ok=False)
    with archive(baseline) as z:
        frozen=json.loads(z.read("frozen-inputs.json"));paths={x["path"]:x["sha256"] for x in frozen}
        require(len(paths)==9 and all(filehash(root/n)==h for n,h in paths.items()),"all nine accepted frozen inputs")
        original_root=(root/"package.json").read_bytes();original_lock=(root/"package-lock.json").read_bytes()
        require(original_root==z.read("frozen/package.json") and original_lock==z.read("frozen/package-lock.json"),"accepted exact root inputs")
        for n in ("actual-native-npm.json","actual-physical.json","scope.json","expected-findings.json","verified-source-fixtures.json","frozen-inputs.json"):
            (out/("original-"+n)).write_bytes(z.read(n))
    v=load(runtime/"local-package-verdict.json");require(v["staged"] and v["local_adaptation_not_upstream"] and filehash(local)==v["sha256"],"full runtime package gate")
    require(filehash(target)=="a71df261a7080b53a4be44ea1b40e8e73e84cdd5d3311239310568e76437c018","authentic KaTeX 0.18.2")
    mbytes=tar_manifest(local);kbytes=tar_manifest(target);mm=json.loads(mbytes);km=json.loads(kbytes)
    require((mm["name"],mm["version"],mm["dependencies"]["katex"])==("mermaid","11.17.2","0.18.2") and (km["name"],km["version"],km["dependencies"])==("katex","0.18.2",{"commander":"^8.3.0"}),"actual package declarations")
    before=json.loads(original_root);lock=json.loads(original_lock);pkgs=lock["packages"]
    require(before["devDependencies"]["mermaid"]=="11.17.2" and pkgs[""]["devDependencies"]["mermaid"]=="11.17.2","exact direct incoming selector")
    require(pkgs["node_modules/mermaid"]["dependencies"]["katex"]=="^0.16.47" and pkgs["node_modules/katex"]["version"]=="0.16.47","exact old dependencies")
    require({k for k in pkgs if k.endswith("/katex")}=={"node_modules/katex"},"single KaTeX physical lock entry")
    require([(k,f) for k,x in pkgs.items() for f in ("dependencies","devDependencies","optionalDependencies","peerDependencies") if "katex" in x.get(f,{})]==[("node_modules/mermaid","dependencies")],"single incoming KaTeX selector")
    require({k for k in pkgs if k.endswith("/mermaid")}=={"node_modules/mermaid"},"single Mermaid physical entry")
    require(mm["dependencies"]==dict(pkgs["node_modules/mermaid"]["dependencies"],katex="0.18.2"),"all other parent dependency selectors unchanged")
    # npm normalizes a package's string bin declaration to a name->path object.
    # Require the exact known publisher and lock representations, not a loose comparison.
    require(km["bin"]=="cli.js" and pkgs["node_modules/katex"]["bin"]=={"katex":"cli.js"},"exact normalized KaTeX bin")
    require(km["dependencies"]==pkgs["node_modules/katex"]["dependencies"]=={"commander":"^8.3.0"},"target closure exact")
    require(pkgs["node_modules/katex/node_modules/commander"]["version"]=="8.3.0","exact nested Commander identity")
    for field in ("optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies","engines"):
        require((km.get(field) or {})==(pkgs["node_modules/katex"].get(field) or {}),"unchanged target "+field)
    write(out/"target-closure-normalization.json",{"publisher_bin":km["bin"],"lock_bin":pkgs["node_modules/katex"]["bin"],"normalized_bin":{km["name"]:km["bin"]},"dependency":km["dependencies"],"nested_commander":"8.3.0","gate_relaxed":False})
    rel="r98-local/mermaid-local-adapted.tgz";selector="file:"+rel
    p=root/rel;p.parent.mkdir(mode=0o700,exist_ok=False);p.write_bytes(local.read_bytes())
    # The npm package retains upstream semantic version for compatibility, but
    # the explicit local selector, integrity and provenance distinguish it.
    raw,n=re.subn(rb'("mermaid"\s*:\s*)"11\.17\.2"',lambda x:x[1]+json.dumps(selector).encode(),original_root)
    require(n==1,"one exact root declaration")
    expected=json.loads(original_root);expected["devDependencies"]["mermaid"]=selector;require(json.loads(raw)==expected,"root only intended declaration")
    pkgs[""]["devDependencies"]["mermaid"]=selector
    pkgs["node_modules/mermaid"]["resolved"]=selector
    pkgs["node_modules/mermaid"]["integrity"]=v["integrity"]
    pkgs["node_modules/mermaid"]["dependencies"]["katex"]="0.18.2"
    pkgs["node_modules/katex"]["version"]="0.18.2"
    pkgs["node_modules/katex"]["resolved"]="https://registry.npmjs.org/katex/-/katex-0.18.2.tgz"
    pkgs["node_modules/katex"]["integrity"]="sha512-"+base64.b64encode(hashlib.sha512(target.read_bytes()).digest()).decode()
    # Reverse all seven explicit field edits and require original structural identity.
    orig=json.loads(original_lock);inverse=json.loads(json.dumps(lock));ip=inverse["packages"];op=orig["packages"]
    for path,fields in (("",["devDependencies"]),("node_modules/mermaid",["resolved","integrity","dependencies"]),("node_modules/katex",["version","resolved","integrity"])):
        for f in fields:ip[path][f]=op[path][f]
    require(inverse==orig,"all non-target lock values invariant")
    (root/"package.json").write_bytes(raw);(root/"package-lock.json").write_text(json.dumps(lock,indent=2)+"\n")
    report={"original_root_sha256":sha(original_root),"original_lock_sha256":sha(original_lock),"candidate_root_sha256":filehash(root/"package.json"),"candidate_lock_sha256":filehash(root/"package-lock.json"),"local_mermaid_sha256":v["sha256"],"local_mermaid_integrity":v["integrity"],"mermaid_manifest_sha256":sha(mbytes),"katex_manifest_sha256":sha(kbytes),"local_selector":selector,"target_version":"0.18.2","other_lock_values_equal":True,"formal_repair45":False}
    write(out/"native-stage.json",report)
    (out/"candidate-package.json").write_bytes((root/"package.json").read_bytes());(out/"candidate-package-lock.json").write_bytes((root/"package-lock.json").read_bytes())
    print(json.dumps(report),flush=True)
def verify(root,out):
    v=load(out/"native-stage.json")
    require(filehash(root/"package.json")==v["candidate_root_sha256"] and filehash(root/"package-lock.json")==v["candidate_lock_sha256"],"frozen candidate input bytes")
    for x in load(out/"original-frozen-inputs.json"):
        if x["path"] not in ("package.json","package-lock.json"):require(filehash(root/x["path"])==x["sha256"],"non-target workspace frozen input")
    old=graph((out/"original-actual-native-npm.json").read_bytes());new=graph((out/"actual-native-npm.json").read_bytes())
    expected=dict(old);require(expected[("mermaid","katex")]=="0.16.47","original logical target")
    expected[("mermaid","katex")]="0.18.2"
    delta={"missing":[list(k) for k in sorted(old.keys()-new.keys())],"added":[list(k) for k in sorted(new.keys()-old.keys())],"changed":[{"path":list(k),"before":old[k],"after":new[k]} for k in sorted(old.keys()&new.keys()) if old[k]!=new[k]]}
    write(out/"logical-delta.json",delta)
    require(len(new)==1715 and new==expected,"strict candidate native graph")
    fixtures={x["path"]:x for x in load(out/"original-verified-source-fixtures.json")};rows=[];excluded=[];gaps=[]
    for parent,dirs,files in os.walk(root,followlinks=False):
        dirs.sort();q=pathlib.Path(parent);parts=q.relative_to(root).parts
        if "package.json" not in files:continue
        if not (not parts or len(parts)>=2 and parts[-2]=="node_modules" or len(parts)>=3 and parts[-3]=="node_modules" and parts[-2].startswith("@")):continue
        f=q/"package.json";rel=q.relative_to(root).as_posix()
        if f.is_symlink():gaps.append(rel);continue
        try:
            raw=f.read_bytes();m=json.loads(raw);n,ver=m["name"],m["version"]
            require(isinstance(n,str) and isinstance(ver,str) and n and ver,"manifest fields")
        except Exception:gaps.append(rel);continue
        row={"path":rel,"name":n,"version":ver,"manifest_sha256":sha(raw)}
        if rel in fixtures:
            x=fixtures[rel];require((n,ver,sha(raw))==(x["name"],x["version"],x["manifest_sha256"]),"fixture exact")
            for name,digest in x["files"].items():
                p=q/name;require(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(q.resolve()) and filehash(p)==digest,"fixture bytes")
            excluded.append(row)
        else:rows.append(row)
    result={"rows":rows,"gaps":gaps,"exact_source_fixture_exclusions":excluded};write(out/"actual-physical.json",result)
    oldp=load(out/"original-actual-physical.json");sort=lambda x:x["path"]
    require(not gaps and sorted(excluded,key=sort)==sorted(oldp["exact_source_fixture_exclusions"],key=sort),"exact source fixtures retained")
    expected={x["path"]:dict(x) for x in oldp["rows"]};current={x["path"]:x for x in rows}
    expected["."]["manifest_sha256"]=v["candidate_root_sha256"];expected["node_modules/mermaid"]["manifest_sha256"]=v["mermaid_manifest_sha256"];expected["node_modules/katex"].update(version="0.18.2",manifest_sha256=v["katex_manifest_sha256"])
    pd={"missing":sorted(expected.keys()-current.keys()),"added":sorted(current.keys()-expected.keys()),"unexpected_changed":sorted(k for k in expected.keys()&current.keys() if expected[k]!=current[k])}
    write(out/"physical-delta.json",pd);require(not any(pd.values()) and len(rows)==len(current)==1013,"strict exact physical delta")
    local=root/"r98-local/mermaid-local-adapted.tgz";require(filehash(local)==v["local_mermaid_sha256"],"candidate local tar retained")
    runtime_files=0
    with tarfile.open(local) as t:
        for m in t:
            if not m.isfile():continue
            p=pathlib.PurePosixPath(m.name);require(p.parts[0]=="package" and ".." not in p.parts,"local tar member")
            q=root/"node_modules/mermaid"/pathlib.Path(*p.parts[1:]);require(q.is_file() and not q.is_symlink() and q.read_bytes()==t.extractfile(m).read(),"installed actual package bytes")
            runtime_files+=1
    served=root/"packages/node_modules/@node-red/editor-client/public/vendor/mermaid/mermaid.min.js"
    require(filehash(served)=="63953147a00dc7d6a343a8f25582c8763b526ccc1feba1f300124764e88d2947","actual built editor asset matches strict source candidate")
    scope=load(out/"original-scope.json");node="Node-RED native archive"
    ids={("npm",x["name"],x["version"]) for x in rows};prior={tuple(x) for x in scope[node]}
    require(len(prior)==len(ids)==900 and ids==(prior-{("npm","katex","0.16.47")})|{("npm","katex","0.18.2")},"strict physical identity change")
    scope[node]=sorted(ids);combined={tuple(x) for v in scope.values() for x in v};require(len(combined)==2283 and ("npm","katex","0.16.47") not in combined,"strict combined scope")
    write(out/"scope.json",scope);write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":ver}} for e,n,ver in sorted(combined)]}]})
    report={"logical_paths":len(new),"physical_roots":len(rows),"physical_identities":len(ids),"combined_identities":len(combined),"non_target_graph_differences":0,"non_target_manifest_differences":0,"installed_local_package_files_equal":runtime_files,"actual_served_sha256":filehash(served),"formal_repair45":False}
    write(out/"native-verdict.json",report);print(json.dumps(report),flush=True)
def scan(out):
    ids=set();f=set()
    for r in load(out/"osv-result.json")["results"]:
        for item in r["packages"]:
            p=item["package"];k=(p["ecosystem"],p["name"],p["version"]);ids.add(k)
            f.update((*k,x["id"]) for x in item.get("vulnerabilities") or [] if not x.get("withdrawn"))
    expected={tuple(x) for v in load(out/"scope.json").values() for x in v};old={tuple(x) for x in load(out/"original-expected-findings.json")}
    report={"identities":len(ids),"matches":len(f),"removed":sorted(old-f),"introduced":sorted(f-old),"same_snapshot":True,"formal_repair45":False}
    write(out/"native-scan-verdict.json",report);print(json.dumps(report),flush=True)
    require(ids==expected and len(ids)==2283 and len(old)==160 and len(f)==159 and old-f=={("npm","katex","0.16.47","GHSA-238p-pmpm-9mq7")} and not f-old,"strict candidate native security benefit")
if __name__=="__main__":
    if sys.argv[1]=="stage":stage(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="verify":verify(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="scan":scan(pathlib.Path(sys.argv[2]))
    else:raise ValueError("mode")
