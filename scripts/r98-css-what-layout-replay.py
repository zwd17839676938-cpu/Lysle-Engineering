#!/usr/bin/env python3
"""Replay measured historic physical layout from a clean frozen installation.
No new package identities, no npm error suppression, no mutation of stable roots.
Direct Yarn install remains a distinct failed topology gate.
"""
import pathlib,sys,importlib.util,hashlib,os,shutil,json
s=importlib.util.spec_from_file_location("full",pathlib.Path(__file__).with_name("r98-css-what-full-frozen.py"))
f=importlib.util.module_from_spec(s);s.loader.exec_module(f);m=f.m;R=m.R
PREFIX="r98-css-native/"
def archive(orig):
    a=m.prior.verify_archive(orig/"16941945850.zip",3463426,"b0b104ebc3cc89f0a4a09416e1198543f2df5a4dc1cb3b8ceac01e846b7a1d15",100,None)
    b=m.prior.verify_archive(orig/"16941915795.zip",275134,"6228c8334d13adbefdcdd7f6764d0fdd33e3197aaf7e0d561a5ab804cf1d8acf",20,19)
    for prefix,count in (("",98),(PREFIX,17)):
        seen=set()
        for line in a.read(prefix+"SHA256SUMS").decode().splitlines():
            h,n=line.split("  ",1);n=prefix+n.removeprefix("./")
            R(n not in seen and m.sha(a.read(n))==h,"native archive internal hash");seen.add(n)
        if not prefix:R(len(seen)==count and seen|{"SHA256SUMS",PREFIX+"SHA256SUMS"}==set(a.namelist()),"outer coverage")
        else:R(seen|{prefix+"SHA256SUMS"}=={n for n in a.namelist() if n.startswith(prefix)},"inner coverage")
    return a,b
def prep(orig,out,root):
    f.prep(orig,out,root)
    a,b=archive(orig)
    v=m.prior.load(a,PREFIX+"native-verdict.json")
    R(v["actual_logical_paths"]==2177 and v["actual_physical_roots"]==1042 and v["non_target_graph_differences"]==v["non_target_manifest_differences"]==0,"actual successful native candidate")
    for n in ("candidate-npm.json","candidate-physical.json","scope.json","expected.json","scan-verdict.json","candidate-probe.json"):
        (out/("native-"+n)).write_bytes(a.read(PREFIX+n))
    for n in ("full-offline-npm.json","full-offline-physical.json","full-graph-delta.json","full-physical-delta.json"):
        (out/("direct-reference-"+n)).write_bytes(b.read(n))
    R(m.prior.load(b,"full-verdict.json")["graph_differences"]==45 and m.prior.load(b,"full-verdict.json")["physical_differences"]==72,"actual direct failure")
def own_tree(root):
    h=hashlib.sha256();count=0
    for d,dirs,files in os.walk(root,followlinks=False):
        if pathlib.Path(d)==root and "node_modules" in dirs:dirs.remove("node_modules")
        dirs.sort();files.sort()
        for n in sorted(dirs+files):
            p=pathlib.Path(d)/n;st=p.lstat()
            if p.is_symlink():v=os.readlink(p);R(not os.path.isabs(v),"absolute symlink")
            elif p.is_file():v=m.fs(p)
            elif p.is_dir():v=None
            else:raise RuntimeError("unexpected file type")
            h.update((json.dumps([p.relative_to(root).as_posix(),st.st_mode,v])+"\n").encode());count+=1
    return {"sha256":h.hexdigest(),"entries":count}
def own_copy(src,dst):
    dst.mkdir(parents=True,exist_ok=False)
    for p in sorted(src.iterdir()):
        if p.name=="node_modules":continue
        q=dst/p.name
        if p.is_symlink():q.symlink_to(os.readlink(p))
        elif p.is_dir():shutil.copytree(p,q,symlinks=True)
        elif p.is_file():shutil.copy2(p,q)
        else:raise RuntimeError("unexpected package entry")
def key(r):return (r["name"],r["version"],r["manifest_sha256"])
def remove(p):
    if p.is_symlink() or p.is_file():p.unlink()
    elif p.is_dir():shutil.rmtree(p)
    else:raise RuntimeError("unexpected entry")
