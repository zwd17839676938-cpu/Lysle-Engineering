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

def inspect(source, prior, evidence):
    spec = importlib.util.spec_from_file_location("historical", source)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    require(sha(prior.read_bytes()) == "97f082d7937582f2887ee2ca99b661c6b3c029223e43ab56eda2b3b5fb6e19b3","previous failure ZIP SHA256")
    with zipfile.ZipFile(prior) as z:
        names = set(z.namelist())
        require(len(names)==len(z.namelist())==4 and z.testzip() is None,"previous failure CRC")
        seen=set()
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,n=line.split(maxsplit=1); n=n.removeprefix("./")
            require(n not in seen and sha(z.read(n))==h,"previous original internal integrity")
            seen.add(n)
        require(seen==names-{"SHA256SUMS"},"previous original complete manifest")
        rows=[]
        for rev,(expected,_) in mod.EXPECTED.items():
            raw=base64.b64decode(mod.HISTORICAL[rev],validate=True)
            require(sha(raw)==expected,"historical raw API SHA256")
            previous=z.read(rev+"-fresh-onnx-tree.json")
            current=(evidence/(rev+"-fresh-onnx-tree.json")).read_bytes()
            a,b,c=map(parse,(raw,previous,current))
            (evidence/(rev+"-historical-onnx-tree.json")).write_bytes(raw)
            (evidence/(rev+"-previous-onnx-tree.json")).write_bytes(previous)
            rows.append({"revision":rev,"historical_sha256":sha(raw),"previous_sha256":sha(previous),"fresh_sha256":sha(current),"historical_to_previous":compare(a,b),"historical_to_fresh":compare(a,c),"previous_to_fresh":compare(b,c),"raw_fresh_equal_historical":current==raw})
        result={"diagnostic_only":True,"formal_repair":False,"current_security_scan":False,"raw_preserved":True,"revisions":rows}
        (evidence/"field-differences.json").write_text(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False)+"\n")
        print(json.dumps({"diagnostic_only":True,"revisions":[{"revision":r["revision"],"historical_to_fresh":len(r["historical_to_fresh"]),"previous_to_fresh":len(r["previous_to_fresh"]),"raw_fresh_equal_historical":r["raw_fresh_equal_historical"]} for r in rows]},sort_keys=True))

if __name__=="__main__":
    inspect(*map(pathlib.Path,sys.argv[1:]))
