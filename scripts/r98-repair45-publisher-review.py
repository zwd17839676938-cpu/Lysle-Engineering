#!/usr/bin/env python3
"""Check genuine publisher archives against accepted repair44 inventory and historical snapshot.
This is acquisition and declared-closure review, not a native application repair.
"""
import base64,csv,hashlib,io,json,pathlib,re,shlex,sys,tarfile,urllib.parse,urllib.request,zipfile
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url,limit):
    u=urllib.parse.urlsplit(url);require(u.scheme=="https" and u.hostname=="registry.npmjs.org" and not u.query and not u.fragment,"registry origin")
    with urllib.request.urlopen(url,timeout=45) as r:
        require(urllib.parse.urlsplit(r.geturl()).hostname=="registry.npmjs.org","redirect origin")
        b=r.read(limit+1);require(len(b)<=limit,"download limit");return b
def load(p):return json.loads(p.read_text())
def lock(s):
    out={}
    for b in re.split(r"\n(?=[^\s#])",s):
        ls=b.splitlines()
        if not ls or not ls[0].endswith(":"):continue
        for k in next(csv.reader([ls[0][:-1]],skipinitialspace=True)):
            require(k not in out,"duplicate lock selector")
            out[k]=tuple(tuple(shlex.split(x.strip())) for x in ls[1:] if x.strip())
    return out
def fetch(n,v,out):
    d=json.loads(get("https://registry.npmjs.org/"+n+"/"+v,4000000))
    require(d["name"]==n and d["version"]==v,"metadata identity")
    dist=d["dist"];raw=get(dist["tarball"],30000000)
    require(dist["integrity"]=="sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode() and dist["shasum"]==hashlib.sha1(raw).hexdigest(),"publisher digest")
    members={}
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for x in t:
            p=pathlib.PurePosixPath(x.name);require(not p.is_absolute() and p.parts[0]=="package" and ".." not in p.parts,"tar path")
            if x.isdir():continue
            require(x.isfile() and len(p.parts)>1 and p not in members,"tar member")
            members[p]=sha(t.extractfile(x).read())
        m=json.load(t.extractfile("package/package.json"))
    require(m["name"]==n and m["version"]==v,"tar manifest identity")
    f=out/(n.replace("/","_")+"-"+v+".tgz");f.write_bytes(raw)
    return {"name":n,"version":v,"sha256":sha(raw),"integrity":dist["integrity"],"shasum":dist["shasum"],"url":dist["tarball"],"files":len(members),"license":m.get("license"),"manifest":m}
def main():
    native,joint,independent,out=map(pathlib.Path,sys.argv[1:])
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    for p,s,h in [(native,2758837,"b3a804a8504fd3b9b75be70aec7c77823d9dc8692b9895298f085b5ef0c5300a"),(joint,3243604,"a18fc9955f3b2ae08172a7297686de6a11ec04ee26be86cd0984cd3162cbf1a5"),(independent,341182,"08aaffe930d20af4bb870b70b7f2307c5e9d24557a36c0e1739bdbd0fb98c3b7")]:
        require(p.stat().st_size==s and sha(p.read_bytes())==h,"original identity")
    with zipfile.ZipFile(native) as a,zipfile.ZipFile(joint) as j,zipfile.ZipFile(independent) as i:
        require(all(z.testzip() is None for z in (a,j,i)),"original CRC")
        prefix="Lysle-Engineering/Lysle-Engineering/r26-source-evidence/r98-diff-joint/"
        old={tuple(k) for k in json.loads(j.read(prefix+"findings.json"))}
        scope={k:[tuple(x) for x in rows] for k,rows in json.loads(a.read("diff-scope.json")).items()}
        ids={x for rows in scope.values() for x in rows}
        require(len(old)==160 and len(ids)==2283 and all(("npm",n,v) in ids for n,v in (("yaml","2.8.3"),("adm-zip","0.6.1"),("diff","8.0.4"))),"accepted repair44 identity")
        require(old=={tuple(k) for k in json.loads(a.read("diff-findings.json"))}=={tuple(k) for k in json.loads(i.read("expected-findings.json"))} and ids=={tuple(k) for k in json.loads(i.read("expected.json"))},"independent baseline")
        require(sha(a.read("diff-findings.json"))=="7448c4b764ae9c74920c3c35508ac2365e6df063fd2f2bee6ccff2397a6e25d0","baseline findings digest")
        locks=lock(a.read("diff-candidate.lock").decode())
    pairs=[("css-what","6.1.0","8.1.0","merged-intelligence","css-what@^6.1.0"),("css-what","6.2.2","8.1.0","Node-RED native archive",None),("katex","0.16.47","0.18.2","Node-RED native archive",None),("mysql2","3.10.3","3.23.1","merged-intelligence","mysql2@^3.9.8"),("uuid","9.0.1","11.1.1","merged-intelligence","uuid@^9.0.0"),("uuid","8.3.2","11.1.1","merged-intelligence",None),("image-size","1.2.1","2.0.3","merged-intelligence",None),("ajv","8.13.0","8.18.0","merged-intelligence",None),("@grpc/grpc-js","1.8.17","1.13.6","merged-intelligence",None)]
    records={};reviews=[];all_new=set()
    for n,v,w,s,k in pairs:
        row={"name":n,"before":v,"after":w,"scope":s,"selector":k,"historical_matches":sum(x[:3]==("npm",n,v) for x in old),"native_installed":False,"formal_repair":False}
        try:
            for t in (v,w):
                key=n+"@"+t
                if key not in records:records[key]=fetch(n,t,out)
            x,y=(records[n+"@"+t]["manifest"] for t in (v,w))
            fields=("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies")
            changes={f:{"before":x.get(f),"after":y.get(f)} for f in fields if (x.get(f) or {})!=(y.get(f) or {})}
            row.update({"publisher_verified":True,"declaration_changes":changes,"declarations_equal":not changes,"lifecycle_scripts_changed":{f:(x.get("scripts",{}).get(f),y.get("scripts",{}).get(f)) for f in ("preinstall","install","postinstall") if x.get("scripts",{}).get(f)!=y.get("scripts",{}).get(f)},"license":y.get("license"),"candidate_sha256":records[n+"@"+w]["sha256"],"old_identity_shared_across_scopes":sum(("npm",n,v) in vls for vls in scope.values())>1,"new_identity_already_present":("npm",n,w) in ids})
            if k:
                require(k in locks and ("version",v) in locks[k],"original selector")
                require(("integrity",records[n+"@"+v]["integrity"]) in locks[k],"original lock integrity")
            all_new.add(("npm",n,w))
        except Exception as e:
            row.update({"publisher_verified":False,"acquisition_error":str(e)[:250]})
        reviews.append(row)
    require(all_new,"no authenticated candidate")
    (out/"publisher-records.json").write_text(json.dumps(records,indent=2))
    (out/"review.json").write_text(json.dumps(reviews,indent=2))
    (out/"baseline-findings.json").write_text(json.dumps(sorted(old)))
    (out/"baseline-scope.json").write_text(json.dumps(scope,indent=2))
    # Scan prospective identities, not pretend these have been installed.
    (out/"candidate-expected.json").write_text(json.dumps(sorted(all_new)))
    (out/"candidate-input.json").write_text(json.dumps({"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(all_new)]}]}))
    print(json.dumps([{k:v for k,v in x.items() if k!="declaration_changes"} for x in reviews]))
if __name__=="__main__":main()
