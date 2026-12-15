#!/usr/bin/env python3
"""Verify parent declaration feasibility against real archives, without overriding any selector."""
import hashlib,io,json,pathlib,re,subprocess,sys,tarfile,zipfile,importlib.util
spec=importlib.util.spec_from_file_location("publisher",pathlib.Path(__file__).with_name("r98-repair45-publisher-review.py"))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
R=m.require
def original(path,digest,count,inner):
    R(m.sha(path.read_bytes())==digest,"original archive identity")
    z=zipfile.ZipFile(path);R(len(z.namelist())==count==len(set(z.namelist())) and z.testzip() is None,"original CRC")
    checked={}
    for l in z.read("SHA256SUMS").decode().splitlines():
        h,n=l.split("  ",1);n=pathlib.PurePosixPath(n).as_posix()
        R(n not in checked and n!="SHA256SUMS" and m.sha(z.read(n))==h,"original member digest")
        checked[n]=h
    R(len(checked)==inner and set(checked)|{"SHA256SUMS"}==set(z.namelist()),"manifest coverage")
    return z
def load(z,n):return json.loads(z.read(n))
def main():
    native,review,nodeproof,out=map(pathlib.Path,sys.argv[1:]);out.mkdir(mode=0o700)
    a=original(native,"b3a804a8504fd3b9b75be70aec7c77823d9dc8692b9895298f085b5ef0c5300a",79,78)
    r=original(review,"4dc503cb0195d251a27b167d89b6a61034caaae6bd73aaee98f80f46a11ba741",26,25)
    b=original(nodeproof,"de13862a423ee79ec2f8142c21d451eb82d4d826137949ee5f5f0d972ed98cd2",33,32)
    records=load(r,"publisher-records.json");locks=m.lock(a.read("diff-candidate.lock").decode())
    R(("version","6.1.0") in locks["css-what@^6.1.0"] and ("integrity",records["css-what@6.1.0"]["integrity"]) in locks["css-what@^6.1.0"],"actual css-what selector")
    lock=load(b,"after-package-lock.json");p=lock["packages"];mermaid=p["node_modules/mermaid"]
    R(p[""]["devDependencies"]["mermaid"]=="11.17.2" and mermaid["version"]=="11.17.2" and mermaid["dependencies"]["katex"]=="^0.16.47","original parent pins")
    R(p["node_modules/katex"]["integrity"]==records["katex@0.16.47"]["integrity"] and p["node_modules/css-what"]["integrity"]==records["css-what@6.2.2"]["integrity"],"actual old archive integrity")
    scope={tuple(x) for x in load(a,"diff-scope.json")["Node-RED native archive"]};prior={tuple(x) for x in load(b,"after-identities.json")}
    R(len(scope)==900 and len(prior)==895 and ("npm","mermaid","11.17.2") in scope and ("npm","katex","0.16.47") in scope,"baseline identity distinction")
    fields=("dependencies","optionalDependencies","peerDependencies","peerDependenciesMeta","bundledDependencies","bundleDependencies","engines","os","cpu","bin","license")
    old=m.fetch("mermaid","11.17.2",out);R(old["integrity"]==mermaid["integrity"],"official parent identity")
    R(old["manifest"]["dependencies"]==mermaid["dependencies"],"original declared parent dependencies")
    pack=json.loads(m.get("https://registry.npmjs.org/mermaid",30000000))
    version=lambda s:tuple(map(int,s.split(".")))
    versions=sorted((v for v in pack["versions"] if re.fullmatch(r"\d+\.\d+\.\d+",v) and version(v)>version("11.17.2")),key=version,reverse=True)
    semver_path=pathlib.Path(subprocess.check_output(["npm","root","-g"],text=True).strip())/"npm/node_modules/semver"
    def satisfies(v,selector):
        return subprocess.run(["node","-e","const s=require(process.argv[1]);process.exit(s.satisfies(process.argv[2],process.argv[3])?0:1)",str(semver_path),v,selector]).returncode==0
    R(not satisfies("0.18.2","^0.16.47"),"old selector exclusion")
    candidates=[]
    for v in versions[:5]:
        meta=pack["versions"][v];sel=(meta.get("dependencies") or {}).get("katex")
        row={"version":v,"katex_selector":sel,"supports_fixed_katex":bool(sel and satisfies("0.18.2",sel)),"publisher_verified":False}
        if row["supports_fixed_katex"]:
            candidate=m.fetch("mermaid",v,out);row["publisher_verified"]=True
            x,y=old["manifest"],candidate["manifest"]
            changes={k:{"before":x.get(k),"after":y.get(k)} for k in fields if x.get(k)!=y.get(k)}
            xp,yp=dict(x.get("dependencies",{})),dict(y.get("dependencies",{}));xp.pop("katex",None);yp.pop("katex",None)
            scripts=("preinstall","install","postinstall","prepare")
            row.update({"declaration_changes":changes,"other_dependency_selectors_equal":xp==yp,"other_fields_equal":all(k=="dependencies" for k in changes),"lifecycle_equal":all(x.get("scripts",{}).get(k)==y.get("scripts",{}).get(k) for k in scripts),"sha256":candidate["sha256"]})
            row["eligible_for_native_candidate"]=row["other_dependency_selectors_equal"] and row["other_fields_equal"] and row["lifecycle_equal"]
        candidates.append(row)
    for v in ("0.16.47","0.18.2"):
        raw=r.read("katex-"+v+".tgz");R(m.sha(raw)==records["katex@"+v]["sha256"],"official KaTeX")
        dest=out/("katex-"+v);dest.mkdir()
        with tarfile.open(fileobj=io.BytesIO(raw)) as t:
            for x in t:
                q=pathlib.PurePosixPath(x.name);R(not q.is_absolute() and q.parts[0]=="package" and ".." not in q.parts,"tar path")
                if x.isdir():continue
                R(x.isfile() and len(q.parts)>1,"tar member")
                pth=dest.joinpath(*q.parts[1:]);pth.parent.mkdir(parents=True,exist_ok=True)
                with pth.open("xb") as f:f.write(t.extractfile(x).read())
    result={"original_archives_verified":3,"zip_members":138,"inner_hashes_where_complete":135,"css_what_actual_selector":"^6.1.0","css_what_old_integrity_verified":True,"node_red_historical_lock_identities":895,"accepted_node_red_scope_identities":900,"old_proof_not_full_accepted_scope":True,"original_mermaid":"11.17.2","original_mermaid_root_dev_selector":"11.17.2","original_katex_selector":"^0.16.47","original_katex_dev_only":bool(p["node_modules/katex"].get("dev")),"fixed_katex_excluded_by_original_selector":True,"latest_mermaid":pack["dist-tags"]["latest"],"newer_stable_versions":len(versions),"reviewed_newer_versions":candidates,"formal_repair":False,"native_node_red_install":False}
    (out/"parent-review.json").write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=="__main__":main()
