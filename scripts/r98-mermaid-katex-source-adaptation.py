#!/usr/bin/env python3
"""Create a bounded, explicit upstream source adaptation and compare actual builds.
Not a Node-RED native install, publisher release, or accepted repair.
"""
import difflib,hashlib,importlib.util,io,json,pathlib,re,subprocess,sys,tarfile,zipfile

spec=importlib.util.spec_from_file_location("publisher",pathlib.Path(__file__).with_name("r98-repair45-publisher-review.py"))
pub=importlib.util.module_from_spec(spec);spec.loader.exec_module(pub)
R=pub.require
HEAD="dcb694ddb58dc5ad3502e7e903cac05fd812eac3"
OLD="0.16.47";NEW="0.18.11"
SHA_OLD="ad2d1ab2f7fcc227019784320e8a2c5218ff6bb333b36df4136d10365ae29375"
SHA_NEW="a11d6ab44180c6e25a09108c6c391866d0600b49a61ef725368d567f4918ffc3"
BLOBS={"package.json":"5718ea85329f14e138a571df87f82fa311a7cc00","packages/mermaid/package.json":"570ad4b13dca2715d44d16af1f9849e8d837fc19","pnpm-lock.yaml":"02c6034224730b87cc32844dfab5e728d376a57e",".esbuild/build.ts":"c2e763481b2a61cdc4124f79d42c7330a1603fec","LICENSE":"2e5daebd2ad0fb200080a27d98aec5f04902acdd"}
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def git(root,*args):return subprocess.check_output(["git","-C",str(root),*args],text=True).strip()
def swap(raw,old,new,count):
    R(raw.count(old)==count,"exact source target occurrence count")
    return raw.replace(old,new)
def map_sources(raw):
    obj=json.loads(raw);p=obj["sources"];c=obj["sourcesContent"]
    R(obj["version"]==3 and len(p)==len(set(p))==len(c) and all(isinstance(s,str) for s in c),"source map")
    return {n:sha(s.encode("utf-8")) for n,s in zip(p,c)}
def old_archive(path):
    R(sha(path.read_bytes())=="643a72c8105ef6dbdb8cfb260b0faec484bc2ec60b993912d974a86f46170e59","publisher archive")
    with zipfile.ZipFile(path) as z:
        R(z.testzip() is None,"archive CRC")
        a=z.read("mermaid-11.17.2.tgz")
    R(sha(a)=="6ad2f42c3fc26bbf9e45cbb6d11898972573ea52b33a5f4ff51952899f950ffd","old publisher")
    with tarfile.open(fileobj=io.BytesIO(a)) as t:
        return t.extractfile("package/dist/mermaid.min.js").read(),t.extractfile("package/dist/mermaid.min.js.map").read()
def prepare(root,candidate,original_zip,publishers,out):
    out.mkdir(parents=True,exist_ok=False);publishers.mkdir(parents=True,exist_ok=False)
    for p in (root,candidate):
        R(git(p,"rev-parse","HEAD")==HEAD and not git(p,"status","--porcelain"),"clean exact source")
        for n,h in BLOBS.items():R(git(p,"hash-object",n)==h,"exact upstream blob "+n)
    original_js,original_map=old_archive(original_zip)
    sources=map_sources(original_map); own=[]
    for n,h in sources.items():
        if not n.startswith("../src/"):continue
        rel=pathlib.PurePosixPath(n.removeprefix("../"))
        R(".." not in rel.parts,"source path")
        p=root/"packages/mermaid"/rel
        own.append({"path":str(rel),"exists":p.is_file(),"source_map_sha256":h,"checkout_sha256":sha(p.read_bytes()) if p.is_file() else None})
    write(out/"upstream-source-comparison.json",own)
    a=pub.fetch("katex",OLD,publishers);b=pub.fetch("katex",NEW,publishers)
    R(a["sha256"]==SHA_OLD and b["sha256"]==SHA_NEW and a["license"]==b["license"]=="MIT","exact authentic KaTeX archives")
    f=("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies","bin","engines")
    delta={k:{"before":a["manifest"].get(k),"after":b["manifest"].get(k)} for k in f if (a["manifest"].get(k) or {})!=(b["manifest"].get(k) or {})}
    write(out/"target-publisher-declarations.json",{"before":a["manifest"],"after":b["manifest"],"closure_changes":delta,"before_sha256":SHA_OLD,"after_sha256":SHA_NEW})
    R(not delta and a["manifest"]["dependencies"]=={"commander":"^8.3.0"},"target runtime or engine closure changed")
    path="packages/mermaid/package.json"
    before=(root/path).read_bytes();after=swap(before,b'"katex": "^0.16.47"',b'"katex": "0.18.11"',1)
    orig=json.loads(before);changed=json.loads(after);orig["dependencies"]["katex"]="0.18.11";R(orig==changed,"only explicit target declaration")
    lock=(root/"pnpm-lock.yaml").read_bytes()
    candidate_lock=swap(lock,b"katex:\n        specifier: ^0.16.47\n        version: 0.16.47",b"katex:\n        specifier: 0.18.11\n        version: 0.18.11",1)
    candidate_lock=swap(candidate_lock,b"katex@0.16.47:",b"katex@0.18.11:",2)
    candidate_lock=swap(candidate_lock,a["integrity"].encode(),b["integrity"].encode(),1)
    inv=swap(candidate_lock,b["integrity"].encode(),a["integrity"].encode(),1)
    inv=swap(inv,b"katex@0.18.11:",b"katex@0.16.47:",2)
    inv=swap(inv,b"katex:\n        specifier: 0.18.11\n        version: 0.18.11",b"katex:\n        specifier: ^0.16.47\n        version: 0.16.47",1)
    R(inv==lock,"all non-target lock bytes invariant")
    (candidate/path).write_bytes(after);(candidate/"pnpm-lock.yaml").write_bytes(candidate_lock)
    R(set(git(candidate,"diff","--name-only").splitlines())=={path,"pnpm-lock.yaml"} and not git(root,"status","--porcelain"),"only candidate inputs changed")
    patch=subprocess.check_output(["git","-C",str(candidate),"diff","--",path,"pnpm-lock.yaml"])
    (out/"explicit-source-adaptation.patch").write_bytes(patch)
    write(out/"source-adaptation.json",{"upstream_commit":HEAD,"original_manifest_sha256":sha(before),"candidate_manifest_sha256":sha(after),"original_lock_sha256":sha(lock),"candidate_lock_sha256":sha(candidate_lock),"original_map_sha256":sha(original_map),"original_bundle_sha256":sha(original_js),"target_version":NEW,"target_archive_sha256":SHA_NEW,"other_lock_bytes_equal":True,"non_target_source_unchanged":True,"source_map_own_checkout_matches":sum(x["source_map_sha256"]==x["checkout_sha256"] for x in own),"source_map_own_records":len(own),"source_adaptation_prepared":True,"native_build_passed":False,"formal_repair45":False})
    print((out/"source-adaptation.json").read_text(),flush=True)
