#!/usr/bin/env python3
"""Bind and capture the accepted Node-RED baseline without changing its dependencies."""
import hashlib,json,os,pathlib,re,sys,zipfile
P="Lysle-Engineering/Lysle-Engineering/r26-source-evidence/"
ASSETS={
 "native44":(2758837,"b3a804a8504fd3b9b75be70aec7c77823d9dc8692b9895298f085b5ef0c5300a",79,78),
 "joint44":(3243604,"a18fc9955f3b2ae08172a7297686de6a11ec04ee26be86cd0984cd3162cbf1a5",269,None),
 "node58":(435239,"de13862a423ee79ec2f8142c21d451eb82d4d826137949ee5f5f0d972ed98cd2",33,32),
 "physical73":(599706,"bdd8768bffdfb7dd0eea54b78588f4e3978ef73b9ef272a8f8595acbfa0b028e",18,17),
 "fixture44":(10711,"016a9519b9923e37a61a40ca799ac2739996b7b3e46a22c6ec29ec400e0b6bec",8,7)}
def req(x,m):
    if not x:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def load(z,n):return json.loads(z.read(n))
def graph(b):
    rows={}
    def walk(x,chain=()):
        req(not x.get("problems"),"npm problems")
        for n,v in x.get("dependencies",{}).items():
            k=chain+(n,);req(k not in rows,"duplicate graph path")
            rows[k]=v.get("version");walk(v,k)
    walk(json.loads(b));return rows
def archive(p,key):
    size,digest,count,inner=ASSETS[key]
    req(p.stat().st_size==size and file_sha(p)==digest,"archive identity "+key)
    z=zipfile.ZipFile(p);names=z.namelist()
    req(len(names)==len(set(names))==count and z.testzip() is None,"archive CRC "+key)
    if inner is not None:
        checked=set()
        for l in z.read("SHA256SUMS").decode().splitlines():
            h,n=l.split("  ",1);q=pathlib.PurePosixPath(n)
            req(not q.is_absolute() and ".." not in q.parts,"manifest path")
            n=q.as_posix();req(n not in checked and n!="SHA256SUMS" and sha(z.read(n))==h,"member digest "+key)
            checked.add(n)
        req(len(checked)==inner and checked|{"SHA256SUMS"}==set(names),"manifest coverage")
    return z
