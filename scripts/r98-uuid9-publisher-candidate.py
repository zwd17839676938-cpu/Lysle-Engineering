#!/usr/bin/env python3
"""R98 repair49 exact root UUID publisher and lock preparation.
Only prepares genuine publisher tars and bounded local adaptations.
No native installation, consumer, joint, or formal acceptance is asserted."""
import pathlib,sys,importlib.util,json,hashlib,shlex,re,collections,concurrent.futures,shutil
sp=importlib.util.spec_from_file_location("uuid48",pathlib.Path(__file__).with_name("r98-uuid8-native-candidate.py"))
u=importlib.util.module_from_spec(sp);sp.loader.exec_module(u);f=u.f;m=u.m;R=u.R
OLD=("npm","uuid","9.0.1");NEW=("npm","uuid","11.1.1")
P={"@langchain/community":("0.0.53","^9.0.0"),"@langchain/core":("0.1.61","^9.0.0"),"langchain":("0.1.36","^9.0.0"),"langsmith":("0.1.21","^9.0.0"),"weaviate-client":("3.9.0","^9.0.1")}
KEYS={"@langchain/community":{"@langchain/community@0.0.53","@langchain/community@~0.0.47"},"@langchain/core":{"@langchain/core@0.1.61","@langchain/core@~0.1","@langchain/core@~0.1.56","@langchain/core@~0.1.60"},"langchain":{"langchain@0.1.36"},"langsmith":{"langsmith@~0.1.1","langsmith@~0.1.7"},"weaviate-client":{"weaviate-client@3.9.0"}}
DELTA={("@langchain/community","langsmith","uuid"),("@langchain/community","uuid"),("@langchain/core","uuid"),("langchain","uuid"),("uuid",),("weaviate-client","uuid")}
F="r98-uuid8-frozen-replay/";N="r98-uuid8-native/";J=m.prior.E+"r98-uuid-joint/"
def adapt(raw,selector):
    obj=json.loads(raw);R(obj["dependencies"]["uuid"]==selector,"exact direct UUID dependency")
    changed,count=re.subn(rb'("uuid"\s*:\s*)"'+re.escape(selector.encode())+b'"',lambda q:q[1]+b'"11.1.1"',raw)
    obj["dependencies"]["uuid"]="11.1.1"
    R(count==1 and json.loads(changed)==obj,"one exact UUID selector edit")
    return changed
def parent_lock(block,keys,record,selector,local,arc):
    R(u.block_keys(block)==keys,"exact parent selector group")
    old=m.pub.lock(block);base=old[sorted(keys)[0]]
    R(set(old)==keys and all(x==base for x in old.values()),"grouped parent records")
    R(("version",record["version"]) in base and ("integrity",record["integrity"]) in base and ("uuid",selector) in base,"exact original parent lock")
    lines=block.splitlines(keepends=True);section=None;changes={};seen=collections.Counter()
    for i,line in enumerate(lines[1:],1):
        content=line.rstrip("\r\n");eol=line[len(content):]
        if not content.strip():continue
        parts=tuple(shlex.split(content.strip()));indent=len(content)-len(content.lstrip(" "))
        if indent==2:section=parts[0] if len(parts)==1 and parts[0].endswith(":") else None
        field=parts[0]
        if indent==2 and field=="resolved":
            R(len(parts)==2,"resolved token");value="file:./"+local+"#"+hashlib.sha1(arc).hexdigest()
        elif indent==2 and field=="integrity":
            R(parts==("integrity",record["integrity"]),"original parent integrity");value=m.integrity(arc)
        elif indent==4 and section=="dependencies:" and field=="uuid":
            R(parts==("uuid",selector),"original direct UUID selector");value="11.1.1"
        else:continue
        prefix=re.match(r"^ +\S+ +",content);R(prefix is not None,"field whitespace")
        seen[field]+=1;changes[parts]=(field,value)
        lines[i]=prefix[0]+(value if field=="integrity" else json.dumps(value))+eol
    R(seen=={"resolved":1,"integrity":1,"uuid":1},"exact three lock fields")
    result="".join(lines);post=m.pub.lock(result)
    R(set(post)==keys and all(x==tuple(changes.get(t,t) for t in base) for x in post.values()),"exact parsed parent group delta")
    return result
