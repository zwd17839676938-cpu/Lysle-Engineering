#!/usr/bin/env python3
"""Authenticate actual frozen51 and accepted50 joint originals; derive exact
joint-specific candidate expectations, never silently normalizing live data."""
import base64,hashlib,io,json,pathlib,posixpath,re,stat,sys,tarfile,zipfile
def req(v,label):
    if not v:raise RuntimeError(label)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def write(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2)+"\n")
def archive(p,size,h,count):
    b=p.read_bytes();req(len(b)==size and sha(b)==h,"exact original archive "+p.name)
    z=zipfile.ZipFile(io.BytesIO(b));req(len(z.namelist())==len(set(z.namelist()))==count and z.testzip() is None,"original CRC "+p.name)
    for x in z.infolist():
        k=pathlib.PurePosixPath(x.filename);req(not k.is_absolute() and ".." not in k.parts and not stat.S_ISLNK(x.external_attr>>16),"safe archive member")
    return z
def sums(z,name,expected,complete=False):
    base=posixpath.dirname(name);seen=set()
    for line in z.read(name).decode().splitlines():
        h,k=re.fullmatch(r"([a-f0-9]{64}) [ *](.+)",line).groups()
        req(not pathlib.PurePosixPath(k).is_absolute() and ".." not in pathlib.PurePosixPath(k).parts,"safe hash path")
        k=posixpath.normpath(posixpath.join(base,k));req(k not in seen and sha(z.read(k))==h,"original internal hash "+k);seen.add(k)
    req(len(seen)==expected,"hash count "+name)
    if complete:
        names={k for k in z.namelist() if k.startswith(base+"/")} if base else set(z.namelist())
        excluded={name} if base else {k for k in names if k.endswith("SHA256SUMS")}
        req(seen|excluded==names,"complete original manifest "+name)
    return len(seen)
def graph(v):
    x={}
    def walk(n,chain=()):
        req(not n.get("problems") and not n.get("invalid"),"invalid actual npm graph")
        for k,r in (n.get("dependencies") or {}).items():
            q=chain+(k,);req(q not in x,"duplicate actual graph path");x[q]=r.get("version");walk(r,q)
    walk(v);return x
def rows(v):
    req(not v.get("gaps",[]),"actual inventory gaps")
    d={}
    for r in v["rows"]:
        p=r["path"];req(p not in d,"duplicate physical root")
        d[p]=(r["name"],r["version"],r["manifest_sha256"])
    return d
def ids(v):return {("npm",n,ver) for n,ver,h in v.values()}
def scope(v):return {k:{tuple(x) for x in s} for k,s in v.items()}
def findings(v):
    ids=set();f=set()
    for r in v["results"]:
        for p in r["packages"]:
            q=p["package"];k=(q["ecosystem"],q["name"],q["version"]);ids.add(k)
            for x in p.get("vulnerabilities",[]):f.add((*k,x["id"]))
    return ids,f
def pkg(z,records,n,v,d):
    k=n+"@"+v;r=records[k];raw=z.read("publisher/"+n.replace("/","-")+"-"+v+".tgz")
    req(sha(raw)==r["sha256"] and "sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()==r["integrity"],"official publisher digest "+k)
    d.mkdir();seen=set()
    with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
        for x in t:
            p=pathlib.PurePosixPath(x.name);req(not p.is_absolute() and ".." not in p.parts and p.parts[0]==r["archive_root"],"safe publisher member")
            if x.isdir():continue
            req(x.isfile(),"unexpected official publisher type")
            rel=pathlib.Path(*p.parts[1:]);req(rel.as_posix() not in seen,"duplicate publisher member")
            b=t.extractfile(x).read();dst=d/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b);dst.chmod(x.mode&0o777);seen.add(rel.as_posix())
    req(load(d/"package.json")==r["manifest"],"official publisher manifest "+k)
