#!/usr/bin/env python3
"""Check exact retained parent constraints and new registry opportunities, not a candidate install."""
import hashlib,importlib.util,json,pathlib,re,subprocess,sys,zipfile
spec=importlib.util.spec_from_file_location("publisher",pathlib.Path(__file__).with_name("r98-repair45-publisher-review.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
R=m.require
def main():
    native,node58,out=map(pathlib.Path,sys.argv[1:]);out.mkdir(mode=0o700)
    for p,h in ((native,"b3a804a8504fd3b9b75be70aec7c77823d9dc8692b9895298f085b5ef0c5300a"),(node58,"de13862a423ee79ec2f8142c21d451eb82d4d826137949ee5f5f0d972ed98cd2")):
        R(m.sha(p.read_bytes())==h,"original identity")
    a,b=zipfile.ZipFile(native),zipfile.ZipFile(node58)
    R(a.testzip() is None and b.testzip() is None,"original CRC")
    locks=m.lock(a.read("diff-candidate.lock").decode());nlock=json.loads(b.read("after-package-lock.json"))["packages"]
    def graph(raw):
        g={}
        def walk(x,chain=()):
            R(not x.get("problems"),"npm graph problems")
            for n,v in x.get("dependencies",{}).items():
                k=chain+(n,);g[k]=v.get("version");walk(v,k)
        walk(json.loads(raw));return g
    graphs={"intelligence":graph(a.read("diff-candidate-npm.json")),"node-red":graph(b.read("after-native-npm.json"))}
    R(len(graphs["intelligence"])==2177 and len(graphs["node-red"])==1715,"accepted paths")
    version=lambda s:tuple(map(int,s.split(".")))
    semver=str(pathlib.Path(subprocess.check_output(["npm","root","-g"],text=True).strip())/"npm/node_modules/semver")
    def satisfy_pairs(pairs):
        return json.loads(subprocess.check_output(["node","-e","const s=require(process.argv[1]);let a=JSON.parse(process.argv[2]);console.log(JSON.stringify(a.map(([v,r])=>s.satisfies(v,r))))",semver,json.dumps(pairs)],text=True))
    cache={}
    def pack(n):
        if n not in cache:
            cache[n]=json.loads(m.get("https://registry.npmjs.org/"+n,30000000))
        return cache[n]
    def stable(n,old):
        return sorted([v for v in pack(n)["versions"] if re.fullmatch(r"\d+\.\d+\.\d+",v) and version(v)>version(old)],key=version)
    # Exact incoming declarations from current Yarn lock and original native npm v3 lock.
    cases=[("intelligence","css-select","5.1.0","css-what","8.1.0","^5.1.0"),("intelligence","cheerio-select","2.1.0","css-what","8.1.0","^2.1.0"),("node-red","css-select","4.3.0","css-what","8.1.0","^4.3.0"),("node-red","cheerio-select","1.6.0","css-what","8.1.0","^1.5.0")]
    reports=[]
    for scope,n,old,target,fixed,incoming in cases:
        g=graphs[scope];paths=[k for k,v in g.items() if k[-1]==n and v==old]
        R(paths,"actual parent paths")
        original=m.fetch(n,old,out)
        if scope=="node-red":
            R(nlock["node_modules/"+n]["version"]==old and nlock["node_modules/"+n]["integrity"]==original["integrity"],"original native parent lock")
        else:
            R(("version",old) in locks[n+"@"+incoming] and ("integrity",original["integrity"]) in locks[n+"@"+incoming],"original Yarn parent lock")
        manifest=original["manifest"];olddeps=manifest.get("dependencies",{})
        R(target in olddeps,"actual parent declaration")
        R(all(g[k+(target,)] in ("6.1.0","6.2.2") for k in paths),"actual css child")
        # No claim of eligibility based on metadata alone. Compare all stable newer records and exact existing child resolution.
        versions=stable(n,old);R(len(versions)<=150,"bounded version review")
        rows=[];supporting=[]
        metadata=pack(n)["versions"]
        selectors=[(v,(metadata[v].get("dependencies") or {}).get(target)) for v in versions]
        flags=satisfy_pairs([(fixed,s or "<0.0.0") for _,s in selectors])
        for (v,sel),support in zip(selectors,flags):
            if not support:continue
            y=metadata[v];deps=y.get("dependencies") or {};same_names=deps.keys()==olddeps.keys()
            direct_pairs=[(g[k+(d,)],r) for k in paths for d,r in deps.items() if d!=target and k+(d,) in g and isinstance(g[k+(d,)],str)]
            all_present=all(k+(d,) in g for k in paths for d in deps if d!=target)
            direct_ok=all_present and all(satisfy_pairs(direct_pairs)) if direct_pairs else all_present
            same_fields=all((manifest.get(f) or {})==(y.get(f) or {}) for f in ("optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies"))
            incoming_ok=satisfy_pairs([(v,incoming)])[0]
            row={"version":v,"target_selector":sel,"existing_incoming_selector_allows":incoming_ok,"same_dependency_names":same_names,"existing_other_children_satisfy":direct_ok,"other_closure_fields_equal":same_fields,"publisher_verified":False}
            if same_names and direct_ok and same_fields and incoming_ok:
                candidate=m.fetch(n,v,out);row["publisher_verified"]=True
                R((candidate["manifest"].get("dependencies") or {})==deps,"publisher declaration vs metadata")
                row["sha256"]=candidate["sha256"]
            rows.append(row)
        reports.append({"scope":scope,"parent":n,"old":old,"actual_paths":[list(k) for k in paths],"old_selector":olddeps[target],"incoming_selector":incoming,"newer_stable_versions":len(versions),"supporting_fixed_version":rows,"eligible_publisher_candidates":sum(x["publisher_verified"] for x in rows),"formal_repair":False})
    # Check the one omitted older Mermaid stable release, and actual publication status for two remaining single-path targets.
    mv=stable("mermaid","11.17.2");R(len(mv)>=6,"mermaid releases")
    older=mv[:-5];mr=[]
    for v in older:
        p=pack("mermaid")["versions"][v];sel=(p.get("dependencies") or {}).get("katex")
        ok=bool(sel and satisfy_pairs([("0.18.2",sel)])[0]);mr.append({"version":v,"katex_selector":sel,"supports_fixed_katex":ok})
    extras=[]
    for n,old,selector in (("ip","2.0.1","^2.0.1"),("expr-eval","2.0.2","^2.0.2"),("unzipper","0.10.14","^0.10.11")):
        paths=[k for k,v in graphs["intelligence"].items() if k[-1]==n and v==old]
        R(paths,"actual target paths");oldpub=m.fetch(n,old,out)
        R(("version",old) in locks[n+"@"+selector] and ("integrity",oldpub["integrity"]) in locks[n+"@"+selector],"actual old target lock")
        vs=stable(n,old);R(len(vs)<=150,"bounded version review")
        flags=satisfy_pairs([(v,selector) for v in vs])
        allowed=[v for v,ok in zip(vs,flags) if ok]
        extras.append({"name":n,"before":old,"paths":[list(k) for k in paths],"selector":selector,"latest":pack(n)["dist-tags"]["latest"],"newer_stable_versions":vs,"compatible_newer_stable_versions":allowed,"actual_new_install":False})
    result={"actual_node_red_paths":1715,"actual_intelligence_paths":2177,"parent_reviews":reports,"previously_unreviewed_mermaid":mr,"additional_publication_status":extras,"formal_repair":False}
    (out/"review.json").write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=="__main__":main()