def prepare(orig,out):
    out.mkdir(mode=0o700);cache=out/"publisher";cache.mkdir()
    h=m.prior.verify_archive(orig/"17006964093.zip",4666700,"2b16d364399c9baf2027f1d4e89f23fd43b82f531eec3d1e690a5dbfc1333a2a",146,None)
    j=m.prior.verify_archive(orig/"17015474038.zip",7060058,"1914757b937abb097c4402315b336f5b04f609a64b1ce206aa9c666a50a29e61",453,None)
    i=m.prior.verify_archive(orig/"17021816739.zip",383638,"f58b2675c79d57c8154cef40feaf3643058a9ec5073d537286d8f592e733404c",51,50)
    review=m.prior.verify_archive(orig/"17024112777.zip",471668,"b5983284bb00f53c1eaf61cecb496880457382357d864f66e58651053a83fda1",14,13)
    for z,pre,c in ((h,F,25),(h,N,19),(j,J,20)):
        seen=set()
        for line in z.read(pre+"SHA256SUMS").decode().splitlines():
            dig,p=line.split(maxsplit=1);R(p.startswith("./") and ".." not in pathlib.PurePosixPath(p).parts,"safe hash path");p=pre+p[2:]
            R(p not in seen and m.sha(z.read(p))==dig,"exact inner digest "+p);seen.add(p)
        R(len(seen)==c and seen|{pre+"SHA256SUMS"}=={p for p in z.namelist() if p.startswith(pre)},"exact inner coverage")
    ids,fs=m.prior.findings(m.prior.load(i,"independent-osv.json"));scope=m.prior.load(h,F+"scope.json")
    R(len(ids)==2282 and len(fs)==152 and (ids,fs)==m.prior.findings(m.prior.load(j,J+"osv-result.json"))==m.prior.findings(m.prior.load(h,F+"osv-result.json")),"three actual accepted48 scans")
    R(ids=={tuple(x) for v in scope.values() for x in v} and OLD in ids and NEW in ids and [k for k,v in scope.items() if list(OLD) in v]==["merged-intelligence"],"exact accepted scope")
    R(fs=={tuple(x) for x in m.prior.load(review,"baseline-findings.json")} and scope==m.prior.load(review,"baseline-scope.json"),"fresh residual baseline exact")
    row=next(x for x in m.prior.load(review,"candidate-review.json") if (x["name"],x["before"],x["after"])==("uuid","9.0.1","11.1.1"))
    R(row["candidate_matches"]==0 and row["all_paths_mapped"] and row["original_lock_integrity_bound"] and not row["dependency_field_changes"] and not row["lifecycle_changes"] and not row["all_selectors_allow"],"fresh exact prospective publisher record")
    a=m.graph(h.read(F+"candidate-npm.json"));b=m.graph(j.read(J+"restored-npm.json"))
    R(a==b and len(a)==2177 and sum(v is None for v in a.values())==159 and {k for k,v in a.items() if k[-1]=="uuid" and v=="9.0.1"}==DELTA,"six exact logical target edges")
    inv=m.rows(m.prior.load(h,F+"candidate-physical.json"))
    R(len(inv)==1042 and len(m.ids(inv))==922 and m.ids(inv)=={tuple(x) for x in scope["merged-intelligence"]},"actual native inventory")
    R({k for k,v in inv.items() if (v["name"],v["version"])==("uuid","9.0.1")}=={"node_modules/uuid"},"one exact old physical root")
    retained={k:v for k,v in inv.items() if (v["name"],v["version"])==("uuid","11.1.1")}
    R(set(retained)=={"node_modules/"+n+"/node_modules/uuid" for n in u.P},"three accepted nested roots")
    lock=h.read(N+"candidate.lock").decode();idx=m.pub.lock(lock);root=h.read("diff-candidate-package.json")
    R(m.sha(root)==inv["."]["manifest_sha256"],"accepted actual root manifest")
    rootnew=adapt(root,"^9.0.0")
    records={};errors=[]
    queries=[("uuid","9.0.1"),("uuid","11.1.1")]+[(n,v) for n,(v,_) in P.items()]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures={pool.submit(f.acquire,n,v,cache):(n,v) for n,v in queries}
        for q in concurrent.futures.as_completed(futures):
            n,v=futures[q]
            try:records[n+"@"+v]=q.result()
            except Exception as e:errors.append({"name":n,"version":v,"error":str(e)})
    m.write(out/"publisher-acquisition.json",{"records":records,"errors":errors})
    R(not errors,"publisher acquisition failed")
    def files(n,v):
        rec=records[n+"@"+v];arc=(cache/f.keyfile(n,v)).read_bytes()
        R(m.sha(arc)==rec["sha256"] and m.integrity(arc)==rec["integrity"],"exact tar bytes")
        return rec,f.publisher_members(arc,n,v)[0]
    old,of=files("uuid","9.0.1");new,nf=files("uuid","11.1.1")
    R(new["sha256"]=="82739fc18cf288807d2314f6f52fe8887c6359751569a8252572f16abb151141" and m.sha(of["package.json"][0])==inv["node_modules/uuid"]["manifest_sha256"] and all(v["manifest_sha256"]==m.sha(nf["package.json"][0]) for v in retained.values()),"exact old and already accepted target publisher bytes")
    for field in ("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies"):
        R((old["manifest"].get(field) or {})==(new["manifest"].get(field) or {}),"unchanged target declared closure")
    for field in ("preinstall","install","postinstall"):
        R(old["manifest"].get("scripts",{}).get(field)==new["manifest"].get("scripts",{}).get(field),"target lifecycle")
    oldkeys={"uuid@^9.0.0","uuid@^9.0.1"};newkey="uuid@11.1.1"
    R(all(("version","9.0.1") in idx[k] and ("integrity",old["integrity"]) in idx[k] for k in oldkeys) and ("version","11.1.1") in idx[newkey] and ("integrity",new["integrity"]) in idx[newkey],"exact old and retained target lock records")
    edits=[];refs={};candidate=lock;changed_keys=set()
    for n,(v,selector) in P.items():
        rec,ff=files(n,v);k="node_modules/"+n;raw,mode=ff["package.json"]
        R(inv[k]["version"]==v and m.sha(raw)==inv[k]["manifest_sha256"],"exact actual parent manifest "+n)
        changed=adapt(raw,selector);ff["package.json"]=(changed,mode)
        arc=m.tar(ff);R(m.members(arc)==ff,"deterministic local archive")
        name=f.keyfile(n,v).removesuffix(".tgz")+"-uuid9-r49-local.tgz";(out/name).write_bytes(arc)
        blocks=[b for b in u.blocks(candidate) if u.block_keys(b)==KEYS[n]];R(len(blocks)==1,"one exact parent block "+n)
        b=blocks[0];candidate=candidate.replace(b,parent_lock(b,KEYS[n],rec,selector,"r98-local/"+name,arc),1)
        changed_keys.update(KEYS[n])
        refs[n]=[]
        for file,(data,_) in ff.items():
            if file.endswith((".js",".cjs",".mjs")) and not file.endswith(".min.js"):
                for q in re.finditer(rb'(?:require\(\s*["\x27]uuid[^"\x27]*["\x27]|from\s+["\x27]uuid[^"\x27]*["\x27])',data):
                    refs[n].append({"file":file,"reference":q[0].decode("utf8")})
        R(refs[n] and all(re.search(r'["\x27]uuid["\x27]',x["reference"]) for x in refs[n]),"actual consumer references without deep imports "+n)
        edits.append({"parent":n,"version":v,"selector_before":selector,"selector_after":"11.1.1","original_manifest_sha256":m.sha(raw),"candidate_manifest_sha256":m.sha(changed),"local_archive":name,"local_sha256":m.sha(arc),"local_integrity":m.integrity(arc),"local_adaptation_not_upstream":True})
    blocks=[b for b in u.blocks(candidate) if u.block_keys(b)==oldkeys];R(len(blocks)==1,"exact old target block")
    removed=blocks[0]+"\n"
    R(candidate.count(removed)==1,"one exact old target block plus separator")
    candidate=candidate.replace(removed,"",1)
    post=m.pub.lock(candidate)
    R(post.keys()==idx.keys()-oldkeys and all(post[k]==idx[k] for k in post if k not in changed_keys) and post[newkey]==idx[newkey],"non-target lock records and accepted UUID11 block unchanged")
    def unchanged(s):return [b for b in u.blocks(s) if u.block_keys(b) not in [oldkeys,*KEYS.values()]]
    # Removing a full block may leave a single separator newline; require all
    # non-target blocks byte-identical except the precise removed separator.
    before=unchanged(lock);after=unchanged(candidate)
    R(before==after,"all non-target lock bytes")
    expected={k:dict(v) for k,v in inv.items()}
    expected["."]["manifest_sha256"]=m.sha(rootnew)
    expected["node_modules/uuid"].update(version="11.1.1",manifest_sha256=m.sha(nf["package.json"][0]))
    for x in edits:expected["node_modules/"+x["parent"]]["manifest_sha256"]=x["candidate_manifest_sha256"]
    R(len(expected)==1042 and len(m.ids(expected))==921 and {k for k in expected if expected[k]!=inv[k]}=={"." ,"node_modules/uuid",*("node_modules/"+n for n in P)},"seven expected manifest changes including root")
    ns={k:{tuple(t) for t in v} for k,v in scope.items()};ns["merged-intelligence"]=m.ids(expected);ni=set().union(*ns.values())
    R(len(ni)==2281 and ids-ni=={OLD} and not ni-ids,"one expected identity removal, existing target retained")
    for name,data in (("original.lock",lock.encode()),("candidate.lock",candidate.encode()),("original-package.json",root),("candidate-package.json",rootnew)):
        (out/name).write_bytes(data)
    m.write(out/"publisher-records.json",records);m.write(out/"parent-source-references.json",refs)
    m.write(out/"original-physical.json",m.prior.load(h,F+"candidate-physical.json"))
    m.write(out/"expected-physical.json",{"rows":list(expected.values()),"gaps":[]})
    (out/"original-npm.json").write_bytes(h.read(F+"candidate-npm.json"))
    m.write(out/"expected-graph.json",[[list(k),"11.1.1" if k in DELTA else v] for k,v in sorted(a.items())])
    m.write(out/"control-findings.json",sorted(fs));m.write(out/"control-scope.json",scope);m.write(out/"expected-scope.json",{k:sorted(v) for k,v in ns.items()})
    m.write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ni)]}]})
    m.write(out/"preparation-proof.json",{"publisher_pairs_verified":True,"publisher_identities":len(records),"parent_edits":edits,"old_target_files":len(of),"new_target_files":len(nf),"actual_original_root_manifest_sha256":m.sha(root),"candidate_root_manifest_sha256":m.sha(rootnew),"original_lock_sha256":m.sha(lock.encode()),"candidate_lock_sha256":m.sha(candidate.encode()),"non_target_lock_bytes_equal":True,"expected_physical_roots":1042,"expected_app_identities":921,"expected_logical_paths":2177,"expected_logical_changes":6,"expected_manifest_changes":7,"expected_scan_identities":2281,"retained_nested_uuid_roots":sorted(retained),"native_installed":False,"formal_repair":False})
def scan(out):
    ids,fs=m.prior.findings(m.read(out/"prospective-osv.json"));s={tuple(x) for v in m.read(out/"expected-scope.json").values() for x in v};old={tuple(x) for x in m.read(out/"control-findings.json")}
    R(ids==s and len(ids)==2281 and len(fs)==151 and old-fs=={(*OLD,"GHSA-w5hq-g745-h8pq")} and not fs-old,"exact prospective scan delta")
    m.write(out/"prospective-verdict.json",{"expected_installed_scope_scan_identities":2281,"prospective_remaining_matches":151,"removed":sorted(old-fs),"introduced":sorted(fs-old),"native_installed":False,"formal_repair":False})
if __name__=="__main__":
    if sys.argv[1]=="prepare":prepare(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="scan":scan(pathlib.Path(sys.argv[2]))
    else:raise ValueError("mode")