F="r98-multer51-frozen-measure/";N="r98-multer51-native/";J="Lysle-Engineering/Lysle-Engineering/r26-source-evidence/r98-ajv8-joint/"
T="node_modules/multer";ORPHANS={"node_modules/concat-stream","node_modules/buffer-from","node_modules/typedarray"}
EXP=("exceljs","unzipper","fstream","mkdirp","minimist")
def prepare(originals,ctx,out):
    ctx.mkdir();out.mkdir()
    z=archive(originals/"17123486416.zip",8633103,"06e1bdf8d4fc3bebb1cf7632ba816d43ed3aa1edfd2599e29a583f11f19937fc",352)
    counts={n:len(z.read(n).splitlines()) for n in z.namelist() if n.endswith("SHA256SUMS")}
    req(counts["SHA256SUMS"]==342 and sum(counts.values())==602,"full explicit success sums")
    for n,c in counts.items():sums(z,n,c,True)
    j=archive(originals/"17051460613.zip",8119364,"9c53e570159925a3cf32badb871671acf7f34ac92f68181a66d0d319ce2b2f15",501)
    sums(j,J+"SHA256SUMS",42,True)
    p=archive(originals/"17053109756.zip",594013,"5d1052c518b3f1d25ce2b52bf07b363846910248edea14b64fdbdabacec351a7",41);sums(p,"SHA256SUMS",40,True)
    def get(x,n):return json.loads(x.read(n))
    v=get(z,F+"summary.json");r=get(z,F+"path-relocation-proof.json")
    req(v["explicit_frozen_placement_reconstruction_verified"] and v["actual_original_server_passed"] and v["actual_original_middleware_exports"]==6 and v["assertions_each"]==46 and v["actual_full_scan_identities"]==2278 and v["actual_remaining_matches"]==139 and not v["formal_repair"] and r["exact_raw_bytes_equal"] and r["post_application_raw_bytes_equal"] and r["both_disposable_roots_restored"],"exact actual explicit frozen success")
    native=get(z,F+"candidate-physical.json");actualj=get(j,J+"restored-physical.json");old=get(p,"original-physical.json")
    x=rows(actualj);a=rows(old);b=rows(native)
    extra={"node_modules/protobufjs/node_modules/@protobufjs/utf8","node_modules/@huggingface/transformers/node_modules/@protobufjs/utf8","node_modules/nice-grpc/node_modules/@protobufjs/utf8"}
    req(len(x)==1044 and len(a)==1041 and len(b)==1034 and x.keys()-a.keys()==extra|{""} and a.keys()-x.keys()=={"."},"exact inherited joint/native physical difference")
    req(all(x[k]==a[k] for k in a if k!=".") and all(x[k]==("@protobufjs/utf8","1.1.1","0487ccf34c45f9a65ebc1cc553a9898df191e3f9cd530bf2aea7ad341c02afdc") for k in extra),"all inherited nonroot physical manifests")
    oldraw=j.read(J+"candidate-joint-package.json");req(sha(oldraw)==x[""][2]=="1068c3b5993a0fa17135aa9bdb37f536c2d293894155ba4009da27c813287ed2" and oldraw.count(b'"multer": "2.0.0"')==1,"actual joint root selector")
    newraw=oldraw.replace(b'"multer": "2.0.0"',b'"multer": "2.5.0"',1);oldjson=json.loads(oldraw);oldjson["dependencies"]["multer"]="2.5.0";req(oldjson==json.loads(newraw),"only joint target root selector changed")
    removed={k for k in x if any(k==o or k.startswith(o+"/") for o in ORPHANS)}
    req(removed==a.keys()-b.keys() and len(removed)==7,"exact seven orphan physical roots")
    e={k:v for k,v in x.items() if k not in removed};e[T]=b[T];e[""]=(x[""][0],x[""][1],sha(newraw))
    req(len(e)==1037 and len(ids(e))==916 and all(e[k]==b[k] for k in b if k!="."),"joint expected inventory")
    g=graph(get(j,J+"restored-npm.json"));ng=graph(get(z,F+"candidate-npm.json"))
    req(g==graph(get(p,"original-npm.json")) and len(g)==2176 and len(ng)==2160 and ng==graph(get(z,N+"candidate-npm.json")),"actual inherited native and joint graphs")
    expected={k:v for k,v in g.items() if not (k[0]=="multer" and len(k)>1 and k[1] not in {"append-field","busboy","type-is"})};expected[("multer",)]="2.5.0";expected[EXP]="1.2.8"
    req(ng==expected,"exact native measured logical expansion")
    before=scope(get(p,"control-scope.json"));after=scope(get(z,F+"scope.json"));req(ids(x)==before["merged-intelligence"] and ids(e)==after["merged-intelligence"] and all(after[k]==before[k] for k in before if k!="merged-intelligence"),"exact whole scope delta")
    control=findings(get(j,J+"osv-result.json"));candidate=findings(get(z,F+"osv-result.json"))
    req(len(control[0])==2280 and len(control[1])==150 and len(candidate[0])==2278 and len(candidate[1])==139 and control[0]-candidate[0]=={("npm","multer","2.0.0"),("npm","concat-stream","1.6.2")} and not candidate[0]-control[0] and len(control[1]-candidate[1])==11 and not candidate[1]-control[1],"exact historical whole scope findings delta")
    for k,data in (("original-joint-package.json",oldraw),("candidate-joint-package.json",newraw),("original.lock",p.read("original.lock")),("candidate.lock",p.read("candidate.lock"))):(ctx/k).write_bytes(data)
    req(p.read("candidate.lock")==z.read(N+"candidate.lock"),"exact frozen candidate lock")
    records=get(p,"publisher-records.json");closure={}
    for k,row in sorted(get(p,"physical-closure.json").items()):
        req(x[k]==(row["name"],row["version"],row["manifest_sha256"]),"actual joint official closure "+k)
        label="publisher-"+str(len(closure));pkg(p,records,row["name"],row["version"],ctx/label);closure[k]=label
    pkg(p,records,"multer","2.5.0",ctx/"new-target")
    write(ctx/"proof.json",{"target":T,"orphans":sorted(ORPHANS),"closure":closure,"control_paths":sorted(x),"removed_paths":sorted(removed),"original_root_sha256":sha(oldraw),"candidate_root_sha256":sha(newraw),"original_lock_sha256":sha(p.read("original.lock")),"candidate_lock_sha256":sha(p.read("candidate.lock")),"source_reference":get(z,N+"source-reference-proof.json"),"original_resolution":get(z,N+"original-resolution-proof.json"),"candidate_resolution":get(z,N+"candidate-resolution-proof.json")})
    (out/"control-npm.json").write_bytes(j.read(J+"restored-npm.json"));(out/"candidate-npm.json").write_bytes(z.read(F+"candidate-npm.json"))
    (out/"control-physical.json").write_bytes(j.read(J+"restored-physical.json"))
    write(out/"candidate-physical.json",{"rows":[{"path":k,"name":v[0],"version":v[1],"manifest_sha256":v[2]} for k,v in sorted(e.items())],"gaps":[]})
    for label,v in (("control",before),("candidate",after)):write(out/(label+"-scope.json"),{k:sorted(s) for k,s in v.items()})
    for label,v in (("control",control),("candidate",candidate)):
        write(out/(label+"-identities.json"),sorted(v[0]));write(out/(label+"-findings.json"),sorted(v[1]))
    for label in ("original","candidate"):
        (out/(label+"-probe.json")).write_bytes(z.read(N+label+"-probe.json"))
        (out/(label+"-wrapper.json")).write_bytes(z.read("r98-multer51-original-wrappers/"+label+".json"))
    for n in ("candidate-probe.json","candidate-uuid9-probe.json","candidate-uuid8-probe.json"):
        (out/("retained-"+n)).write_bytes(j.read(J+n))
    write(out/"binding.json",{"actual_explicit_original":17123486416,"actual_accepted50_joint_original":17051460613,"actual_publisher_original":17053109756,"expected_joint_candidate_roots":1037,"expected_logical_paths":2160,"actual_joint_candidate_measured":False,"formal_repair":False})
