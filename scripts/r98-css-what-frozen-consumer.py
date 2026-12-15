#!/usr/bin/env python3
"""Independent frozen Yarn consumer closure test with the actual candidate lock.
A bounded reinstall, not evidence of full application reinstall."""
import pathlib,sys,json,hashlib,importlib.util,zipfile,shutil
s=importlib.util.spec_from_file_location("native",pathlib.Path(__file__).with_name("r98-css-what-native-candidate.py"))
m=importlib.util.module_from_spec(s);s.loader.exec_module(m);R=m.R
def prepare(orig,out,root):
    out.mkdir();root.mkdir()
    z=m.prior.verify_archive(orig/"16931927783.zip",2927519,"d42b137611e2e1f11ead11d7c41c5ab360c55e55730d59d79a3e9050d881acce",82,81)
    f=m.prior.verify_archive(orig/"16929644274.zip",54531,"2bf79cd88ce3a40ae81285d822120c20f60b559dcc2521ee69b5d95bb652cb52",16,15)
    p=m.prior.load(z,"r98-css-native/patch-proof.json");q=m.prior.load(f,"fixture-provenance.json");r=m.prior.load(f,"publisher-records.json")
    lock=z.read("r98-css-native/candidate.lock")
    R(m.sha(lock)==p["candidate_lock_sha256"],"exact full candidate lock")
    (root/"yarn.lock").write_bytes(lock)
    m.write(root/"package.json",{"name":"r98-css-frozen-consumer","version":"1.0.0","private":True,"dependencies":{"cheerio":"1.0.0"}})
    local=root/"r98-local";local.mkdir();cache=out/"publisher";cache.mkdir()
    for x in p["local_parents"]:
        name,v=x["name"],x["version"];record=m.pub.fetch(name,v,cache)
        R(record==r[name+"@"+v],"exact parent publisher")
        files=m.members((cache/(name+"-"+v+".tgz")).read_bytes())
        raw,mode=files["package.json"];new,count=m.re.subn(rb'("css-what"\s*:\s*)"\^6\.1\.0"',lambda a:a[1]+b'"8.1.0"',raw)
        R(count==1 and m.sha(new)==x["candidate_manifest_sha256"],"exact adaptation")
        files["package.json"]=(new,mode);archive=m.tar(files)
        R(m.sha(archive)==x["local_sha256"] and m.integrity(archive)==x["local_integrity"],"exact deterministic native candidate parent archive")
        (root/x["local_archive"]).write_bytes(archive)
    m.write(out/"proof.json",p)
    (out/"original-lock.sha256").write_text(m.sha(lock)+"\n")
    (out/"expected-npm.json").write_bytes(f.read("candidate-npm.json"))
    (out/"expected-probe.json").write_bytes(f.read("candidate-probe.json"))
def verify(root,out):
    p=m.read(out/"proof.json")
    R(m.fs(root/"yarn.lock")==p["candidate_lock_sha256"],"frozen lock bytes unchanged")
    a=m.graph((out/"expected-npm.json").read_bytes());b=m.graph((out/"offline-npm.json").read_bytes())
    R(a==b and len(b)==49,"strict actual logical graph")
    for x in p["local_parents"]:
        tar=(root/x["local_archive"]).read_bytes()
        R(m.sha(tar)==x["local_sha256"],"retained local archive")
        m.original_package(root/"node_modules"/x["name"],m.members(tar))
    R(m.read(out/"offline-probe.json")==m.read(out/"expected-probe.json"),"actual frozen consumer results")
    m.write(out/"verdict.json",{"actual_frozen_consumer_reinstall":True,"full_candidate_lock_bytes_equal":True,"local_parent_archives_exact":True,"actual_logical_paths":49,"actual_assertions":145,"full_application_reinstall":False,"formal_repair":False})
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="verify":verify(*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
