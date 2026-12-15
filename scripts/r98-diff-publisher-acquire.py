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
    out=pathlib.Path(sys.argv[1]);out.mkdir(mode=0o700,parents=True,exist_ok=False)
    records={"diff@"+v:fetch("diff",v,out) for v in ("7.0.0","8.0.4")}
    for r in records.values():
        m=r["manifest"];require(m["license"]=="BSD-3-Clause","license")
        require(not any(m.get(k) for k in ("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies")),"runtime closure")
        require(not set(m.get("scripts",{}))&{"preinstall","install","postinstall"},"lifecycle")
        require(not m.get("bin"),"unexpected binary entry")
    (out/"publisher-records.json").write_text(json.dumps(records,indent=2))
    print(json.dumps({k:{a:v for a,v in r.items() if a!="manifest"} for k,r in records.items()}))
if __name__=="__main__":main()
