#!/usr/bin/env python3
"""Verify authentic YAML publisher archives and replace only exact dependency bytes."""
import base64,csv,hashlib,io,json,os,pathlib,re,shlex,stat,sys,tarfile,urllib.parse,urllib.request
mode=sys.argv[1];root,latest,out=map(lambda p:pathlib.Path(p).resolve(),sys.argv[2:])
old,new="2.4.2","2.8.3"; target=root/"node_modules/yaml"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
def blocks(s):
    result={};rows=[]
    for b in re.split(r"\n(?=[^\s#])",s):
        ls=b.splitlines()
        if not ls or not ls[0].endswith(":"):continue
        keys=next(csv.reader([ls[0][:-1]],skipinitialspace=True))
        body=tuple(tuple(shlex.split(x.strip())) for x in ls[1:] if x.strip())
        for k in keys:
            assert k not in result
            result[k]=body
        rows.append((keys,b,body))
    return result,rows
def fetch(url,cap):
    u=urllib.parse.urlsplit(url);assert u.scheme=="https" and u.hostname=="registry.npmjs.org" and not u.query and not u.fragment
    with urllib.request.urlopen(url,timeout=60) as f:
        assert urllib.parse.urlsplit(f.geturl()).hostname=="registry.npmjs.org"
        raw=f.read(cap+1);assert len(raw)<=cap
        return raw
def tarfiles(p):
    rows={}
    with tarfile.open(p) as t:
        for x in t:
            q=pathlib.PurePosixPath(x.name);assert q.parts[0]=="package" and not q.is_absolute() and ".." not in q.parts
            if x.isdir():continue
            assert x.isfile() and len(q.parts)>1
            n=pathlib.Path(*q.parts[1:]);assert n.parts[0]!="node_modules" and n not in rows
            rows[n]=(t.extractfile(x).read(),x.mode&0o777)
    return rows
if mode=="acquire":
    assert (root/"yarn.lock").read_bytes()==(latest/"yarn.lock").read_bytes()
    assert (root/"package.json").read_bytes()==(latest/"package.json").read_bytes()
    baseline=load(latest/"physical-inventory.json")["rows"]
    assert [(r["path"],r["version"]) for r in baseline if r["name"]=="yaml"]==[("node_modules/yaml",old)]
    original=(root/"yarn.lock").read_text();before,rows=blocks(original)
    keys=[k for k in before if k.startswith("yaml@")];assert keys==["yaml@^2.2.1"]
    records={}
    for v in (old,new):
        m=json.loads(fetch("https://registry.npmjs.org/yaml/"+v,2000000));assert m["name"]=="yaml" and m["version"]==v and not m.get("deprecated")
        dist=m["dist"];raw=fetch(dist["tarball"],10000000)
        assert dist["integrity"]=="sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()
        assert dist["shasum"]==hashlib.sha1(raw).hexdigest()
        p=out/("yaml-"+v+".tgz");p.write_bytes(raw);files=tarfiles(p);pm=json.loads(files[pathlib.Path("package.json")][0])
        assert pm["name"]=="yaml" and pm["version"]==v and pm["license"]=="ISC"
        assert not any(pm.get(k) for k in ("dependencies","optionalDependencies","peerDependencies","bundledDependencies","bundleDependencies"))
        assert not set(pm.get("scripts",{}))&{"preinstall","install","postinstall"}
        records[v]={"sha256":sha(p),"integrity":dist["integrity"],"url":dist["tarball"],"shasum":dist["shasum"],"manifest":pm}
    row=next(b for keys,b,body in rows if keys==["yaml@^2.2.1"])
    assert ("integrity",records[old]["integrity"]) in before["yaml@^2.2.1"]
    assert ("resolved",records[old]["url"]) in before["yaml@^2.2.1"]
    repl='yaml@^2.2.1:\n  version "'+new+'"\n  resolved "'+records[new]["url"]+'"\n  integrity '+records[new]["integrity"]+'\n'
    assert original.count(row)==1
    candidate=original.replace(row,repl,1);after,_=blocks(candidate)
    assert before.keys()==after.keys() and {k for k in before if before[k]!=after[k]}=={"yaml@^2.2.1"}
    (out/"yaml-candidate.lock").write_text(candidate)
    (out/"yaml-publisher-proof.json").write_text(json.dumps(records,indent=2))
    print(json.dumps({"publisher_verified":True,"changed_selectors":1,"dependency_free":True}))
elif mode=="apply":
    records=load(out/"yaml-publisher-proof.json")
    assert target.is_dir() and not target.is_symlink() and load(target/"package.json")["version"]==old
    a,b=(tarfiles(out/("yaml-"+v+".tgz")) for v in (old,new))
    for v in (old,new):assert sha(out/("yaml-"+v+".tgz"))==records[v]["sha256"]
    # Preserve exact outside-target runtime bytes, links and modes, not just versions.
    def snapshot():
        h=hashlib.sha256();count=0
        for d,dirs,files in os.walk(root,followlinks=False):
            dirs.sort();files.sort()
            for n in sorted(dirs+files):
                p=pathlib.Path(d)/n
                if p==target or p.is_relative_to(target) or p==root/"yarn.lock":continue
                st=p.lstat()
                if stat.S_ISLNK(st.st_mode):v=os.readlink(p)
                elif stat.S_ISREG(st.st_mode):v=sha(p)
                elif stat.S_ISDIR(st.st_mode):v=None
                else:raise RuntimeError("unexpected file type")
                h.update((json.dumps([str(p.relative_to(root)),st.st_mode,v])+"\n").encode());count+=1
        return {"sha256":h.hexdigest(),"entries":count}
    actual={p.relative_to(target) for p in target.rglob("*") if p.is_file()}
    assert actual==set(a),{"extra":sorted(map(str,actual-set(a))),"missing":sorted(map(str,set(a)-actual))}
    for n,(raw,_) in a.items():assert not (target/n).is_symlink() and (target/n).read_bytes()==raw
    before=snapshot()
    for n in a.keys()-b.keys():(target/n).unlink()
    for n,(raw,mode) in b.items():
        p=target/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(mode);assert p.read_bytes()==raw
    (root/"yarn.lock").write_bytes((out/"yaml-candidate.lock").read_bytes())
    after=snapshot();assert before==after
    assert {p.relative_to(target) for p in target.rglob("*") if p.is_file()}==set(b)
    result={"old_version":old,"new_version":new,"old_files":len(a),"new_files":len(b),"non_target_tree":after,"non_target_bytes_equal":True,"exact_publisher_bytes":True,"formal_repair":False}
    (out/"yaml-patch-proof.json").write_text(json.dumps(result,indent=2));print(json.dumps(result))
else:raise ValueError(mode)
