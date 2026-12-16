#!/usr/bin/env python3
"""R98 repair48 full native UUID8 candidate. Preserve all accepted47 scope and
actual accepted46 Intelligence placement. Formal joint/independent acceptance is separate."""
import pathlib,sys,importlib.util,json,hashlib,os,shutil,re,stat,csv,shlex
s=importlib.util.spec_from_file_location("fixture",pathlib.Path(__file__).with_name("r98-uuid8-consumer-candidate.py"))
f=importlib.util.module_from_spec(s);s.loader.exec_module(f);m=f.m;R=m.R
N="r98-css-native/";X=f.X;OLD=f.OLD;NEW=f.NEW
P=f.P;TARGETS={"node_modules/"+n+"/node_modules/uuid" for n in P}
PKEY={"exceljs":"exceljs@4.4.0","@azure/msal-node":"@azure/msal-node@^2.5.1","uuid-apikey":"uuid-apikey@^1.5.3"}
def prep(orig,ctx):
    ctx.mkdir(mode=0o700);cache=ctx/"publisher";cache.mkdir()
    z=m.prior.verify_archive(orig/"16952848985.zip",5039531,"803056427aede016d8ce29c31a7dac07495d3cc9a9baed1038143b2e7eb694a3",18,17)
    a=m.prior.verify_archive(orig/"16941945850.zip",3463426,"b0b104ebc3cc89f0a4a09416e1198543f2df5a4dc1cb3b8ceac01e846b7a1d15",100,None)
    j=m.prior.verify_archive(orig/"16952445250.zip",6576768,"869f4d32990e55e2189c9e3cc50fc985efd32ba60483811b5c9d5e21f15fc807",432,None)
    i=m.prior.verify_archive(orig/"16951223092.zip",356925,"b6e875ee7f00aef0c5752a1a6bf7b2f4ab079c264c5492069f963da6f4599796",34,33)
    v=m.prior.load(z,"fixture-verdict.json")
    R(v["physical_packages"]==124 and v["logical_paths"]==185 and v["actual_original_assertions"]==v["actual_candidate_assertions"]==51 and v["non_target_files"]==3247 and v["actual_non_target_graph_differences"]==0 and v["actual_consumer_results_equal"],"actual complete fixture")
    rec=m.prior.load(z,"publisher-records.json")
    for n,version in [*[(n,v) for n,(v,_) in P.items()],("uuid","8.3.2"),("uuid","11.1.1")]:
        got=f.acquire(n,version,cache);R(got==rec[n+"@"+version],"same authenticated publisher "+n)
    for name in z.namelist():
        if name.endswith(".tgz") or name in ("fixture-verdict.json","publisher-records.json","original-probe.json","candidate-probe.json","parent-source-references.json"):
            (ctx/name).write_bytes(z.read(name))
    for src,dst in [(N+"candidate.lock","original.lock"),(N+"candidate-physical.json","original-physical.json"),(N+"candidate-npm.json","original-npm.json"),("diff-candidate-package.json","original-package.json")]:
        (ctx/dst).write_bytes(a.read(src))
    ids,fs=m.prior.findings(m.prior.load(i,"independent-osv.json"));scope=m.prior.load(j,X+"scope.json")
    R((ids,fs)==m.prior.findings(m.prior.load(j,X+"osv-result.json")) and ids=={tuple(x) for v in scope.values() for x in v} and len(ids)==2282 and len(fs)==153,"accepted47 actual scan and six scopes")
    R(OLD in ids and NEW not in ids and sum(x[:3]==OLD for x in fs)==1 and [k for k,v in scope.items() if list(OLD) in v]==["merged-intelligence"],"exact target scope")
    R(m.ids(m.rows(m.read(ctx/"original-physical.json")))=={tuple(x) for x in scope["merged-intelligence"]},"accepted native intelligence identities")
    m.write(ctx/"control-scope.json",scope);m.write(ctx/"control-findings.json",sorted(fs))
def package(ctx,n,v):
    raw=(ctx/"publisher"/f.keyfile(n,v)).read_bytes();rec=m.read(ctx/"publisher-records.json")[n+"@"+v]
    R(m.sha(raw)==rec["sha256"] and m.integrity(raw)==rec["integrity"],"exact publisher digest")
    return rec,f.publisher_members(raw,n,v)[0]
