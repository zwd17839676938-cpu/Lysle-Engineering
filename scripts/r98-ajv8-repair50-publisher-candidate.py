#!/usr/bin/env python3
"""Repair50: authenticate actual accepted49 scope, genuine AJV publishers and
the precisely bounded URI dependency closure. No installed scope promotion."""
import pathlib,sys,importlib.util,json,hashlib,collections,concurrent.futures,shlex,posixpath,re
sp=importlib.util.spec_from_file_location("u48",pathlib.Path(__file__).with_name("r98-uuid8-native-candidate.py"))
u=importlib.util.module_from_spec(sp);sp.loader.exec_module(u);m=u.m;f=u.f;R=u.R
OLD=("npm","ajv","8.13.0");NEW=("npm","ajv","8.18.0")
P="node_modules/@pinecone-database/pinecone";T=P+"/node_modules/ajv"
D=("@pinecone-database/pinecone","ajv")
F="r98-uuid9-frozen-replay/";N="r98-uuid9-native/";J=m.prior.E+"r98-uuid9-joint/"
ARCHIVES={
 "independent":("17034391561.zip",398812,"9f7ebe691775a2080e53f81333e5b23ef40081b0bf37ecf345c4935daccdf0f9",64,63),
 "joint":("17033781953.zip",7935784,"3a7eda67fbe37237af325d312b9b307b44498fa8fea73a812e934131b5580cdb",480,None),
 "replay":("17028091132.zip",5930424,"137649538d4d6fa2ac9e0f4361716c7a7ff36395eca9858024832d56ff3cfa47",203,None),
 "review":("17034892231.zip",470076,"74f571f86781ef6671aab9ec2cdccaac7979a642d7cf7eb5eabb274de3729ad8",14,13)}
def verify_sums(z,name,count,exact=True):
    names=set(z.namelist());pre=posixpath.dirname(name);seen=set()
    for line in z.read(name).decode().splitlines():
        h,k=line.split(maxsplit=1);R(".." not in pathlib.PurePosixPath(k).parts,"safe inner path")
        k=posixpath.normpath(posixpath.join(pre,k.removeprefix("*")))
        R(k not in seen and hashlib.sha256(z.read(k)).hexdigest()==h,"actual inner hash "+k);seen.add(k)
    R(len(seen)==count,"inner count "+name)
    if exact:
        covered={k for k in names if k.startswith(pre+"/")} if pre else names
        excluded={name} if pre else {k for k in names if k.endswith("SHA256SUMS")}
        R(seen|excluded==covered,"full inner coverage "+name)
