#!/usr/bin/env python3
"""Measure real publisher candidate graph/inventory and preserve strict original gate."""
import hashlib,json,pathlib,sys
root,latest,out=map(lambda x:pathlib.Path(x).resolve(),sys.argv[1:])
def load(f):return json.loads(f.read_text())
def graph(f):
    a={}
    def walk(x,chain=()):
        assert not x.get("invalid") and not x.get("problems")
        for n,c in (x.get("dependencies") or {}).items():
            k=chain+(n,);a[k]=c.get("version");walk(c,k)
    walk(load(f));return a
a=graph(latest/"actual-npm.json");b=graph(out/"latest-publisher-actual-npm.json")
assert len(a)==2177
roots={k for k,v in a.items() if k[-1]=="body-parser" and v=="1.20.4"}
assert roots and all(b.get(k)=="1.20.9" for k in roots)
def target(k):return any(k[:len(r)]==r for r in roots)
x={k:v for k,v in a.items() if not target(k)};y={k:v for k,v in b.items() if not target(k)}
differences=[{"path":list(k),"before":x.get(k),"after":y.get(k)} for k in sorted(x.keys()|y.keys()) if x.get(k)!=y.get(k) or (k in x)!=(k in y)]
placement=load(out/"latest-publisher-placement-trials.json")
assert placement["selected"]["outside_target_changed_paths"]==len(differences)
rows=[];gaps=[]
def pkg(d):
    f=d/"package.json"
    if not f.is_file():gaps.append(str(d.relative_to(root)));return
    m=load(f);assert m.get("name") and m.get("version")
    rows.append({"path":str(d.relative_to(root)),"name":m["name"],"version":m["version"],"license":m.get("license"),"manifest_sha256":hashlib.sha256(f.read_bytes()).hexdigest()})
    mods(d/"node_modules")
def mods(d):
    if not d.exists():return
    for p in sorted(d.iterdir()):
        if p.name.startswith("."):continue
        if p.is_symlink():gaps.append(str(p.relative_to(root)));continue
        if not p.is_dir():continue
        if p.name.startswith("@"):
            for c in sorted(p.iterdir()):
                if c.is_symlink():gaps.append(str(c.relative_to(root)))
                elif c.is_dir():pkg(c)
        else:pkg(p)
pkg(root);assert not gaps
before=load(latest/"physical-inventory.json")["rows"]
def outside(rows):return sorted([r for r in rows if r["path"]!="node_modules/body-parser" and not r["path"].startswith("node_modules/body-parser/")],key=lambda r:r["path"])
assert outside(rows)==outside(before)
scope=load(latest/"combined-identity-input.json")
old={tuple(r) for r in scope["merged-intelligence"]}
new={("npm",r["name"],r["version"]) for r in rows}
assert old=={("npm",r["name"],r["version"]) for r in before}
assert ("npm","body-parser","1.20.4") in old-new and ("npm","body-parser","1.20.9") in new-old
scope["merged-intelligence"]=[list(k) for k in sorted(new)]
expected={tuple(k) for v in scope.values() for k in v}
(out/"latest-publisher-expected.json").write_text(json.dumps(sorted(expected)))
(out/"latest-publisher-scan-input.json").write_text(json.dumps({"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(expected)]}]}))
(out/"latest-publisher-inventory.json").write_text(json.dumps({"rows":rows,"gaps":gaps},indent=2))
result={"original_raw_gate_passed":x==y,"non_target_differences":len(differences),"differences":differences,"baseline_paths":len(a),"actual_paths":len(b),"physical_roots":len(rows),"physical_identities":len(new),"removed_identities":sorted(old-new),"added_identities":sorted(new-old),"non_target_physical_manifests_unchanged":True,"formal_repair":False}
(out/"latest-publisher-graph-verdict.json").write_text(json.dumps(result,indent=2))
print(json.dumps(result))