def verify(expected,npm,physical,out,label):
    l=label.name
    req(l in ("control","candidate"),"label")
    actual=rows(load(physical));want=rows(load(expected/(l+"-physical.json")))
    req(actual==want,"actual full joint physical inventory")
    req(graph(load(npm))==graph(load(expected/(l+"-npm.json"))),"actual full unfiltered joint logical graph")
    write(out,{"stage":l,"actual_physical_roots":len(actual),"actual_logical_paths":len(graph(load(npm))),"actual_identities":len(ids(actual)),"actual_non_target_graph_and_manifest_equal":True,"formal_repair":False})
def make_scope(expected,physical,dual,out,label):
    l=label.name;actual=scope(load(dual));actual["merged-intelligence"]=ids(rows(load(physical)))
    req(actual==scope(load(expected/(l+"-scope.json"))),"actual full three-core scope")
    write(out,{"results":[{"packages":[{"package":{"ecosystem":a,"name":b,"version":c}} for a,b,c in sorted({tuple(x) for v in actual.values() for x in v})]}]})
def scan(expected,result,out,label):
    l=label.name;actual=findings(load(result))
    req(actual==({tuple(x) for x in load(expected/(l+"-identities.json"))},{tuple(x) for x in load(expected/(l+"-findings.json"))}),"actual full same-snapshot scan exact")
    write(out,{"stage":l,"actual_identities":len(actual[0]),"remaining_matches":len(actual[1]),"formal_repair":False})
if __name__=="__main__":
    globals()[sys.argv[1]](*map(pathlib.Path,sys.argv[2:]))