def stage(root,out,work):
    R(m.fs(root/"yarn.lock")==m.read(out/"proof.json")["candidate_lock_sha256"],"exact frozen lock")
    before=m.rows(m.inventory(root));direct=m.rows(m.read(out/"direct-reference-full-offline-physical.json"))
    wanted=m.rows(m.read(out/"native-candidate-physical.json"))
    R(before==direct and len(before)==1028 and len(wanted)==1042 and m.ids(before)==m.ids(wanted) and len(m.ids(before))==922,"exact measured frozen physical control")
    a=m.graph((out/"full-offline-npm.json").read_bytes());b=m.graph((out/"direct-reference-full-offline-npm.json").read_bytes())
    R(a==b and len(a)==2144,"exact direct frozen logical control")
    delta={k for k in before.keys()|wanted.keys() if before.get(k)!=wanted.get(k)}
    R(len(delta)==72 and delta=={r["path"] for r in m.read(out/"direct-reference-full-physical-delta.json")} and "." not in delta,"exact 72 known physical differences")
    oldgraph=m.graph((out/"native-candidate-npm.json").read_bytes())
    R(len(oldgraph)==2177 and len({k for k in a.keys()|oldgraph.keys() if k not in a or k not in oldgraph or a[k]!=oldgraph[k]})==45,"exact 45 known logical differences")
    unchanged=before.keys()&wanted.keys()-delta
    invariant={k:own_tree(root/k) for k in sorted(unchanged) if k!="."}
    idx={}
    for k,r in sorted(before.items()):idx.setdefault(key(r),[]).append(k)
    work.mkdir(mode=0o700,exist_ok=False);snapshots={};moves=[]
    for k in sorted(delta & wanted.keys()):
        r=wanted[k];sources=idx.get(key(r),[])
        R(sources and all(before[x]["manifest_sha256"]==r["manifest_sha256"] for x in sources),"no new package identity or manifest")
        source=sources[0];sig=own_tree(root/source)
        R(all(own_tree(root/x)==sig for x in sources),"same exact identity has divergent file bytes")
        token=m.sha(json.dumps(key(r)).encode());dst=work/token
        if token not in snapshots:
            own_copy(root/source,dst);R(own_tree(dst)==sig,"exact copied own bytes");snapshots[token]=sig
        moves.append({"destination":k,"source":source,"sources":sources,"snapshot":token,"own_tree":sig,"identity":list(key(r))})
    # Remove only measured extraneous roots. Nested unchanged package roots are forbidden.
    for k in sorted(delta-wanted.keys(),key=lambda x:(-x.count("/"),x)):
        R(not any(p.startswith(k+"/") for p in wanted),"removal would affect retained package")
        p=root/k;R(p.is_dir() and not p.is_symlink(),"exact extraneous directory");remove(p)
    for x in sorted(moves,key=lambda x:(x["destination"].count("/"),x["destination"])):
        p=root/x["destination"];src=work/x["snapshot"]
        if p.exists():
            R(p.is_dir() and not p.is_symlink(),"exact destination directory")
            for q in p.iterdir():
                if q.name!="node_modules":remove(q)
            for q in src.iterdir():
                dest=p/q.name
                if q.is_symlink():dest.symlink_to(os.readlink(q))
                elif q.is_dir():shutil.copytree(q,dest,symlinks=True)
                else:shutil.copy2(q,dest)
        else:own_copy(src,p)
        R(own_tree(p)==x["own_tree"],"reconstructed exact source package bytes")
    actual=m.rows(m.inventory(root));R(actual==wanted,"exact actual restored physical records")
    R(all(own_tree(root/k)==v for k,v in invariant.items()),"all unaffected installed package own bytes and modes equal")
    R(m.fs(root/"yarn.lock")==m.read(out/"proof.json")["candidate_lock_sha256"],"frozen lock retained")
    m.write(out/"layout-replay-proof.json",{"direct_frozen_graph_differences":45,"direct_frozen_physical_differences":72,"direct_frozen_gate_passed":False,"explicit_historical_layout_replay":True,"unchanged_package_own_trees":len(invariant),"reconstructed_package_roots":len(moves),"removed_extra_roots":len(delta-wanted.keys()),"moves":moves,"actual_physical_roots":len(actual),"actual_identities":len(m.ids(actual)),"formal_repair":False})
    m.write(out/"replayed-physical.json",m.inventory(root))
def verify(root,out):
    expected=m.graph((out/"native-candidate-npm.json").read_bytes());actual=m.graph((out/"replayed-npm.json").read_bytes())
    R(expected==actual and len(actual)==2177 and sum(v is None for v in actual.values())==159,"strict full replayed logical graph")
    R(m.rows(m.inventory(root))==m.rows(m.read(out/"native-candidate-physical.json")),"strict full replayed physical graph")
    R(m.read(out/"replayed-probe.json")==m.read(out/"native-candidate-probe.json"),"actual full consumer assertions")
    scope=m.read(out/"native-scope.json")
    R(m.ids(m.rows(m.inventory(root)))=={tuple(x) for x in scope["merged-intelligence"]},"actual application identity scope")
    ids={tuple(x) for v in scope.values() for x in v}
    R(len(ids)==2283 and ids=={tuple(x) for x in m.read(out/"native-expected.json")},"actual combined scope")
    m.write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ids)]}]})
    m.write(out/"replay-verdict.json",{"actual_logical_paths":2177,"actual_physical_roots":1042,"actual_identities":922,"original_empty_records":159,"non_target_graph_differences":0,"non_target_manifest_differences":0,"actual_consumer_assertions":145,"direct_frozen_gate_passed":False,"explicit_historical_layout_replay_passed":True,"formal_repair":False})
def scan(out):
    ids,findings=m.prior.findings(m.read(out/"osv-result.json"))
    R(ids=={tuple(x) for x in m.read(out/"native-expected.json")} and len(findings)==156,"actual replay scan counts")
    v=m.read(out/"native-scan-verdict.json")
    # Compare against exact successful native raw scan, not just totals.
    R(findings=={tuple(x) for x in m.read(out/"native-findings.json")},"exact restored scan findings")
    m.write(out/"scan-verdict.json",{"identities":len(ids),"remaining_matches":len(findings),"removed":v["removed"],"introduced":v["introduced"],"same_snapshot":True,"formal_repair":False})
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="prepare":
        prep(*map(pathlib.Path,sys.argv[2:]))
        orig,out,root=map(pathlib.Path,sys.argv[2:]);a,_=archive(orig)
        _,f=m.prior.findings(m.prior.load(a,PREFIX+"osv-result.json"));m.write(out/"native-findings.json",sorted(f))
    elif mode=="stage":stage(*map(pathlib.Path,sys.argv[2:]))
    elif mode=="verify":verify(*map(pathlib.Path,sys.argv[2:]))
    elif mode=="scan":scan(pathlib.Path(sys.argv[2]))
    else:raise ValueError("mode")
