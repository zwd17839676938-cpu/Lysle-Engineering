#!/usr/bin/env python3
"""Bind a separate diff joint image to actual repair43 and native repair44 evidence."""
import hashlib,json,pathlib,re,stat,sys,tarfile,io,zipfile,base64,csv,shlex
P="Lysle-Engineering/Lysle-Engineering/r26-source-evidence/"
J=P+"r98-adm-joint/"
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
def prepare(native,joint,ctx,expected):
    a=archive(native,2758837,"b3a804a8504fd3b9b75be70aec7c77823d9dc8692b9895298f085b5ef0c5300a",79,78)
    j=archive(joint,2825560,"3ebd356448fcda6a52300dbfed9825aec6b9320fca607238311ed6b9fda279a6",253,None)
    ctx.mkdir();expected.mkdir()
    def read(z,n):return json.loads(z.read(n))
    g=graph(read(j,J+"candidate-npm.json"));b=graph(read(a,"diff-candidate-npm.json"))
    req(g==graph(read(j,J+"restored-npm.json"))==graph(read(a,"repair43-native-npm.json")),"repair43 graph")
    req(len(g)==len(b)==2177 and g.keys()==b.keys() and {k for k in g if g[k]!=b[k]}=={("diff",)} and g[("diff",)]=="7.0.0" and b[("diff",)]=="8.0.4","strict target-only graph delta")
    orig=physical(read(j,J+"candidate-physical.json"),1045)
    req(orig==physical(read(j,J+"restored-physical.json"),1045),"repair43 restored manifest equality")
    native_after=physical(read(a,"diff-candidate-inventory.json"),1042)
    prior=a.read("adm-candidate-package.json");root=prior+b"\n"
    req(root==prior+b"\n" and sha(root)==orig["."][2],"actual accepted root bytes")
    root_new=a.read("diff-candidate-package.json")+b"\n"
    x,y=json.loads(root),json.loads(root_new);req(x["dependencies"]["diff"]=="7.0.0","old selector");x["dependencies"]["diff"]="8.0.4";req(x==y,"only direct declaration")
    root_change,n=re.subn(rb'("diff"\s*:\s*)"7\.0\.0"',rb'\g<1>"8.0.4"',root)
    req(n==1 and root_change==root_new,"root bytes")
    oldlock=a.read("adm-candidate.lock");newlock=a.read("diff-candidate.lock")
    req(sha(oldlock)=="183faae557e636a874c4cbc686086f61cfc900ab822e4038049f205d14d5af5d","repair43 lock")
    l,m=lock(oldlock.decode()),lock(newlock.decode());k="diff@7.0.0";k2="diff@8.0.4"
    req(k in l and k2 in m and m.keys()==(l.keys()-{k})|{k2} and all(m[q]==l[q] for q in l if q!=k),"only target lock selector")
    want=dict(orig);want["."]=(orig["."][0],orig["."][1],sha(root_new));want["node_modules/diff"]=native_after["node_modules/diff"]
    req(all(want[q]==native_after[q] for q in native_after if q!=".") and len(want.keys()-native_after.keys())==3 and ids(want)==ids(native_after) and len(ids(want))==922,"native and original joint scope")
    scope=read(a,"diff-scope.json");req(ids(want)=={tuple(x) for x in scope["merged-intelligence"]},"candidate identities")
    allids={tuple(x) for v in scope.values() for x in v};old={tuple(x) for x in read(j,J+"findings.json")};new={tuple(x) for x in read(a,"diff-findings.json")}
    req(len(allids)==2283 and allids=={tuple(x) for x in read(a,"diff-expected.json")} and len(old)==161 and len(new)==160 and old-new=={("npm","diff","7.0.0","GHSA-73rr-hh4g-fpgx")} and not new-old,"actual native benefit")
    req(("npm","yaml","2.8.3") in allids and ("npm","yaml","2.4.2") not in allids and ("npm","adm-zip","0.6.1") in allids and ("npm","adm-zip","0.5.16") not in allids,"accepted YAML retained")
    records=read(a,"diff-publisher/publisher-records.json")
    for v,digest,count,dst in (("7.0.0","9112e79806bd6be578a7a6f124d96711d4060b0bacd4d4bac4e96ae7d08f2ac1",31,"old"),("8.0.4","ef51327ad58243cf533326219f5ebaa5029280bd0fafcc11f7c23156639593d6",136,"new")):
        raw=a.read("diff-publisher/diff-"+v+".tgz");proof=records["diff@"+v]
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
        p=load(dest/"package.json");req(p["name"]=="diff" and p["version"]==v and p["license"]=="BSD-3-Clause" and not any(p.get(f) for f in ("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies")) and not set(p.get("scripts",{}))&{"preinstall","install","postinstall"},"publisher manifest")
    for n,raw in (("original.lock",oldlock),("candidate.lock",newlock),("original.package.json",root),("candidate.package.json",root_new)):(ctx/n).write_bytes(raw)
    for n,raw in (("actual-npm.json",a.read("diff-candidate-npm.json")),("physical-inventory.json",a.read("diff-candidate-inventory.json")),("combined-identity-input.json",a.read("diff-scope.json")),("findings.json",a.read("diff-findings.json")),("baseline-findings.json",j.read(J+"findings.json")),("baseline-npm.json",j.read(J+"candidate-npm.json")),("baseline-physical.json",j.read(J+"candidate-physical.json"))):(expected/n).write_bytes(raw)
    (expected/"image-physical.json").write_text(json.dumps({"gaps":[],"rows":[{"path":k,"name":v[0],"version":v[1],"manifest_sha256":v[2]} for k,v in sorted(want.items())]}))
    print(json.dumps({"verified_original_archives":2,"zip_members":332,"inner_hashes_where_complete":78,"native_actual_matches":160,"expected_image_roots":1045,"formal_repair":False}))
def verify(expected,bg,bi,ag,ai,out,live=False):
    a,b=graph(load(bg)),graph(load(ag));x,y=physical(load(bi),1045),physical(load(ai),1045)
    req(b==graph(load(expected/"actual-npm.json")) and y==physical(load(expected/"image-physical.json"),1045),"actual candidate graph and manifests")
    if live:
        req(a==b and x==y,"post-recovery actual equality")
    else:
        req(a==graph(load(expected/"baseline-npm.json")) and x==physical(load(expected/"baseline-physical.json"),1045),"actual repair43 image equality")
        req(a.keys()==b.keys() and {k for k in a if a[k]!=b[k]}=={("diff",)} and x.keys()==y.keys() and {k for k in x if x[k]!=y[k]}=={".","node_modules/diff"},"actual target-only delta")
    req(len(b)==2177 and len(ids(y))==922,"actual scope")
    result={"actual_paths":2177,"physical_roots":1045,"app_identities":922,"strict_non_target_graph_differences":0,"only_direct_root_and_target_manifests_changed":True,"exact_actual_candidate_manifests":True,"after_recovery":live,"formal_repair":False}
    out.write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=="__main__":
    mode=sys.argv[1];p=list(map(pathlib.Path,sys.argv[2:]))
    if mode=="prepare":prepare(*p)
    elif mode in ("image","live"):verify(*p,live=mode=="live")
    else:raise ValueError(mode)
