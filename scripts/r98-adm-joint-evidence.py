#!/usr/bin/env python3
"""Bind a separate adm-zip joint image to actual repair42 and native repair43 evidence."""
import hashlib,json,pathlib,re,stat,sys,tarfile,io,zipfile,base64,csv,shlex
P="Lysle-Engineering/Lysle-Engineering/r26-source-evidence/"
J=P+"r98-yaml-joint/"
def req(x,m):
    if not x:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def archive(p,size,digest,count,inner):
    req(p.stat().st_size==size and sha(p.read_bytes())==digest,"outer archive identity")
    z=zipfile.ZipFile(p);names=z.namelist()
    req(len(names)==len(set(names))==count and z.testzip() is None,"archive CRC/members")
    for x in z.infolist():
        q=pathlib.PurePosixPath(x.filename)
        req(not q.is_absolute() and ".." not in q.parts and "\\" not in x.filename and not stat.S_ISLNK(x.external_attr>>16),"unsafe archive member")
    if inner:
        checked=set()
        for line in z.read("SHA256SUMS").decode().splitlines():
            m=re.fullmatch(r"([a-f0-9]{64}) [ *](.+)",line);req(m is not None,"manifest syntax")
            h,n=m.groups();n=pathlib.PurePosixPath(n).as_posix()
            req(n not in checked and n!="SHA256SUMS" and sha(z.read(n))==h,"inner manifest")
            checked.add(n)
        req(len(checked)==inner and checked|{"SHA256SUMS"}==set(names),"manifest coverage")
    return z
def graph(x):
    rows={}
    def walk(v,k=()):
        req(not v.get("invalid") and not v.get("problems"),"invalid native graph")
        for n,c in (v.get("dependencies") or {}).items():
            key=k+(n,);rows[key]=c.get("version");walk(c,key)
    walk(x);return rows
def physical(x,count):
    req(not x["gaps"],"physical gaps")
    rows={(r["path"] or "."):(r["name"],r["version"],r["manifest_sha256"]) for r in x["rows"]}
    req(len(rows)==len(x["rows"])==count,"physical count")
    return rows
def ids(x):return {("npm",v[0],v[1]) for v in x.values()}
def lock(s):
    out={}
    for b in re.split(r"\n(?=[^\s#])",s):
        ls=b.splitlines()
        if not ls or not ls[0].endswith(":"):continue
        for k in next(csv.reader([ls[0][:-1]],skipinitialspace=True)):
            req(k not in out,"duplicate lock selector");out[k]=tuple(tuple(shlex.split(x.strip())) for x in ls[1:] if x.strip())
    return out
