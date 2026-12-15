#!/usr/bin/env python3
"""Check genuine publisher archives against accepted repair42 inventory and historical snapshot.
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
    f=out/(n+"-"+v+".tgz");f.write_bytes(raw)
    return {"name":n,"version":v,"sha256":sha(raw),"integrity":dist["integrity"],"shasum":dist["shasum"],"url":dist["tarball"],"files":len(members),"license":m.get("license"),"manifest":m}
def main():
    native,joint,independent,out=map(pathlib.Path,sys.argv[1:])
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    for p,s,h in [(native,1658818,"6f88bb1742f2636aa4057002735e06858c6579540bc83f4b11f5b9b2bbbe7f53"),(joint,2406577,"58404018d2a39c8091ba7f82beffd803242beb048247ac27556c235c09e13c4c"),(independent,356438,"c13977ad7892721a8f5cdffe1144c492892eae3a8b0e2f941ea0e01ad1c33434")]:
        require(p.stat().st_size==s and sha(p.read_bytes())==h,"original identity")
    with zipfile.ZipFile(native) as a,zipfile.ZipFile(joint) as j,zipfile.ZipFile(independent) as i:
        require(all(z.testzip() is None for z in (a,j,i)),"original CRC")
        prefix="Lysle-Engineering/Lysle-Engineering/r26-source-evidence/r98-yaml-joint/"
        old={tuple(k) for k in json.loads(j.read(prefix+"findings.json"))}
        scope={k:[tuple(x) for x in rows] for k,rows in json.loads(a.read("combined-identity-input.json")).items()}
        inv=json.loads(a.read("yaml-candidate-inventory.json"));scope["merged-intelligence"]=sorted({("npm",r["name"],r["version"]) for r in inv["rows"]})
        ids={x for rows in scope.values() for x in rows}
        require(len(old)==169 and len(ids)==2285 and ("npm","yaml","2.8.3") in ids and ("npm","yaml","2.4.2") not in ids,"accepted repair42 identity")
        require(old=={tuple(k) for k in json.loads(a.read("yaml-findings.json"))} and ids=={tuple(k) for k in json.loads(i.read("expected.json"))},"independent baseline")
        require(sha(j.read(prefix+"findings.json"))=="fff40594524ffd3fadf5ea4d86461b389ec44416db30489b30e60e9cfd5d3ded","baseline findings digest")
        locks=lock(a.read("yaml-candidate.lock").decode())
    pairs=[("tar","7.5.22","7.5.24","Node-RED native archive",None),("tar","7.5.24","8.0.4","merged-intelligence","tar@^7.0.1"),("protobufjs","6.11.4","6.11.6","merged-intelligence","protobufjs@^6.8.8"),("protobufjs","7.2.4","7.6.6","merged-intelligence","protobufjs@7.2.4"),("multer","2.0.0","2.5.0","merged-intelligence","multer@2.0.0"),("adm-zip","0.5.16","0.6.1","merged-intelligence","adm-zip@^0.5.16"),("fast-xml-parser","4.5.0","4.5.7","merged-intelligence","fast-xml-parser@^4.3.5")]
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
