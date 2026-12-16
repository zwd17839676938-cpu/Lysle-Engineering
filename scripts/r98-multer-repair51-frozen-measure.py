#!/usr/bin/env python3
"""Measure ordinary frozen/offline repair51 installation against independently
verified native evidence. A mismatch is an actual failure, not a reconstruction
pass. No payloads are copied from the native reference and no acceptance is granted."""
import hashlib,importlib.util,json,pathlib,sys,zipfile,posixpath,re,stat

def require(v,msg):
    if not v:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n")
def bind(archive,meta,output):
    info=load(meta);raw=archive.read_bytes()
    require(info["name"]=="r98-multer-repair51-native-candidate-evidence" and not info["expired"] and info["workflow_run"]["id"]==49934230777 and info["workflow_run"]["head_sha"]=="911bb2c3ade76eb573a663b8f3df4284c7c6bc54","exact successful native run metadata")
    require(info["size_in_bytes"]==len(raw) and info["digest"]=="sha256:"+sha(raw),"native archive exact API digest")
    z=zipfile.ZipFile(archive);names=set(z.namelist())
    require(len(names)==len(z.namelist()) and z.testzip() is None,"native CRC and unique members")
    for x in z.infolist():
        q=pathlib.PurePosixPath(x.filename);require(not q.is_absolute() and ".." not in q.parts and "\\" not in x.filename and not stat.S_ISLNK(x.external_attr>>16),"safe archive member")
    def sums(name):
        seen=set();prefix=posixpath.dirname(name)
        for line in z.read(name).decode().splitlines():
            match=re.fullmatch(r"([a-f0-9]{64}) [ *](.+)",line);require(match is not None,"manifest syntax")
            h,k=match.groups();require(not pathlib.PurePosixPath(k).is_absolute() and ".." not in pathlib.PurePosixPath(k).parts,"safe hash path")
            k=posixpath.normpath(posixpath.join(prefix,k))
            require(k not in seen and sha(z.read(k))==h,"actual internal digest "+k);seen.add(k)
        covered={k for k in names if k.startswith(prefix+"/")} if prefix else names
        excluded={name} if prefix else {k for k in names if k.endswith("SHA256SUMS")}
        require(seen|excluded==covered,"complete manifest coverage "+name)
        return len(seen)
    counts={n:sums(n) for n in sorted(names) if n.endswith("SHA256SUMS")}
    pre="r98-multer51-native/";require(pre+"SHA256SUMS" in counts and "SHA256SUMS" in counts,"native hash manifests")
    v=json.loads(z.read(pre+"summary.json"));require(v["native_candidate_gate"] and v["actual_original_server_passed"] and v["actual_full_scan_identities"]==2278 and v["actual_remaining_matches"]==139 and not v["formal_repair"],"actual native success, not formal acceptance")
    nested=json.loads(z.read(pre+"nested-preservation-proof.json"));require(nested["equal"] and nested["before"]==nested["after"] and nested["registered_nested_packages"]==0 and nested["prior_failure_artifact"]==17058500718,"actual nested preservation")
    output.mkdir(mode=0o700)
    for n in names:
        if n.startswith(pre):
            dst=output/n.removeprefix(pre);dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(z.read(n))
    write(output/"native-archive-binding.json",{"artifact":info["id"],"bytes":len(raw),"sha256":sha(raw),"crc_members":len(names),"hash_counts":counts,"native_run":49934230777,"formal_repair":False})
def measure(root,ctx,native,archived,out,rc,script):
    spec=importlib.util.spec_from_file_location("native51",script);p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);m=p.m
    # Compare deterministic native records from a new run to the earlier independently archived run.
    files=("candidate-npm.json","candidate-physical.json","scope.json","scan-input.json","scan-verdict.json","native-verdict.json","candidate-package.json","candidate.lock","candidate-probe.json","candidate-ajv-probe.json","candidate-uuid9-probe.json","candidate-uuid8-probe.json","summary.json")
    for n in files:require((native/n).read_bytes()==(archived/n).read_bytes(),"independent repeat native record "+n)
    for n in ("patch-proof.json","nested-preservation-proof.json"):
        a=load(native/n);b=load(archived/n)
        if n=="patch-proof.json":require(a["non_target_tree_equal"] and b["non_target_tree_equal"] and a["non_target_tree"]["entries"]==b["non_target_tree"]["entries"] and {k:v for k,v in a.items() if k!="non_target_tree"}=={k:v for k,v in b.items() if k!="non_target_tree"},"independent within-run tree invariants")
        else:require(a["equal"] and b["equal"] and a["before"]==a["after"] and b["before"]==b["after"],"independent within-run nested invariants")
    require((root/"package.json").read_bytes()==(ctx/"candidate-package.json").read_bytes() and (root/"yarn.lock").read_bytes()==(ctx/"candidate.lock").read_bytes(),"fresh frozen root and lock exact")
    actual=m.inventory(root);write(out/"candidate-physical.json",actual)
    a=m.rows(load(native/"candidate-physical.json"));b=m.rows(actual)
    physical={"expected":len(a),"actual":len(b),"missing":sorted(a.keys()-b.keys()),"extra":sorted(b.keys()-a.keys()),"changed":[{"path":k,"expected":a[k],"actual":b[k]} for k in sorted(a.keys()&b.keys()) if a[k]!=b[k]]}
    write(out/"physical-delta.json",physical)
    g=m.graph((native/"candidate-npm.json").read_bytes())
    try:
        h=m.graph((out/"candidate-npm.json").read_bytes());logical={"expected":len(g),"actual":len(h),"missing":[list(k) for k in sorted(g.keys()-h.keys())],"extra":[list(k) for k in sorted(h.keys()-g.keys())],"changed":[{"path":list(k),"expected":g[k],"actual":h[k]} for k in sorted(g.keys()&h.keys()) if g[k]!=h[k]]}
        graph_ok=h==g
    except Exception as e:logical={"graph_parse_error":str(e)};graph_ok=False
    write(out/"logical-delta.json",logical)
    expected_ids=m.ids(a);actual_ids=m.ids(b)
    verdict={"actual_ordinary_offline_lifecycle":True,"npm_ls_exit":int(rc),"strict_ordinary_topology_gate_passed":int(rc)==0 and a==b and graph_ok,"native_reference_repeated_and_matched":True,"physical_inventory_equal":a==b,"logical_graph_equal":graph_ok,"identity_sets_equal":expected_ids==actual_ids,"identity_removed":sorted(expected_ids-actual_ids),"identity_introduced":sorted(actual_ids-expected_ids),"explicit_reconstruction_verified":False,"original_application_replay_verified":False,"independent_acceptance":False,"formal_repair":False}
    write(out/"ordinary-verdict.json",verdict);print(json.dumps(verdict))
    require(verdict["strict_ordinary_topology_gate_passed"],"actual ordinary frozen topology differs; preserve evidence and require exact measured explicit reconstruction")
if __name__=="__main__":
    if sys.argv[1]=="bind":bind(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="measure":measure(*map(pathlib.Path,sys.argv[2:7]),sys.argv[7],pathlib.Path(sys.argv[8]))
    else:raise ValueError("mode")