def prepare(native,joint,review,ctx,expected):
    a=archive(native,1839760,"2c6553c570d74b73e47b247680f32f285d7d39516d00cbf45b832ffcb7ff7a3d",59,58)
    j=archive(joint,2406577,"58404018d2a39c8091ba7f82beffd803242beb048247ac27556c235c09e13c4c",237,None)
    r=archive(review,10155680,"d852af1843b16f5f68d07301ed750dc80bf68c99495cd099f6b1c18918b334c8",23,22)
    ctx.mkdir();expected.mkdir()
    def read(z,n):return json.loads(z.read(n))
    g=graph(read(j,J+"candidate-npm.json"));b=graph(read(a,"adm-candidate-npm.json"))
    req(g==graph(read(j,J+"restored-npm.json"))==graph(read(a,"repair42-native-npm.json")),"repair42 graph")
    req(len(g)==len(b)==2177 and g.keys()==b.keys() and {k for k in g if g[k]!=b[k]}=={("adm-zip",)} and g[("adm-zip",)]=="0.5.16" and b[("adm-zip",)]=="0.6.1","strict target-only graph delta")
    orig=physical(read(j,J+"candidate-physical.json"),1045)
    req(orig==physical(read(j,J+"restored-physical.json"),1045),"repair42 restored manifest equality")
    native_after=physical(read(a,"adm-candidate-inventory.json"),1042)
    root=j.read(P+"r83-mcp/original-package.json");prior=a.read("package.json")
    req(root==prior+b"\n" and sha(root)==orig["."][2],"actual accepted root bytes")
    root_new=a.read("adm-candidate-package.json")+b"\n"
    x,y=json.loads(root),json.loads(root_new);req(x["dependencies"]["adm-zip"]=="^0.5.16","old selector");x["dependencies"]["adm-zip"]="^0.6.1";req(x==y,"only direct declaration")
    root_change,n=re.subn(rb'("adm-zip"\s*:\s*)"\^0\.5\.16"',rb'\g<1>"^0.6.1"',root)
    req(n==1 and root_change==root_new,"root bytes")
    oldlock=a.read("yaml42-apply/yaml-candidate.lock");newlock=a.read("adm-candidate.lock")
    req(sha(oldlock)=="c57e48fa5baa1721a5cff1840dc6cabc82b88ae173547ed08216fa859e432554","repair42 lock")
    l,m=lock(oldlock.decode()),lock(newlock.decode());k="adm-zip@^0.5.16";k2="adm-zip@^0.6.1"
    req(k in l and k2 in m and m.keys()==(l.keys()-{k})|{k2} and all(m[q]==l[q] for q in l if q!=k),"only target lock selector")
    want=dict(orig);want["."]=(orig["."][0],orig["."][1],sha(root_new));want["node_modules/adm-zip"]=native_after["node_modules/adm-zip"]
    req(all(want[q]==native_after[q] for q in native_after if q!=".") and len(want.keys()-native_after.keys())==3 and ids(want)==ids(native_after) and len(ids(want))==922,"native and original joint scope")
    scope=read(a,"adm-scope.json");req(ids(want)=={tuple(x) for x in scope["merged-intelligence"]},"candidate identities")
    allids={tuple(x) for v in scope.values() for x in v};old={tuple(x) for x in read(j,J+"findings.json")};new={tuple(x) for x in read(a,"adm-findings.json")}
    req(len(allids)==2284 and allids=={tuple(x) for x in read(a,"adm-expected.json")} and len(old)==169 and len(new)==161 and len(old-new)==8 and all(x[:3]==("npm","adm-zip","0.5.16") for x in old-new) and not new-old,"actual native benefit")
    req(("npm","yaml","2.8.3") in allids and ("npm","yaml","2.4.2") not in allids,"accepted YAML retained")
    records=read(r,"publisher-records.json")
    for v,digest,count,dst in (("0.5.16","a6561ed07e4f782af9c6ded9414b4dfc3ee5c0a83a99f2f46b2e605f6e62cf23",19,"old"),("0.6.1","8625031e89912267a5a093fc1e322022d5028b73b45c3274781bc1cf74ee4e82",20,"new")):
        raw=r.read("adm-zip-"+v+".tgz");proof=records["adm-zip@"+v]
        req(sha(raw)==digest==proof["sha256"] and "sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()==proof["integrity"],"publisher digest")
        row=l[k] if dst=="old" else m[k2];req(("integrity",proof["integrity"]) in row and ("resolved",proof["url"]) in row,"lock publisher binding")
        dest=ctx/dst;dest.mkdir();seen=set()
        with tarfile.open(fileobj=io.BytesIO(raw)) as t:
            for z in t:
                q=pathlib.PurePosixPath(z.name);req(not q.is_absolute() and q.parts[0]=="package" and ".." not in q.parts,"tar path")
                if z.isdir():continue
                req(z.isfile() and len(q.parts)>1 and q.parts[1]!="node_modules" and q not in seen,"tar member")
                seen.add(q);p=dest.joinpath(*q.parts[1:]);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(t.extractfile(z).read());p.chmod(z.mode&0o777)
        req(len(seen)==count,"publisher file count")
        p=load(dest/"package.json");req(p["name"]=="adm-zip" and p["version"]==v and p["license"]=="MIT" and not any(p.get(f) for f in ("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies")) and not set(p.get("scripts",{}))&{"preinstall","install","postinstall"},"publisher manifest")
    for n,raw in (("original.lock",oldlock),("candidate.lock",newlock),("original.package.json",root),("candidate.package.json",root_new)):(ctx/n).write_bytes(raw)
    for n,raw in (("actual-npm.json",a.read("adm-candidate-npm.json")),("physical-inventory.json",a.read("adm-candidate-inventory.json")),("combined-identity-input.json",a.read("adm-scope.json")),("findings.json",a.read("adm-findings.json")),("baseline-findings.json",j.read(J+"findings.json")),("baseline-npm.json",j.read(J+"candidate-npm.json")),("baseline-physical.json",j.read(J+"candidate-physical.json"))):(expected/n).write_bytes(raw)
    (expected/"image-physical.json").write_text(json.dumps({"gaps":[],"rows":[{"path":k,"name":v[0],"version":v[1],"manifest_sha256":v[2]} for k,v in sorted(want.items())]}))
    print(json.dumps({"verified_original_archives":3,"zip_members":319,"inner_hashes_where_complete":80,"native_actual_matches":161,"expected_image_roots":1045,"formal_repair":False}))
def verify(expected,bg,bi,ag,ai,out,live=False):
    a,b=graph(load(bg)),graph(load(ag));x,y=physical(load(bi),1045),physical(load(ai),1045)
    req(b==graph(load(expected/"actual-npm.json")) and y==physical(load(expected/"image-physical.json"),1045),"actual candidate graph and manifests")
    if live:
        req(a==b and x==y,"post-recovery actual equality")
    else:
        req(a==graph(load(expected/"baseline-npm.json")) and x==physical(load(expected/"baseline-physical.json"),1045),"actual repair42 image equality")
        req(a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={("adm-zip",)} and x.keys()==y.keys() and {k for k in x if x[k]!=y[k]}=={".","node_modules/adm-zip"},"actual target-only delta")
    req(len(b)==2177 and len(ids(y))==922,"actual scope")
    result={"actual_paths":2177,"physical_roots":1045,"app_identities":922,"strict_non_target_graph_differences":0,"only_direct_root_and_target_manifests_changed":True,"exact_actual_candidate_manifests":True,"after_recovery":live,"formal_repair":False}
    out.write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=="__main__":
    mode=sys.argv[1];p=list(map(pathlib.Path,sys.argv[2:]))
    if mode=="prepare":prepare(*p)
    elif mode in ("image","live"):verify(*p,live=mode=="live")
    else:raise ValueError(mode)
