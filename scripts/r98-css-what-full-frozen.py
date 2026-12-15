#!/usr/bin/env python3
"""Measure a fresh full frozen dependency installation against the accepted graph.
Direct frozen installation may not reproduce historically grafted topology; fail closed."""
import importlib.util,pathlib,sys,json
s=importlib.util.spec_from_file_location("consumer",pathlib.Path(__file__).with_name("r98-css-what-frozen-consumer.py"))
c=importlib.util.module_from_spec(s);s.loader.exec_module(c);m=c.m;R=m.R
def prep(orig,out,root):
    c.prepare(orig,out,root)
    z=m.prior.verify_archive(orig/"16931927783.zip",2927519,"d42b137611e2e1f11ead11d7c41c5ab360c55e55730d59d79a3e9050d881acce",82,81)
    (root/"package.json").write_bytes(z.read("diff-candidate-package.json"))
    (out/"expected-full-original-npm.json").write_bytes(z.read("diff-candidate-npm.json"))
    (out/"expected-full-original-physical.json").write_bytes(z.read("diff-candidate-inventory.json"))
    (out/"expected-root.sha256").write_text(m.fs(root/"package.json")+"\n")
    f=m.prior.verify_archive(orig/"16929644274.zip",54531,"2bf79cd88ce3a40ae81285d822120c20f60b559dcc2521ee69b5d95bb652cb52",16,15)
    record=m.pub.fetch("css-what","8.1.0",out/"publisher")
    R(record==m.prior.load(f,"publisher-records.json")["css-what@8.1.0"],"exact target publisher")
def verify(root,out):
    p=m.read(out/"proof.json")
    R(m.fs(root/"yarn.lock")==p["candidate_lock_sha256"] and m.fs(root/"package.json")== (out/"expected-root.sha256").read_text().strip(),"frozen full input bytes")
    a=m.graph((out/"expected-full-original-npm.json").read_bytes());b=m.graph((out/"full-offline-npm.json").read_bytes())
    wanted={k:("8.1.0" if k[-1]=="css-what" and v=="6.1.0" else v) for k,v in a.items()}
    R(len(a)==2177 and sum(v is None for v in a.values())==159 and sum(a[k]!=wanted[k] for k in a)==2,"exact original expected graph")
    changes=[{"path":list(k),"expected_present":k in wanted,"actual_present":k in b,"expected":wanted.get(k),"actual":b.get(k)} for k in sorted(wanted.keys()|b.keys()) if k not in wanted or k not in b or wanted[k]!=b[k]]
    orig=m.rows(m.read(out/"expected-full-original-physical.json"));inv=m.inventory(root);actual=m.rows(inv)
    expected=dict(orig)
    for x in p["local_parents"]:
        k="node_modules/"+x["name"];expected[k]=dict(expected[k],manifest_sha256=x["candidate_manifest_sha256"])
    k="node_modules/css-what";target=(out/"publisher/css-what-8.1.0.tgz").read_bytes()
    R(m.sha(target)==p["target_publisher_sha256"],"official target digest")
    files=m.members(target);m.original_package(root/k,files)
    expected[k]=dict(expected[k],version="8.1.0",manifest_sha256=m.sha(files["package.json"][0]))
    for x in p["local_parents"]:
        m.original_package(root/"node_modules"/x["name"],m.members((root/x["local_archive"]).read_bytes()))
    changes_p=[{"path":k,"expected":expected.get(k),"actual":actual.get(k)} for k in sorted(expected.keys()|actual.keys()) if expected.get(k)!=actual.get(k)]
    m.write(out/"full-graph-delta.json",changes);m.write(out/"full-physical-delta.json",changes_p);m.write(out/"full-offline-physical.json",inv)
    v={"full_direct_frozen_reinstall_measured":True,"actual_logical_paths":len(b),"expected_logical_paths":2177,"actual_physical_roots":len(actual),"expected_physical_roots":1042,"actual_identities":len(m.ids(actual)),"graph_differences":len(changes),"physical_differences":len(changes_p),"frozen_lock_and_root_equal":True,"actual_local_parent_bytes_equal":True,"full_candidate_gate":not changes and not changes_p,"formal_repair":False}
    m.write(out/"full-verdict.json",v);print(json.dumps(v),flush=True)
    R(not changes and not changes_p and len(m.ids(actual))==922,"direct frozen topology does not reproduce accepted grafted application")
    R(m.read(out/"full-offline-probe.json")==m.read(out/"expected-probe.json"),"full offline actual consumer results")
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="verify":verify(*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
