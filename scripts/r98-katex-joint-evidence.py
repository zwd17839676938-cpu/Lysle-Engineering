#!/usr/bin/env python3
"""Bind a fresh joint runtime to exact R98 native repair45 evidence.
No formal promotion; the original repair44 joint workflow and assets stay intact.
"""
import base64,hashlib,io,json,pathlib,sys,tarfile,zipfile
NATIVE_SHA="c54b31726d95f7aaf88fdd8aca85fddf72b05bafc24e7bce211293769a76a87d"
LOCAL_SHA="3c9d0b162173057f9772fd3c959b4df06f210e2c085243f9c2228cddaf4386bf"
KATEX_SHA="a71df261a7080b53a4be44ea1b40e8e73e84cdd5d3311239310568e76437c018"
ASSET_SHA="63953147a00dc7d6a343a8f25582c8763b526ccc1feba1f300124764e88d2947"
TARGET=("npm","katex","0.16.47","GHSA-238p-pmpm-9mq7")
FILES=("native-stage.json","native-verdict.json","native-scan-verdict.json","target-closure-normalization.json","actual-native-npm.json","actual-physical.json","logical-delta.json","physical-delta.json","candidate-package.json","candidate-package-lock.json","scope.json","original-scope.json","osv-result.json","original-expected-findings.json","runtime-proof/local-package-verdict.json","source-build/source-build-verdict.json")
def require(x,m):
    if not x:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def graph(p):
    rows={}
    def walk(x,chain=()):
        require(not x.get("problems"),"npm graph problems")
        for n,v in (x.get("dependencies") or {}).items():
            k=chain+(n,);require(k not in rows,"duplicate graph path")
            rows[k]=(v.get("version"),v.get("resolved"),v.get("integrity"))
            walk(v,k)
    walk(load(p));return rows
def raw_scan(p):
    ids=set();findings=set()
    for r in load(p)["results"]:
        for item in r["packages"]:
            p=item["package"];k=(p["ecosystem"],p["name"],p["version"]);ids.add(k)
            findings.update((*k,x["id"]) for x in item.get("vulnerabilities") or [] if not x.get("withdrawn"))
    return ids,findings
def scopes(p):return {n:{tuple(x) for x in v} for n,v in load(p).items()}
def flatten(s):return set().union(*s.values())
def prepare(archive,local,target,runtime,expected):
    require(sha(archive.read_bytes())==NATIVE_SHA,"native original artifact SHA256")
    expected.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        names=z.namelist();require(len(names)==len(set(names))==42 and z.testzip() is None,"native original CRC/paths")
        covered=set()
        for l in z.read("SHA256SUMS").decode().splitlines():
            h,n=l.split("  ",1);n=n.removeprefix("./")
            require(n not in covered and sha(z.read(n))==h,"native original member hash")
            covered.add(n)
        require(covered|{"SHA256SUMS"}==set(names),"complete original checksum coverage")
        for n in FILES:
            p=expected/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(n))
    s=load(expected/"native-stage.json");v=load(expected/"native-verdict.json");r=load(expected/"native-scan-verdict.json")
    require(s["other_lock_values_equal"] and s["local_mermaid_sha256"]==LOCAL_SHA and s["target_version"]=="0.18.2","native stage acceptance")
    require(v["logical_paths"]==1715 and v["physical_roots"]==1013 and v["physical_identities"]==900 and v["combined_identities"]==2283 and v["installed_local_package_files_equal"]==1183 and v["non_target_graph_differences"]==v["non_target_manifest_differences"]==0 and v["actual_served_sha256"]==ASSET_SHA,"native graph acceptance")
    require(r["identities"]==2283 and r["matches"]==159 and r["same_snapshot"] and r["removed"]==[list(TARGET)] and not r["introduced"],"native scan acceptance")
    ids,f=raw_scan(expected/"osv-result.json");old={tuple(x) for x in load(expected/"original-expected-findings.json")}
    require(ids==flatten(scopes(expected/"scope.json")) and len(ids)==2283 and len(old)==160 and len(f)==159 and old-f=={TARGET} and not f-old,"native original scanner raw proof")
    require(sha(local.read_bytes())==LOCAL_SHA and sha(target.read_bytes())==KATEX_SHA,"fresh exact package bytes")
    require(load(runtime/"local-package-verdict.json")==load(expected/"runtime-proof/local-package-verdict.json"),"fresh local package provenance exact")
    write(expected/"proof.json",{"native_artifact":16925107062,"native_sha256":NATIVE_SHA,"native_members":42,"inner_sha256":41,"local_package_sha256":LOCAL_SHA,"target_package_sha256":KATEX_SHA,"original_gate_retained":True,"formal_repair45":False})