def prepare(src,root,out):
    z={k:archive(src/(k+".zip"),k) for k in ASSETS}
    a,j,b,h,f=(z[k] for k in ("native44","joint44","node58","physical73","fixture44"))
    raw=j.read(P+"r54-node-red/actual-native-npm.json")
    req(raw==j.read(P+"r31-node-red-installed-npm.json") and sha(raw)=="8144878179d4da007f449779a081a0a980cb4df63a3233c0098624475888d6cf","actual current joint raw graph")
    g=graph(raw);req(len(g)==1715 and g==graph(b.read("after-native-npm.json")),"historical strict graph")
    scope=load(a,"diff-scope.json");expected={tuple(x) for x in scope["Node-RED native archive"]}
    physical=load(h,"prior-physical-inventory.json");rows=physical["rows"]
    req(len(rows)==1013 and not physical["gaps"] and {("npm",r["name"],r["version"]) for r in rows}==expected and len(expected)==900,"actual historical physical baseline")
    fixtures=load(h,"verified-source-fixtures.json")
    req(len(fixtures)==6 and {x["path"] for x in fixtures}=={x["path"] for x in physical["exact_source_fixture_exclusions"]},"original fixture set")
    classifications={x["actual_path"]:x for x in load(f,"identity-review.json") if x["component"]=="Node-RED native archive" and x["status"]=="verified-upstream-source-fixture-candidate"}
    for x in fixtures:
        row=classifications[x["path"]];req((row["name"],row["version"],row["actual_manifest_sha256"])==(x["name"],x["version"],x["manifest_sha256"]),"fixture source classification")
        req(set(x["files"])=={v["path"] for v in row["source_files"] if v["same"]},"fixture source paths")
        q=root/x["path"];req(q.resolve().is_relative_to(root),"fixture root")
        for name,digest in x["files"].items():
            p=q/name;req(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(q.resolve()) and file_sha(p)==digest,"original fixture bytes")
    lock=root/"package-lock.json";req(lock.read_bytes()==b.read("before-package-lock.json"),"original frozen lock")
    edits=load(b,"manifest-pin-edits.json");pin=load(b,"dompurify-pin-edit.json")
    req(len(edits)==3 and pin["path"]=="package.json" and pin["only_changed_field"]=="devDependencies.dompurify","accepted source edits")
    for x in edits:
        p=root/x["path"];req(p.resolve().is_relative_to(root),"manifest path");raw0=p.read_bytes()
        req(sha(raw0)==x["before_sha256"],"original manifest bytes")
        data,n=re.subn(rb'("ws"\s*:\s*)"7\.5\.13"',rb'\g<1>"7.5.14"',raw0);req(n==1,"old ws selector")
        if x["path"]=="package.json":
            req(sha(data)==pin["before_sha256"],"prior root")
            data,n=re.subn(rb'("dompurify"\s*:\s*)"3\.4\.17"',rb'\g<1>"3.5.1"',data);req(n==1 and sha(data)==pin["after_sha256"],"accepted dompurify selector")
        req(sha(data)==x["after_sha256"],"accepted manifest bytes");p.write_bytes(data)
    lock.write_bytes(b.read("after-package-lock.json"));req(file_sha(lock)=="175698a47b38504f393e1d9e662e1c31fe79cf9ca35f0beb59484b13e4b17a8d","accepted frozen lock digest")
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    for name,data in {"expected-native-npm.json":j.read(P+"r54-node-red/actual-native-npm.json"),"expected-physical.json":h.read("prior-physical-inventory.json"),"verified-source-fixtures.json":h.read("verified-source-fixtures.json"),"scope.json":a.read("diff-scope.json"),"expected-findings.json":a.read("diff-findings.json"),"node-version.txt":b.read("node-version.txt"),"npm-version.txt":b.read("npm-version.txt"),"manifest-pin-edits.json":b.read("manifest-pin-edits.json"),"dompurify-pin-edit.json":b.read("dompurify-pin-edit.json")}.items():
        (out/name).write_bytes(data)
    # R73's separately constructed baseline kept two workspace manifests at
    # their original bytes; the actual accepted joint applies all three R58
    # source edits. Require exact old/new provenance, not arbitrary hash drift.
    actual_ref=json.loads(h.read("prior-physical-inventory.json"))
    ref={x["path"]:x for x in actual_ref["rows"]}
    deltas=[]
    for e in edits:
        k=pathlib.PurePosixPath(e["path"]).parent.as_posix()
        q=ref[k];req(file_sha(root/e["path"])==e["after_sha256"],"accepted source reference")
        if k==".":
            req(q["manifest_sha256"]==e["after_sha256"],"historical root already adapted")
        else:
            req(q["manifest_sha256"]==e["before_sha256"],"historical workspace exact before")
            deltas.append({"path":k,"before":q["manifest_sha256"],"after":e["after_sha256"],"accepted_R58_source_edit":True})
            q["manifest_sha256"]=e["after_sha256"]
    req({x["path"] for x in deltas}=={"packages/node_modules/@node-red/editor-api","packages/node_modules/@node-red/nodes"},"exact historical reference reconciliation")
    (out/"expected-current-physical.json").write_text(json.dumps(actual_ref,indent=2))
    (out/"historical-reference-delta.json").write_text(json.dumps(deltas,indent=2))
    workspace=[x for x in ref.values() if x["path"].startswith("packages/node_modules/") and x["name"] in ("node-red","@node-red/registry","@node-red/editor-api","@node-red/nodes","@node-red/util","@node-red/editor-client","@node-red/runtime") and x["version"]=="5.0.10"]
    req(len(workspace)==7 and len({x["name"] for x in workspace})==7,"all actual workspace manifests")
    files=["package.json","package-lock.json"]+sorted(x["path"]+"/package.json" for x in workspace)
    for x in workspace:
        req(file_sha(root/x["path"]/"package.json")==x["manifest_sha256"],"current workspace manifest proof")
    frozen=[]
    for rel in files:
        p=root/rel;req(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root),"frozen workspace manifest")
        q=out/"frozen"/rel;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes());frozen.append({"path":rel,"sha256":file_sha(p)})
    (out/"frozen-inputs.json").write_text(json.dumps(frozen,indent=2))
    print(json.dumps({"logical_paths":len(g),"raw_path_name_identities":len({(k[-1],v) for k,v in g.items() if isinstance(v,str)}),"historical_physical_roots":len(rows),"accepted_identities":len(expected),"original_fixture_paths":len(fixtures),"frozen_workspace_inputs":len(files),"new_dependency_changes":0}))