def blocks(lock):return re.split(r"\n(?=[^\s#])",lock)
def block_keys(block):
    header=block.split("\n",1)[0]
    return set(next(csv.reader([header[:-1]],skipinitialspace=True))) if header.endswith(":") else set()
def exact_parent_lock(block,key,old_record,selector,rel,arc):
    # Parse real Yarn v1 tokens, not one assumed quoting style. Preserve every
    # non-target line verbatim, including optional and peer dependency sections.
    R(block_keys(block)=={key},"exact parent block "+key)
    original=m.pub.lock(block)[key]
    R(("version",old_record["version"]) in original,"exact parent version "+key)
    R(("integrity",old_record["integrity"]) in original,"exact original integrity "+key)
    R(("uuid",selector) in original,"exact original uuid selector "+key)
    lines=block.splitlines(keepends=True);section=None;seen={"resolved":0,"integrity":0,"uuid":0}
    expected={}
    for i,line in enumerate(lines[1:],1):
        content=line.rstrip("\r\n");eol=line[len(content):]
        if not content.strip():continue
        parts=tuple(shlex.split(content.strip()))
        indent=len(content)-len(content.lstrip(" "))
        if indent==2:
            section=parts[0] if len(parts)==1 and parts[0].endswith(":") else None
        field=parts[0]
        if indent==2 and field=="resolved":
            R(len(parts)==2,"resolved token "+key)
            value="file:./"+rel+"#"+hashlib.sha1(arc).hexdigest()
        elif indent==2 and field=="integrity":
            R(parts==("integrity",old_record["integrity"]),"original integrity token "+key)
            value=m.integrity(arc)
        elif indent==4 and section=="dependencies:" and field=="uuid":
            R(parts==("uuid",selector),"original direct uuid token "+key)
            value="11.1.1"
        else:continue
        seen[field]+=1;expected[parts]=(field,value)
        prefix=re.match(r"^ +\S+ +",content)
        R(prefix is not None,"exact field whitespace "+key)
        lines[i]=prefix[0]+(value if field=="integrity" else json.dumps(value))+eol
    R(all(v==1 for v in seen.values()),"exact three parent lock fields "+key+" "+str(seen))
    result="".join(lines)
    R(m.pub.lock(result)[key]==tuple(expected.get(t,t) for t in original),"exact parsed parent delta "+key)
    return result
def tree(root,excluded):
    h=hashlib.sha256();count=0
    for d,dirs,files in os.walk(root,followlinks=False):
        for name in sorted(dirs+files):
            p=pathlib.Path(d)/name;k=p.relative_to(root).as_posix()
            if any(k==x or k.startswith(x+"/") for x in excluded):continue
            st=p.lstat()
            if stat.S_ISLNK(st.st_mode):v=os.readlink(p)
            elif stat.S_ISREG(st.st_mode):v=m.fs(p)
            elif stat.S_ISDIR(st.st_mode):v=None
            else:raise RuntimeError("unexpected file type")
            h.update((json.dumps([k,st.st_mode,st.st_uid,st.st_gid,v])+"\n").encode());count+=1
        dirs.sort();files.sort()
    return {"entries":count,"sha256":h.hexdigest()}
