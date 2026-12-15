#!/usr/bin/env python3
"""Integrate only the already verified publisher lock closure into exact R82 lock."""
import csv,hashlib,json,pathlib,re,shlex,sys,tarfile
root,prior,latest,out=map(pathlib.Path,sys.argv[1:])
def parse(s):
    out={};rows=[]
    for b in re.split(r"\n(?=[^\s#])",s):
        ls=b.splitlines()
        if not ls or not ls[0].endswith(":"):continue
        sels=next(csv.reader([ls[0][:-1]],skipinitialspace=True))
        body=tuple(tuple(shlex.split(x.strip())) for x in ls[1:] if x.strip())
        row={"selectors":sels,"raw":b,"body":body};rows.append(row)
        for k in sels:
            assert k not in out
            out[k]=row
    return out,rows
proof=json.loads((prior/"target-lock-proof.json").read_text())
assert (proof["only_target"],proof["before"],proof["after"])==("body-parser","1.20.4","1.20.9")
raw=(prior/"target-publisher.tgz").read_bytes()
assert hashlib.sha256(raw).hexdigest()==proof["publisher_sha256"]
with tarfile.open(prior/"target-publisher.tgz") as t:
    m=json.load(t.extractfile("package/package.json"));assert m["name"]=="body-parser" and m["version"]=="1.20.9" and m["license"]=="MIT"
    assert m["dependencies"]==proof["candidate_dependencies"]
assert (root/"package.json").read_bytes()==(prior/"package.json").read_bytes()==(latest/"package.json").read_bytes()
before=(root/"yarn.lock").read_text()
assert (root/"yarn.lock").read_bytes()==(latest/"yarn.lock").read_bytes()
old,_=parse((prior/"before-yarn.lock").read_text());new,newrows=parse((prior/"yarn.lock").read_text());base,baserows=parse(before)
targets={k for group in proof["groups"] for k in group}
assert targets=={"body-parser@^1.20.3","body-parser@~1.20.3"}
assert old.keys()<=new.keys()
assert {k for k in old if old[k]["body"]!=new[k]["body"]}==targets
added=new.keys()-old.keys()
assert len(added)==4 and targets<=base.keys()
assert all(base[k]["body"]==old[k]["body"] for k in targets)
shared=added&base.keys();missing=added-base.keys()
assert len(shared)==3 and missing=={"qs@~6.16.0"}
assert all(base[k]["body"]==new[k]["body"] for k in shared)
text=before
for row in baserows:
    if not set(row["selectors"])&targets:continue
    assert set(row["selectors"])<=targets
    r=new[row["selectors"][0]]
    assert set(r["selectors"])==set(row["selectors"]) and text.count(row["raw"])==1
    text=text.replace(row["raw"],r["raw"],1)
for row in newrows:
    if not set(row["selectors"])&missing:continue
    assert set(row["selectors"])<=missing
    text=text.rstrip()+"\n\n"+row["raw"].rstrip()+"\n"
after,_=parse(text)
assert after.keys()==base.keys()|missing
assert all(after[k]["body"]==base[k]["body"] for k in base.keys()-targets)
assert all(after[k]["body"]==new[k]["body"] for k in targets|added)
(out/"latest-publisher-yarn.lock").write_text(text)
(out/"latest-publisher-lock-proof.json").write_text(json.dumps({"changed_original_selectors":sorted(targets),"reused_exact_selectors":sorted(shared),"added_selectors":sorted(missing),"unrelated_selectors_unchanged":True,"publisher_sha256":proof["publisher_sha256"],"official_version":"1.20.9","formal_repair":False},indent=2))
print((out/"latest-publisher-lock-proof.json").read_text())