def compare(root,candidate,original_zip,publishers,out):
    pub_js,pub_map=old_archive(original_zip)
    oldjs=(root/"packages/mermaid/dist/mermaid.min.js").read_bytes();newjs=(candidate/"packages/mermaid/dist/mermaid.min.js").read_bytes()
    oldmap=(root/"packages/mermaid/dist/mermaid.min.js.map").read_bytes();newmap=(candidate/"packages/mermaid/dist/mermaid.min.js.map").read_bytes()
    reference=map_sources(pub_map);old=map_sources(oldmap);new=map_sources(newmap)
    def target(n):return "/node_modules/katex/" in n
    old_target={n:h for n,h in old.items() if target(n)};new_target={n:h for n,h in new.items() if target(n)}
    old_non={n:h for n,h in old.items() if not target(n)};new_non={n:h for n,h in new.items() if not target(n)}
    with tarfile.open(publishers/("katex-"+NEW+".tgz")) as t: target_hash=sha(t.extractfile("package/dist/katex.mjs").read())
    marker=re.findall(rb'"renderToHTMLTree"\),[\w$]+="(\d+\.\d+\.\d+)"',newjs)
    adap=json.loads((out/"source-adaptation.json").read_text())
    original_lock=(root/"pnpm-lock.yaml").read_bytes();candidate_lock=(candidate/"pnpm-lock.yaml").read_bytes()
    verdict={"upstream_commit":HEAD,"original_bundle_sha256":sha(oldjs),"candidate_bundle_sha256":sha(newjs),"original_official_bundle_byte_equal":oldjs==pub_js,"original_mapped_sources_equal":old==reference,"original_mapped_records":len(old),"candidate_mapped_records":len(new),"non_target_mapped_sources_equal":old_non==new_non,"non_target_added":sorted(new_non.keys()-old_non.keys()),"non_target_removed":sorted(old_non.keys()-new_non.keys()),"non_target_changed":sorted(n for n in old_non.keys()&new_non.keys() if old_non[n]!=new_non[n]),"old_target_sources":old_target,"new_target_sources":new_target,"candidate_target_source_exact":len(new_target)==1 and list(new_target.values())==[target_hash] and all("katex@"+NEW in n for n in new_target),"candidate_embedded_version_markers":[v.decode() for v in marker],"frozen_inputs_equal_after_build":sha(original_lock)==adap["original_lock_sha256"] and sha(candidate_lock)==adap["candidate_lock_sha256"] and sha((root/"packages/mermaid/package.json").read_bytes())==adap["original_manifest_sha256"] and sha((candidate/"packages/mermaid/package.json").read_bytes())==adap["candidate_manifest_sha256"],"formal_repair45":False}
    verdict["strict_source_build_candidate"]=all(verdict[k] for k in ("original_official_bundle_byte_equal","original_mapped_sources_equal","non_target_mapped_sources_equal","candidate_target_source_exact","frozen_inputs_equal_after_build")) and marker==[NEW.encode()]
    write(out/"source-build-verdict.json",verdict);print(json.dumps(verdict),flush=True)
    R(verdict["strict_source_build_candidate"],"strict actual source build gate")
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare(*[pathlib.Path(s).resolve() for s in sys.argv[2:]])
    elif sys.argv[1]=="compare":compare(*[pathlib.Path(s).resolve() for s in sys.argv[2:]])
    else:raise ValueError("mode")
