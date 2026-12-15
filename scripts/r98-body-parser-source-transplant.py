#!/usr/bin/env python3
"""Apply a separately labelled local source transplant; never relabel the publisher version."""
import base64, hashlib, io, json, pathlib, sys, tarfile, urllib.request, urllib.parse
mode, root_arg, review_arg, out_arg = sys.argv[1:]
root, review, out = map(pathlib.Path, (root_arg, review_arg, out_arg))
versions = ("1.20.4", "1.20.9")
paths = ("lib/read.js", "lib/types/json.js", "lib/types/raw.js", "lib/types/text.js", "lib/types/urlencoded.js")
def sha(data):
    return hashlib.sha256(data).hexdigest()
def get(url, cap):
    u = urllib.parse.urlsplit(url)
    assert u.scheme == "https" and u.hostname == "registry.npmjs.org" and not u.query and not u.fragment
    with urllib.request.urlopen(url, timeout=60) as f:
        assert urllib.parse.urlsplit(f.geturl()).hostname == "registry.npmjs.org"
        raw = f.read(cap + 1)
    assert len(raw) <= cap
    return raw
if mode == "acquire":
    rows = json.loads((review/"publisher.json").read_text())
    for version in versions:
        proof = next(x for x in rows if x["name"] == "body-parser" and x["version"] == version)
        meta = json.loads(get("https://registry.npmjs.org/body-parser/"+version, 4_000_000))
        raw = get(meta["dist"]["tarball"], 10_000_000)
        assert sha(raw) == proof["sha256"]
        integrity = "sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()
        assert integrity == meta["dist"]["integrity"] == proof["integrity"]
        assert hashlib.sha1(raw).hexdigest() == meta["dist"]["shasum"]
        (out/("publisher-"+version+".tgz")).write_bytes(raw)
    sys.exit(0)
assert mode == "apply"
packages = {}
for version in versions:
    raw = (out/("publisher-"+version+".tgz")).read_bytes()
    proof = next(x for x in json.loads((review/"publisher.json").read_text()) if x["name"]=="body-parser" and x["version"]==version)
    assert sha(raw) == proof["sha256"]
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        files = {f.name.removeprefix("package/"): t.extractfile(f).read() for f in t if f.isfile() and f.name.startswith("package/")}
    manifest = json.loads(files["package.json"])
    assert manifest["name"] == "body-parser" and manifest["version"] == version and manifest["license"] == "MIT"
    assert files["LICENSE"]
    packages[version] = files
old, new = (packages[v] for v in versions)
assert all(old[p] != new[p] for p in paths)
assert json.loads(old["package.json"])["dependencies"]["qs"] == "~6.14.0"
assert json.loads(new["package.json"])["dependencies"]["qs"] == "~6.16.0"
nodes = {}
for f in root.joinpath("node_modules").rglob("body-parser/package.json"):
    if f.is_symlink() or f.parent.is_symlink(): continue
    m = json.loads(f.read_bytes())
    if m.get("name") != "body-parser" or m.get("version") != versions[0]: continue
    target = f.parent.resolve()
    assert target.is_relative_to(root.resolve())
    nodes[target] = f
assert nodes, "no original physical parser roots"
changes = []
# Validate all exact source bytes before any write.
for d in nodes:
    assert json.loads((d/"package.json").read_bytes()) == json.loads(old["package.json"])
    for p in paths + ("LICENSE",):
        assert (d/p).is_file() and not (d/p).is_symlink() and (d/p).read_bytes() == old[p], str(d/p)
for d in sorted(nodes):
    for p in paths:
        (d/p).write_bytes(new[p])
        assert (d/p).read_bytes() == new[p]
        changes.append({"package_root":str(d.relative_to(root.resolve())), "file":p,"base_sha256":sha(old[p]),"upstream_sha256":sha(new[p])})
    assert json.loads((d/"package.json").read_bytes()) == json.loads(old["package.json"])
(out/"source-transplant.json").write_text(json.dumps({"identity":"local source transplant from publisher 1.20.9 into frozen 1.20.4; not a publisher release","base_version":"1.20.4","source_version":"1.20.9","physical_roots":len(nodes),"changes":changes,"package_manifest_unchanged":True,"publisher_release_gate_passed":False,"formal_repair":False,"vulnerability_scan_identity_unchanged":True},indent=2)+"\n")
print("Local source transplant applied to",len(nodes),"physical parser roots; package identity not promoted")
