#!/usr/bin/env python3
"""Bind actual full dual CSS joint deployments and restored inventories to the
successful independent frozen native candidate. Old repair46 controls remain separate."""
import pathlib,sys,importlib.util,shutil,json
s=importlib.util.spec_from_file_location("dual",pathlib.Path(__file__).with_name("r98-css-what-dual-native.py"))
d=importlib.util.module_from_spec(s);s.loader.exec_module(d);m=d.m;R=d.R
def prep(orig,out,ctx):
    d.prep(orig,out,ctx)
    z=m.prior.verify_archive(orig/"16948472382.zip",922361,"58344f6ce28ff161e87a53d2f2b2c17e00c508d403bb56fd9cf46b4cd084ea3b",38,37)
    v=m.prior.load(z,"scan-verdict.json")
    R(v["actual_identities"]==2282 and v["remaining_matches"]==153 and not v["introduced"] and len(v["removed"])==3,"actual complete native scan")
    expected=ctx/"native";expected.mkdir()
    for label,paths,roots,ids,assertions in (("red",1715,1013,900,165),("ren",1208,617,610,119)):
        p=expected/label;p.mkdir()
        v=m.prior.load(z,label+"/verdict.json")
        R(v["actual_logical_paths"]==paths and v["actual_physical_roots"]==roots and v["actual_identities"]==ids and v["actual_consumer_assertions_each"]==assertions and v["non_target_graph_differences"]==v["non_target_manifest_differences"]==0,"actual native "+label)
        for n in ("actual-npm.json","actual-physical.json","candidate-package-lock.json","candidate-package.json","candidate-probe.json","original-probe.json","control-physical.json","verdict.json","stage.json"):
            (p/n).write_bytes(z.read(label+"/"+n))
    for n in ("scope.json","osv-result.json","scan-verdict.json"):
        (expected/n).write_bytes(z.read(n))
    R(m.read(out/"control-scope.json")==m.prior.load(z,"control-scope.json") and m.read(out/"control-findings.json")==m.prior.load(z,"control-findings.json"),"accepted baseline equality")
def check(root,ctx,out,label,stage):
    p=out/label;expected=ctx/"native"/label
    d.verify(root,ctx,out,label)
    R(m.graph((p/"actual-npm.json").read_bytes())==m.graph((expected/"actual-npm.json").read_bytes()),"actual frozen native graph "+label)
    R(m.read(p/"actual-physical.json")==m.read(expected/"actual-physical.json"),"actual frozen native manifest inventory")
    for n in ("candidate-package-lock.json","candidate-package.json","candidate-probe.json","original-probe.json","control-physical.json","verdict.json","stage.json"):
        R((p/n).read_bytes()==(expected/n).read_bytes(),"actual native exact "+label+"/"+n)
    R(stage in ("build","deployed","restored"),"stage")
    if stage!="build":
        # Record actual deployed/restored graph and physical inventory, not the
        # prior native artifact. The ordinary verifier reads actual current files.
        for n in ("actual-npm.json","actual-physical.json","candidate-probe.json","verdict.json"):
            shutil.copyfile(p/n,p/(stage+"-"+n))
    m.write(p/(stage+"-binding.json"),{"stage":stage,"actual_native_graph_equal":True,"actual_native_physical_equal":True,"actual_native_frozen_inputs_equal":True,"actual_consumer_equal":True,"formal_repair":False})
def scope(out,ctx,intelligence,control):
    s=m.read(out/"control-scope.json")
    R(s==m.read(control),"exact separate repair46 control scope")
    inv=m.read(intelligence);R(not inv["gaps"] and len(inv["rows"])==1045,"actual Intelligence physical inventory")
    ids={("npm",r["name"],r["version"]) for r in inv["rows"]}
    R(ids=={tuple(x) for x in s["merged-intelligence"]} and len(ids)==922,"retained actual Intelligence identity scope")
    for label in ("red","ren"):
        R(m.read(out/label/"restored-binding.json")["actual_native_physical_equal"],"actual postrecovery scope "+label)
    d.scope(out)
    R(m.read(out/"scope.json")==m.read(ctx/"native/scope.json"),"exact full actual native candidate scope")
def scan(out,ctx):
    d.scan(out)
    R(m.prior.findings(m.read(out/"osv-result.json"))==m.prior.findings(m.read(ctx/"native/osv-result.json")),"actual recovered scan equals independent native sets")
    R(m.read(out/"scan-verdict.json")==m.read(ctx/"native/scan-verdict.json"),"actual scan verdict")
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="prepare":prep(*map(pathlib.Path,sys.argv[2:]))
    elif mode=="check":check(*map(pathlib.Path,sys.argv[2:5]),*sys.argv[5:])
    elif mode=="scope":scope(*map(pathlib.Path,sys.argv[2:]))
    elif mode=="scan":scan(*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