def apply(root,ctx,out):
    out.mkdir(mode=0o700)
    R((root/"package.json").read_bytes()==(ctx/"original-package.json").read_bytes() and (root/"yarn.lock").read_bytes()==(ctx/"original.lock").read_bytes(),"accepted exact root and lock")
    inv=m.rows(m.inventory(root));R(inv==m.rows(m.read(ctx/"original-physical.json")) and len(inv)==1042,"actual original complete physical inventory")
    R(TARGETS=={k for k,v in inv.items() if (v["name"],v["version"])==("uuid","8.3.2")},"all actual old target roots")
    old,oldfiles=package(ctx,"uuid","8.3.2");new,newfiles=package(ctx,"uuid","11.1.1")
    original=(root/"yarn.lock").read_text();lock=original;idx=m.pub.lock(original)
    fixture=m.read(ctx/"fixture-verdict.json");local=root/"r98-local";R(local.is_dir(),"retained CSS local archives")
    excluded={"yarn.lock",*TARGETS,*("node_modules/"+n+"/package.json" for n in P),*("r98-local/"+x["local_archive"] for x in fixture["parent_edits"])}
    links=[]
    for d,dirs,files in os.walk(root,followlinks=False):
        for name in dirs+files:
            p=pathlib.Path(d)/name
            if not p.is_symlink():continue
            k=p.relative_to(root).as_posix()
            for t in TARGETS:
                if p.resolve()==(root/t/old["manifest"]["bin"]["uuid"]).resolve():
                    R(p.name=="uuid" and p.parent.name==".bin","only actual UUID CLI link")
                    before=os.readlink(p);after=os.path.relpath(root/t/new["manifest"]["bin"]["uuid"],p.parent)
                    R(not os.path.isabs(before) and (root/t/new["manifest"]["bin"]["uuid"]).relative_to(root).as_posix().startswith(t+"/"),"exact candidate CLI path")
                    links.append({"path":k,"before":before,"after":after});excluded.add(k)
    before=tree(root,excluded)
    for edit in fixture["parent_edits"]:
        n=edit["parent"];v,selector=P[n];rec,files=package(ctx,n,v);p=root/"node_modules"/n;m.original_package(p,files)
        raw,mode=files["package.json"];obj=json.loads(raw);R(obj["dependencies"]["uuid"]==selector,"exact original parent selector")
        newraw,count=re.subn(rb'("uuid"\s*:\s*)"'+re.escape(selector.encode())+b'"',lambda x:x[1]+b'"11.1.1"',raw);obj["dependencies"]["uuid"]="11.1.1"
        R(count==1 and json.loads(newraw)==obj and m.sha(raw)==edit["original_manifest_sha256"] and m.sha(newraw)==edit["candidate_manifest_sha256"],"exact proven parent adaptation")
        files["package.json"]=(newraw,mode);arc=m.tar(files);R(arc==(ctx/edit["local_archive"]).read_bytes() and m.sha(arc)==edit["local_sha256"] and m.integrity(arc)==edit["local_integrity"],"exact fixture tar bytes")
        rel="r98-local/"+edit["local_archive"];R(not (root/rel).exists(),"no stable asset overwrite");(root/rel).write_bytes(arc);(p/"package.json").write_bytes(newraw)
        key=PKEY[n]
        bb=[b for b in blocks(lock) if block_keys(b)=={key}];R(len(bb)==1 and ("integrity",rec["integrity"]) in idx[key],"exact original parent lock "+key)
        b=bb[0];rep=exact_parent_lock(b,key,rec,selector,rel,arc);lock=lock.replace(b,rep,1)
    oldkeys={"uuid@^8.3.0","uuid@^8.3.1"};newkey="uuid@11.1.1"
    R(all(k in idx and ("integrity",old["integrity"]) in idx[k] and ("version","8.3.2") in idx[k] for k in oldkeys) and newkey not in idx,"exact original target selectors")
    oldblocks=[b for b in blocks(lock) if block_keys(b)==oldkeys]
    R(len(oldblocks)==1,"exact grouped old UUID selectors")
    oldblock=oldblocks[0]
    replacement=newkey+':\n  version "11.1.1"\n  resolved "'+new["url"]+'"\n  integrity '+new["integrity"]+oldblock[len(oldblock.rstrip("\n")):]
    lock=lock.replace(oldblock,replacement,1);post=m.pub.lock(lock);parents=set(PKEY.values())
    R(post.keys()==(idx.keys()-oldkeys)|{newkey} and all(post[k]==idx[k] for k in idx if k not in oldkeys|parents),"all non-target lock records exact")
    for k in parents:R({x[0] for x in set(idx[k])-set(post[k])}=={"resolved","integrity","uuid"},"only intended parent lock fields")
    def keep(s):
        return [b for b in blocks(s) if block_keys(b)!=oldkeys and block_keys(b)!={newkey} and not any(block_keys(b)=={k} for k in parents)]
    R(keep(original)==keep(lock),"all non-target lock bytes")
    for t in sorted(TARGETS):
        p=root/t;m.original_package(p,oldfiles);shutil.rmtree(p);p.mkdir()
        for k,(b,mode) in newfiles.items():
            dest=p/k;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);dest.chmod(mode)
        m.original_package(p,newfiles)
    for l in links:
        p=root/l["path"];R(os.readlink(p)==l["before"],"original CLI link");p.unlink();p.symlink_to(l["after"]);R(p.resolve().is_file() and os.access(p,os.X_OK),"actual candidate CLI link")
    (root/"yarn.lock").write_text(lock)
    R(tree(root,excluded)==before,"all non-target file tree bytes and metadata exact")
    m.write(out/"patch-proof.json",{"original_lock_sha256":m.sha(original.encode()),"candidate_lock_sha256":m.sha(lock.encode()),"non_target_tree":before,"non_target_tree_equal":True,"non_target_lock_bytes_equal":True,"original_root_unchanged":True,"parent_edits":fixture["parent_edits"],"target_paths":sorted(TARGETS),"target_cli_links":links,"old_target_files":len(oldfiles),"new_target_files":len(newfiles),"formal_repair":False})
    (out/"candidate.lock").write_bytes((root/"yarn.lock").read_bytes())