def verify(root,out):
    for x in json.loads((out/"frozen-inputs.json").read_text()):
        req(file_sha(root/x["path"])==x["sha256"],"frozen input changed")
    g=graph((out/"actual-native-npm.json").read_bytes());req(g==graph((out/"expected-native-npm.json").read_bytes()) and len(g)==1715,"strict actual logical graph")
    fixtures={x["path"]:x for x in json.loads((out/"verified-source-fixtures.json").read_text())}
    rows=[];excluded=[];gaps=[]
    for parent,dirs,files in os.walk(root,followlinks=False):
        dirs.sort();q=pathlib.Path(parent);parts=q.relative_to(root).parts
        if "package.json" not in files:continue
        if not (not parts or len(parts)>=2 and parts[-2]=="node_modules" or len(parts)>=3 and parts[-3]=="node_modules" and parts[-2].startswith("@")):continue
        f=q/"package.json";rel=q.relative_to(root).as_posix()
        if f.is_symlink():gaps.append(rel);continue
        try:raw=f.read_bytes();m=json.loads(raw);n,v=m["name"],m["version"]
        except (OSError,ValueError,KeyError):gaps.append(rel);continue
        if not isinstance(n,str) or not isinstance(v,str) or not n or not v:gaps.append(rel);continue
        row={"path":rel,"name":n,"version":v,"manifest_sha256":sha(raw)}
        if rel in fixtures:
            x=fixtures[rel];req((n,v,sha(raw))==(x["name"],x["version"],x["manifest_sha256"]),"fixture manifest changed")
            for name,digest in x["files"].items():
                p=q/name;req(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(q.resolve()) and file_sha(p)==digest,"fixture changed")
            excluded.append(row)
        else:rows.append(row)
    result={"rows":rows,"gaps":gaps,"exact_source_fixture_exclusions":excluded}
    (out/"actual-physical.json").write_text(json.dumps(result,indent=2))
    orig=json.loads((out/"expected-current-physical.json").read_text())
    key=lambda x:x["path"]
    req(not gaps and sorted(excluded,key=key)==sorted(orig["exact_source_fixture_exclusions"],key=key),"fixture set/gaps")
    old={x["path"]:x for x in orig["rows"]};new={x["path"]:x for x in rows}
    delta={"missing":sorted(old.keys()-new.keys()),"added":sorted(new.keys()-old.keys()),"changed":sorted(k for k in old.keys()&new.keys() if old[k]!=new[k])}
    (out/"physical-delta.json").write_text(json.dumps(delta,indent=2))
    scope=json.loads((out/"scope.json").read_text());ids={("npm",x["name"],x["version"]) for x in rows}
    req(ids=={tuple(x) for x in scope["Node-RED native archive"]} and len(ids)==900,"actual physical identities")
    req(len(rows)==1013 and not any(delta.values()),"actual exact physical record delta")
    expected={tuple(x) for v in scope.values() for x in v};req(len(expected)==2283,"accepted combined identity scope")
    (out/"scan-input.json").write_text(json.dumps({"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(expected)]}]}))
    (out/"baseline-verdict.json").write_text(json.dumps({"logical_paths":len(g),"physical_roots":len(rows),"physical_identities":len(ids),"physical_manifest_differences":0,"physical_gaps":0,"retained_source_fixture_records":len(excluded),"frozen_inputs_equal":True,"new_dependency_changes":0,"formal_repair":False},indent=2))
    print((out/"baseline-verdict.json").read_text())
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare(*[pathlib.Path(s).resolve() for s in sys.argv[2:]])
    elif sys.argv[1]=="verify":verify(*[pathlib.Path(s).resolve() for s in sys.argv[2:]])
    else:raise ValueError("mode")
