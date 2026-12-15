#!/usr/bin/env python3
"""Investigate npm's raw-tree expansion without substituting an acceptance gate."""
import json, pathlib, subprocess, tempfile, hashlib, collections, sys
P=pathlib.Path
def load(p): return json.loads(p.read_text())
def graph(root):
    out={}
    def walk(n,chain=()):
        assert not n.get("invalid") and not n.get("problems")
        for name,c in n.get("dependencies",{}).items():
            k=chain+(name,);out[k]=c.get("version");walk(c,k)
    walk(root);return out
def dump(p,x): p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def package(path,name,version,deps):
    path.mkdir(parents=True,exist_ok=True)
    dump(path/"package.json",dict(name=name,version=version,dependencies=deps,private=True))
def run_fixture(root, candidate):
    package(root,"r98-dedup-fixture","1.0.0",{"body-parser":"^1.20.3","express":"4.22.1"})
    n=root/"node_modules"
    package(n/"body-parser","body-parser","1.20.9" if candidate else "1.20.4",{"qs":"~6.16.0" if candidate else "~6.14.0"})
    package(n/"express","express","4.22.1",{"qs":"~6.14.0"})
    package(n/"qs","qs","6.14.0",{"side-channel":"1.1.0"})
    package(n/"side-channel","side-channel","1.1.0",{})
    if candidate:
        package(n/"body-parser/node_modules/qs","qs","6.16.3",{"side-channel":"1.1.0"})
        package(n/"body-parser/node_modules/side-channel","side-channel","1.1.0",{})
    return json.loads(subprocess.check_output(["npm","ls","--all","--omit=dev","--json","--long"],cwd=root))
def main():
    topology,server,review,out=map(P,sys.argv[1:])
    out.mkdir(parents=True,exist_ok=True)
    assert subprocess.check_output(["npm","--version"],text=True).strip()=="11.19.1"
    npm_root=P(subprocess.check_output(["npm","root","-g"],text=True).strip())/"npm"
    source=(npm_root/"lib/commands/ls.js").read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(source)).encode()+b"\x00"+source).hexdigest()
    assert blob=="8b9b4f3f5d2e2d0bf6b31f9b576352acca039984",blob
    assert b"seenNodes.has(node.path)" in source and b"!(node instanceof Arborist.Node)" in source
    with tempfile.TemporaryDirectory() as td:
        a=run_fixture(P(td)/"control",False)
        b=run_fixture(P(td)/"candidate",True)
        x=a["dependencies"]["express"]["dependencies"]["qs"]
        y=b["dependencies"]["express"]["dependencies"]["qs"]
        assert x["version"]==y["version"]=="6.14.0"
        assert not x.get("dependencies") and y["dependencies"]["side-channel"]["version"]=="1.1.0"
        assert x["path"].endswith("/node_modules/qs") and y["path"].endswith("/node_modules/qs")
        dump(out/"fixture-control.json",graph_rows(graph(a)))
        dump(out/"fixture-candidate.json",graph_rows(graph(b)))
    old=graph(load(topology/"replayed-control-npm.json"))
    new=graph(load(server/"actual-npm.json"))
    targets={k for k,v in old.items() if k[-1]=="body-parser" and v=="1.20.4"}
    assert targets and all(new.get(k)=="1.20.9" for k in targets)
    def target(k): return any(k[:len(r)]==r for r in targets)
    differences=[{"path":list(k),"before":old.get(k),"after":new.get(k)} for k in sorted(old.keys()|new.keys()) if not target(k) and old.get(k)!=new.get(k)]
    verdict=load(server/"strict-graph-verdict.json")
    assert not verdict["original_raw_gate_passed"] and differences==verdict["differences"]
    assert len(differences)==8
    prior=load(review/"source-and-incoming-review.json")["retained_raw_differences"]
    assert sorted(prior,key=lambda x:x["path"])==differences
    rows=load(review/"publisher.json")
    def deps(name,version):
        return next(x["deps"] for x in rows if x["name"]==name and x["version"]==version)
    assert deps("body-parser","1.20.4")["qs"]=="~6.14.0"
    assert deps("body-parser","1.20.9")["qs"]=="~6.16.0"
    assert deps("body-parser","2.4.0")["qs"]=="^6.16.1"
    assert deps("express","4.22.1")["qs"]=="~6.14.0"
    result={"npm_cli_version":"11.19.1","npm_ls_source_git_blob":blob,"native_cli_dedup_fixture_passed":True,
      "original_server_difference_count":len(differences),"same_eight_differences_as_r95":True,
      "publisher_qs_selectors":{"body-parser@1.20.4":"~6.14.0","body-parser@1.20.9":"~6.16.0","body-parser@2.4.0":"^6.16.1","express@4.22.1":"~6.14.0"},
      "original_raw_gate_passed":False,"formal_repair":False,"full_system_clearance":False}
    dump(out/"summary.json",result);dump(out/"original-differences.json",differences);print(json.dumps(result))
def graph_rows(g): return [{"path":list(k),"version":v} for k,v in sorted(g.items())]
if __name__=="__main__":main()