def verify(root,ctx,out):
    proof=m.read(out/"patch-proof.json");R(m.fs(root/"yarn.lock")==proof["candidate_lock_sha256"] and (root/"package.json").read_bytes()==(ctx/"original-package.json").read_bytes(),"candidate frozen inputs")
    old=m.rows(m.read(ctx/"original-physical.json"));new=m.rows(m.inventory(root));m.write(out/"candidate-physical.json",m.inventory(root))
    change=TARGETS|{"node_modules/"+n for n in P}
    R(old.keys()==new.keys() and len(new)==1042 and {k for k in old if old[k]!=new[k]}==change,"only six exact physical manifest records")
    rec,files=package(ctx,"uuid","11.1.1")
    for k in TARGETS:
        R(new[k]==dict(old[k],version="11.1.1",manifest_sha256=m.sha(files["package.json"][0])),"exact official installed target")
        m.original_package(root/k,files)
    for x in proof["parent_edits"]:
        n=x["parent"];k="node_modules/"+n;R(new[k]==dict(old[k],manifest_sha256=x["candidate_manifest_sha256"]),"exact local parent")
        arc=(root/"r98-local"/x["local_archive"]).read_bytes();R(m.sha(arc)==x["local_sha256"],"exact local archive");m.original_package(root/k,m.members(arc))
    a=m.graph((ctx/"original-npm.json").read_bytes());b=m.graph((out/"candidate-npm.json").read_bytes());delta={k for k,v in a.items() if k[-1]=="uuid" and v=="8.3.2"}
    R(len(a)==len(b)==2177 and sum(v is None for v in a.values())==159 and delta=={chain+("uuid",) for chain in f.CHAINS} and b=={k:("11.1.1" if k in delta else v) for k,v in a.items()},"exact complete native logical graph")
    for stage in ("original","candidate"):R(m.read(out/(stage+"-probe.json"))==m.read(ctx/(stage+"-probe.json")),"actual full consumer "+stage)
    s=m.read(ctx/"control-scope.json");actual=m.ids(new);R(len(actual)==922 and actual==({tuple(x) for x in s["merged-intelligence"]}-{OLD})|{NEW},"actual candidate identity scope")
    s["merged-intelligence"]=sorted(actual);ids={tuple(x) for v in s.values() for x in v};R(len(ids)==2282,"full actual scope")
    m.write(out/"scope.json",s);m.write(out/"scan-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ids)]}]})
    m.write(out/"native-verdict.json",{"actual_logical_paths":2177,"actual_physical_roots":1042,"actual_app_identities":922,"original_empty_records":159,"target_logical_changes":3,"target_physical_manifest_changes":6,"non_target_graph_differences":0,"non_target_manifest_differences":0,"actual_consumer_assertions_each":51,"frozen_candidate_reinstall_verified":False,"formal_repair":False})
def scan(ctx,out):
    ids,fs=m.prior.findings(m.read(out/"osv-result.json"));old={tuple(x) for x in m.read(ctx/"control-findings.json")}
    R(ids=={tuple(x) for v in m.read(out/"scope.json").values() for x in v} and len(ids)==2282 and len(fs)==152 and old-fs=={x for x in old if x[:3]==OLD} and len(old-fs)==1 and not fs-old,"actual exact full historical scan")
    m.write(out/"scan-verdict.json",{"actual_identities":len(ids),"remaining_matches":len(fs),"removed":sorted(old-fs),"introduced":sorted(fs-old),"formal_repair":False})
if __name__=="__main__":
    mode=sys.argv[1]
    if mode in ("prepare","apply","verify","scan"):globals()["prep" if mode=="prepare" else mode](*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