def prep(orig,out):
    out.mkdir(mode=0o700);cache=out/"publisher";cache.mkdir()
    z={k:m.prior.verify_archive(orig/v[0],*v[1:]) for k,v in ARCHIVES.items()}
    a,j,h,r=(z[k] for k in ("independent","joint","replay","review"))
    for name,num in (("SHA256SUMS",197),("r98-css-native/SHA256SUMS",20),("r98-uuid8-native/SHA256SUMS",19),("r98-uuid8-frozen-replay/SHA256SUMS",25),(N+"SHA256SUMS",23),(F+"SHA256SUMS",32)):verify_sums(h,name,num)
    verify_sums(j,J+"SHA256SUMS",37)
    ids,fs=m.prior.findings(m.prior.load(a,"independent-osv.json"))
    scope=m.prior.load(h,F+"scope.json")
    R(len(ids)==2281 and len(fs)==151 and (ids,fs)==m.prior.findings(m.prior.load(j,J+"osv-result.json"))==m.prior.findings(m.prior.load(h,F+"osv-result.json")),"three actual accepted49 scans")
    R(ids=={tuple(x) for v in scope.values() for x in v} and fs=={tuple(x) for x in m.prior.load(r,"baseline-findings.json")} and scope==m.prior.load(r,"baseline-scope.json"),"actual residual scope")
    R([k for k,v in scope.items() if list(OLD) in v]==["merged-intelligence"] and NEW in ids,"target already present")
    row=next(x for x in m.prior.load(r,"candidate-review.json") if (x["name"],x["before"],x["after"])==("ajv","8.13.0","8.18.0"))
    R(row["candidate_matches"]==0 and row["all_paths_mapped"] and row["all_selectors_allow"] and row["candidate_already_present"] and row["original_lock_integrity_bound"] and not row["lifecycle_changes"] and not row["entry_metadata_changes"] and set(row["dependency_field_changes"])=={"dependencies"},"actual prospective metadata")
    raw=m.prior.load(h,F+"candidate-npm.json");g=m.graph(h.read(F+"candidate-npm.json"))
    R(g==m.graph(j.read(J+"restored-npm.json")) and len(g)==2177 and sum(v is None for v in g.values())==159 and {k for k,v in g.items() if k[-1]=="ajv" and v=="8.13.0"}=={D},"actual single target logical path")
    inv=m.rows(m.prior.load(h,F+"candidate-physical.json"));R(len(inv)==1042 and len(m.ids(inv))==921 and m.ids(inv)=={tuple(x) for x in scope["merged-intelligence"]},"actual native inventory")
    R({k for k,v in inv.items() if (v["name"],v["version"])==("ajv","8.13.0")}=={T} and inv["node_modules/ajv"]["version"]=="8.18.0","actual single old root and retained new root")
    lock=h.read(N+"candidate.lock").decode();idx=m.pub.lock(lock)
    root=h.read(N+"candidate-package.json");R(m.sha(root)==inv["."]["manifest_sha256"],"accepted root manifest")
    def resolve(parent,n):
        q=pathlib.PurePosixPath(parent)
        while True:
            k=(q/"node_modules"/n).as_posix()
            if k in inv:return k
            if q==pathlib.PurePosixPath("."):break
            q=q.parent
        raise RuntimeError("unresolved actual path "+parent+" "+n)
    records={};files={};wanted={};edges=[];todo=[P,T,"node_modules/ajv"];visited=set()
    # Resolve exact physical closure using authentic manifests, not a new semver
    # installation; distinguish the retained target at root from the nested old one.
    while todo:
        path=todo.pop(0)
        if path in visited:continue
        visited.add(path);v=inv[path];key=v["name"]+"@"+v["version"]
        if key not in records:
            rec=f.acquire(v["name"],v["version"],cache);records[key]=rec
            files[key]=f.publisher_members((cache/f.keyfile(v["name"],v["version"])).read_bytes(),v["name"],v["version"])[0]
        rec=records[key];R(m.sha(files[key]["package.json"][0])==v["manifest_sha256"],"actual installed publisher manifest "+path)
        integrities={x[1] for selector,rows in idx.items() if selector.rpartition("@")[0]==v["name"] and ("version",v["version"]) in rows for x in rows if len(x)==2 and x[0]=="integrity"}
        R(integrities=={rec["integrity"]},"historical frozen publisher integrity "+key)
        wanted[path]=v
        deps=rec["manifest"].get("dependencies",{}) or {}
        R(not rec["manifest"].get("optionalDependencies"),"unexpected optional dependency "+key)
        peers=rec["manifest"].get("peerDependencies",{}) or {}
        if peers:
            R(key=="node-fetch@2.7.0" and peers=={"encoding":"^0.1.0"} and rec["manifest"].get("peerDependenciesMeta")=={"encoding":{"optional":True}},"only exact observed optional encoding peer")
            pp=resolve(path,"encoding");R(inv[pp]["version"]=="0.1.13","actual installed encoding peer")
            edges.append({"parent":path,"dependency":"encoding","selector":"^0.1.0","resolved":pp,"version":inv[pp]["version"],"optional_peer":True});todo.append(pp)
        for n,sel in sorted(deps.items()):
            q=resolve(path,n);edges.append({"parent":path,"dependency":n,"selector":sel,"resolved":q,"version":inv[q]["version"]});todo.append(q)
    old=records["ajv@8.13.0"]["manifest"];new=records["ajv@8.18.0"]["manifest"];parent=records["@pinecone-database/pinecone@2.2.0"]["manifest"]
    R(parent["dependencies"]["ajv"]=="^8.12.0","genuine unchanged parent selector")
    R(old["dependencies"]=={"fast-deep-equal":"^3.1.3","json-schema-traverse":"^1.0.0","require-from-string":"^2.0.2","uri-js":"^4.4.1"} and new["dependencies"]=={"fast-deep-equal":"^3.1.3","json-schema-traverse":"^1.0.0","require-from-string":"^2.0.2","fast-uri":"^3.0.1"},"exact changed dependency fields")
    R(all((old.get(k) or {})==(new.get(k) or {}) for k in ("optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies")) and all(old.get(k)==new.get(k) for k in ("main","exports","type","bin","engines")) and all(old.get("scripts",{}).get(k)==new.get("scripts",{}).get(k) for k in ("preinstall","install","postinstall")),"all other closure and runtime fields unchanged")
    post_edges=[]
    for n,sel in sorted(new["dependencies"].items()):
        path=resolve(T,n);R(path==resolve("node_modules/ajv",n) and path in wanted,"new nested resolves same actual retained closure")
        post_edges.append({"dependency":n,"selector":sel,"resolved":path,"version":inv[path]["version"]})
    semver=pathlib.Path(__import__("subprocess").check_output(["npm","root","-g"],text=True).strip())/"npm/node_modules/semver"
    checks=[[x["version"],x["selector"]] for x in edges+post_edges]+[["8.18.0","^8.12.0"]]
    result=__import__("subprocess").check_output(["node","-e","const s=require(process.argv[1]);const a=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(a.map(([v,r])=>s.satisfies(v,r))))",str(semver)],input=json.dumps(checks),text=True)
    R(all(json.loads(result)),"all actual publisher dependency selectors satisfied")
    # Change only the old AJV selector block to the byte-exact existing new
    # publisher block; no parent, root, or unrelated lock modification.
    blocks=u.blocks(lock);a=[b for b in blocks if u.block_keys(b)=={"ajv@^8.12.0"}];b=[b for b in blocks if u.block_keys(b)=={"ajv@^8.0.0","ajv@^8.17.1"}]
    R(len(a)==len(b)==1,"exact old and new lock groups")
    oldblock,newblock=a[0],b[0];newheader="ajv@^8.0.0, ajv@^8.12.0, ajv@^8.17.1:"
    R(newblock.splitlines()[0]=="ajv@^8.0.0, ajv@^8.17.1:","exact header")
    R(lock.count(oldblock+"\n")==1 and lock.count(newblock)==1,"exact byte replacement anchors")
    candidate=lock.replace(oldblock+"\n","",1).replace(newblock,newblock.replace(newblock.splitlines()[0],newheader,1),1)
    post=m.pub.lock(candidate)
    R(post.keys()==idx.keys() and post["ajv@^8.12.0"]==idx["ajv@^8.0.0"] and all(post[k]==idx[k] for k in idx if k!="ajv@^8.12.0"),"only one exact lock selector changes")
    R([q for q in u.blocks(lock) if u.block_keys(q) not in ({"ajv@^8.12.0"},{"ajv@^8.0.0","ajv@^8.17.1"})]==[q for q in u.blocks(candidate) if u.block_keys(q)!={"ajv@^8.0.0","ajv@^8.12.0","ajv@^8.17.1"}],"non-target lock bytes identical")
    expect={k:dict(v) for k,v in inv.items()};expect[T].update(version="8.18.0",manifest_sha256=m.sha(files["ajv@8.18.0"]["package.json"][0]))
    R(len(expect)==1042 and len(m.ids(expect))==920 and {k for k in inv if expect[k]!=inv[k]}=={T},"one physical manifest change")
    ns={k:{tuple(t) for t in v} for k,v in scope.items()};ns["merged-intelligence"]=m.ids(expect);ni=set().union(*ns.values())
    R(len(ni)==2280 and ids-ni=={OLD} and not ni-ids,"one expected identity removal")
    for name,b in (("original.lock",lock.encode()),("candidate.lock",candidate.encode()),("original-package.json",root),("original-npm.json",h.read(F+"candidate-npm.json"))):(out/name).write_bytes(b)
    m.write(out/"publisher-records.json",records);m.write(out/"physical-closure.json",wanted);m.write(out/"original-closure-edges.json",edges);m.write(out/"candidate-target-edges.json",post_edges)
    m.write(out/"original-physical.json",m.prior.load(h,F+"candidate-physical.json"));m.write(out/"expected-physical.json",{"rows":list(expect.values()),"gaps":[]})
    m.write(out/"control-findings.json",sorted(fs));m.write(out/"control-scope.json",scope);m.write(out/"expected-scope.json",{k:sorted(v) for k,v in ns.items()})
    m.write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ni)]}]})
    refs=[]
    for k,(b,mode) in files["@pinecone-database/pinecone@2.2.0"].items():
        if k.endswith((".js",".cjs",".mjs")) and re.search(rb'(?:require\(\s*["\x27]ajv(?:/[^"\x27]*)?["\x27]|from\s+["\x27]ajv(?:/[^"\x27]*)?["\x27])',b):refs.append({"file":k,"sha256":m.sha(b)})
    R(refs,"actual Pinecone AJV imports")
    m.write(out/"parent-source-references.json",refs)
    m.write(out/"preparation-proof.json",{"publisher_identities":len(records),"physical_closure":len(wanted),"old_target_files":len(files["ajv@8.13.0"]),"new_target_files":len(files["ajv@8.18.0"]),"parent_unchanged":True,"root_unchanged":True,"target_path":T,"original_lock_sha256":m.sha(lock.encode()),"candidate_lock_sha256":m.sha(candidate.encode()),"non_target_lock_bytes_equal":True,"expected_physical_roots":1042,"expected_app_identities":920,"expected_scan_identities":2280,"logical_target_subtree":list(D),"logical_exact_replay_required":True,"native_installed":False,"formal_repair":False})
def scan(out):
    ids,fs=m.prior.findings(m.read(out/"prospective-osv.json"));s={tuple(x) for v in m.read(out/"expected-scope.json").values() for x in v};old={tuple(x) for x in m.read(out/"control-findings.json")}
    R(ids==s and len(ids)==2280 and len(fs)==150 and old-fs=={(*OLD,"GHSA-2g4f-4pwh-qvx6")} and not fs-old,"exact prospective scan delta")
    m.write(out/"prospective-verdict.json",{"expected_installed_scope_scan_identities":2280,"prospective_remaining_matches":150,"removed":sorted(old-fs),"introduced":sorted(fs-old),"native_installed":False,"formal_repair":False})
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="scan":scan(pathlib.Path(sys.argv[2]))
    else:raise ValueError("mode")
