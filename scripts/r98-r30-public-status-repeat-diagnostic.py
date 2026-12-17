import base64
import hashlib
import importlib.util
import json
import pathlib
import sys
import zipfile

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def require(condition, label):
    if not condition:
        raise RuntimeError(label)

def parse(raw):
    def pairs(items):
        result = {}
        for k, v in items:
            require(k not in result, "duplicate JSON key: " + k)
            result[k] = v
        return result
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))

def compare(a, b, path=()):
    if type(a) is not type(b):
        return [{"path":list(path),"change":"type","before":a,"after":b}]
    if isinstance(a, dict):
        rows = []
        for key in sorted(a.keys() | b.keys()):
            p = path + (key,)
            if key not in a:
                rows.append({"path":list(p),"change":"added","after":b[key]})
            elif key not in b:
                rows.append({"path":list(p),"change":"removed","before":a[key]})
            else:
                rows.extend(compare(a[key], b[key], p))
        return rows
    if isinstance(a, list):
        rows = []
        for i in range(max(len(a),len(b))):
            p = path + (str(i),)
            if i >= len(a):
                rows.append({"path":list(p),"change":"added","after":b[i]})
            elif i >= len(b):
                rows.append({"path":list(p),"change":"removed","before":a[i]})
            else:
                rows.extend(compare(a[i], b[i], p))
        return rows
    if a != b:
        return [{"path":list(path),"change":"value","before":a,"after":b}]
    return []

REVISIONS=("751bff37182d3f1213fa05d7196b954e230abad9","cb3d680149bf9a3209564e1b27ab3bb355b65707")
FAILURE_SHA="584281b839451bbd254364d65e8fc5c8b7a9e496156cabec71c5c8805c691d79"
SUCCESS_SHA="8852e0ae73cb0d3ef9b73f1dff151a629d0c04f688fd4f0cde2e18737d5a4ba1"
ORIGINAL_MANIFEST="7e9f3702b43b3e960b6527311610e02d296cf914d7a02c9b04272ed13f96200d"

def authenticate(path,expected,size,count):
    require(path.stat().st_size==size and sha(path.read_bytes())==expected,"exact original ZIP "+path.name)
    with zipfile.ZipFile(path) as z:
        names=set(z.namelist())
        require(len(names)==len(z.namelist())==count and z.testzip() is None,"original CRC "+path.name)
        rows={}
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split(maxsplit=1);n=n.removeprefix("./")
            require(n not in rows and sha(z.read(n))==h,"original internal exact hash "+n)
            rows[n]=z.read(n)
        require(set(rows)==names-{"SHA256SUMS"},"complete original manifest")
    return rows

def manifest(raw):
    result={}
    for line in raw.decode().splitlines():
        h,n=line.split(maxsplit=1);n=n.removeprefix("./")
        require(n not in result and len(h)==64,"exact manifest record")
        result[n]=h
    return result

def inspect(failure,success,evidence):
    bad=authenticate(failure,FAILURE_SHA,9294,7)
    good=authenticate(success,SUCCESS_SHA,11497,10)
    original=good["actual-manifest.sha256"]
    require(sha(original)==ORIGINAL_MANIFEST,"original 28-file complete manifest")
    old,previous=manifest(original),manifest(bad["fresh-manifest.sha256"])
    dynamic={"provenance/"+rev+"/onnx-tree.json" for rev in REVISIONS}
    require(len(old)==len(previous)==28 and set(old)==set(previous) and all(old[k]==previous[k] for k in old if k not in dynamic),"all 26 stable input hashes retained")
    report=[]
    for rev in REVISIONS:
        name="provenance/"+rev+"/onnx-tree.json"
        historical=bad[rev+"-historical-onnx-tree.json"]
        failed=bad[rev+"-fresh-onnx-tree.json"]
        require(historical==good[rev+"-historical-onnx-tree.json"] and sha(historical)==old[name] and sha(failed)==previous[name],"raw historical and failure bytes bound")
        h,f=map(parse,(historical,failed))
        require(isinstance(h,list) and isinstance(f,list),"array responses")
        (evidence/(rev+"-historical-onnx-tree.json")).write_bytes(historical)
        (evidence/(rev+"-failed-onnx-tree.json")).write_bytes(failed)
        rounds=[]
        for round_name in ("round1","round2"):
            raw=(evidence/(rev+"-"+round_name+".json")).read_bytes()
            obj=parse(raw);require(isinstance(obj,list),"actual live array")
            rounds.append({"round":round_name,"sha256":sha(raw),"byte_equal_failed":raw==failed,"byte_equal_historical":raw==historical,"historical_to_live":compare(h,obj),"failed_to_live":compare(f,obj)})
        report.append({"revision":rev,"historical_sha256":sha(historical),"failed_sha256":sha(failed),"historical_to_failed":compare(h,f),"observations":rounds})
    (evidence/"field-differences.json").write_text(json.dumps({"diagnostic_only":True,"formal_repair":False,"current_security_scan":False,"raw_preserved":True,"stable_manifest_entries":26,"revisions":report},sort_keys=True,indent=2)+"\n")
    print(json.dumps({"diagnostic_only":True,"revisions":[{"revision":r["revision"],"observations":[{"sha256":x["sha256"],"byte_equal_failed":x["byte_equal_failed"],"byte_equal_historical":x["byte_equal_historical"]} for x in r["observations"]]} for r in report]},sort_keys=True))

if __name__=="__main__":
    inspect(*map(pathlib.Path,sys.argv[1:]))