def compare(root,measured,expected,target,control_scope,control_graph):
    for n in ("native-stage.json","native-verdict.json","target-closure-normalization.json","logical-delta.json","physical-delta.json","candidate-package.json","candidate-package-lock.json"):
        require((measured/n).read_bytes()==(expected/n).read_bytes(),"exact native candidate replay "+n)
    a=graph(measured/"actual-native-npm.json");b=graph(expected/"actual-native-npm.json")
    path=("mermaid",);require(a[path][0]==b[path][0]=="11.17.2","local Mermaid version")
    require(a[path][1].startswith("file:") and pathlib.Path(a[path][1][5:]).resolve()==(root/"r98-local/mermaid-local-adapted.tgz").resolve(),"actual local resolution path")
    require(b[path][1].startswith("file:") and b[path][1].endswith("/r98-local/mermaid-local-adapted.tgz"),"original proof local resolution")
    a[path]=b[path];require(a==b and len(a)==1715,"complete measured candidate logical graph and resolved metadata")
    control=graph(control_graph)
    require(len(control)==1715 and set(control)==set(a),"original control path topology")
    require({k for k in a if a[k][0]!=control[k][0]}=={("mermaid","katex")} and control[("mermaid","katex")][0]=="0.16.47" and a[("mermaid","katex")][0]=="0.18.2","exact one target version delta")
    sort=lambda x:sorted(x,key=lambda y:y["path"])
    x=load(measured/"actual-physical.json");y=load(expected/"actual-physical.json")
    require(not x["gaps"] and not y["gaps"] and sort(x["rows"])==sort(y["rows"]) and sort(x["exact_source_fixture_exclusions"])==sort(y["exact_source_fixture_exclusions"]),"all actual physical records equal native candidate")
    old=scopes(control_scope);prior=scopes(expected/"original-scope.json");actual=scopes(measured/"scope.json");require(old==prior and actual==scopes(expected/"scope.json"),"exact combined source scope")
    require(set(old)==set(actual),"scope names")
    for n in old:
        want=(old[n]-{TARGET[:3]})|{("npm","katex","0.18.2")} if n=="Node-RED native archive" else old[n]
        require(actual[n]==want,"only target scope delta "+n)
    require(sha(target.read_bytes())==KATEX_SHA,"authentic KaTeX tar")
    count=0
    with tarfile.open(target) as t:
        for m in t:
            if not m.isfile():continue
            p=pathlib.PurePosixPath(m.name)
            require(p.parts[0]=="package" and ".." not in p.parts,"publisher member path")
            q=root/"node_modules/katex"/pathlib.Path(*p.parts[1:])
            require(q.is_file() and not q.is_symlink() and q.read_bytes()==t.extractfile(m).read(),"actual KaTeX file "+str(p))
            count+=1
    require(count==213 and (root/"node_modules/katex/cli.js").stat().st_mode&0o111,"full genuine installed KaTeX payload/CLI")
    require(sha((root/"packages/node_modules/@node-red/editor-client/public/vendor/mermaid/mermaid.min.js").read_bytes())==ASSET_SHA,"deployed actual editor asset")
    write(measured/"joint-native-comparison.json",{"actual_logical_paths":len(a),"actual_physical_roots":len(x["rows"]),"all_native_candidate_records_equal":True,"old_control_graph_retained":True,"actual_katex_publisher_files_equal":count,"actual_local_mermaid_files_equal":1183,"combined_identities":len(flatten(actual)),"formal_repair45":False})
def rescan(measured,expected,restored_intelligence,original_joint_findings):
    actual=scopes(measured/"scope.json");i=load(restored_intelligence);require(not i["gaps"],"restored intelligence physical inventory")
    ids={("npm",r["name"],r["version"]) for r in i["rows"]};require(ids==actual["merged-intelligence"] and len(ids)==922,"actual restored intelligence inventory")
    before={tuple(x) for x in load(original_joint_findings)}
    require(before=={tuple(x) for x in load(expected/"original-expected-findings.json")},"original joint raw finding set exact")
    seen,f=raw_scan(measured/"osv-result.json");expected_seen,expected_f=raw_scan(expected/"osv-result.json")
    require(seen==flatten(actual)==expected_seen and len(seen)==2283 and f==expected_f and len(f)==159 and len(before)==160 and before-f=={TARGET} and not f-before,"actual restored joint scan delta")
    write(measured/"joint-scan-verdict.json",{"identities":len(seen),"remaining_matches":len(f),"removed":sorted(before-f),"introduced":sorted(f-before),"same_historical_snapshot":True,"scanner_records_unsuppressed":True,"actual_restored_intelligence_physical_scope":True,"actual_restored_node_red_scope":True,"formal_repair45":False,"production_clearance":False})
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="compare":compare(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="rescan":rescan(*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
