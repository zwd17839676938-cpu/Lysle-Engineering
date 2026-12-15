#!/usr/bin/env python3
"""Check actual shipped browser bytes, not just package-lock versions.
A passing candidate bundle is not a native installation or formal repair45.
"""
import base64, hashlib, io, json, pathlib, re, sys, tarfile, zipfile

BASELINE = "674d70259e1cd020255b6b008be524aa74a945dd7ba4344ff1d88dff81eca9d4"
PARENT = "643a72c8105ef6dbdb8cfb260b0faec484bc2ec60b993912d974a86f46170e59"
SOURCE = "78b57a76eb7b6d5ee3333dfe8aa9285530f9ee71c02d39b7644f1c0a725ace14"
PREFIX = "native/node-red/"
PATHS = {
    "config": "scripts/build/config.js",
    "editor": "packages/node_modules/@node-red/editor-client/src/js/ui/editors/mermaid.js",
    "vendor": "packages/node_modules/@node-red/editor-client/public/vendor/mermaid/mermaid.min.js",
}
VERSIONS = ("11.17.2", "12.2.0", "12.3.0", "12.4.0", "12.4.1")
def require(value, message):
    if not value:
        raise RuntimeError(message)
def sha(data):
    return hashlib.sha256(data).hexdigest()
def archive(path, expected):
    with path.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == expected, "original ZIP digest")
    z = zipfile.ZipFile(path)
    require(len(z.namelist()) == len(set(z.namelist())), "duplicate ZIP members")
    return z
def embedded_version(js):
    versions = re.findall(rb'"renderToHTMLTree"\),[\w$]+="(\d+\.\d+\.\d+)"', js)
    require(len(versions) == 1, "unique embedded KaTeX marker required")
    return versions[0].decode()
def fixed_marker(js):
    return tuple(map(int, embedded_version(js).split("."))) >= (0, 18, 2)
def main():
    baseline, parent, source, output = map(pathlib.Path, sys.argv[1:])
    output.mkdir(parents=True, exist_ok=False)
    with archive(baseline, BASELINE) as b, archive(parent, PARENT) as m, archive(source, SOURCE) as s:
        lock = json.loads(b.read("frozen/package-lock.json"))
        root = json.loads(b.read("frozen/package.json"))
        require(root["devDependencies"]["mermaid"] == "11.17.2", "original root pin")
        require(lock["packages"]["node_modules/katex"]["version"] == "0.16.47", "original KaTeX pin")
        reviews = json.loads(m.read("parent-review.json"))["reviewed_newer_versions"]
        publishers = {x["version"]: x["sha256"] for x in reviews if x.get("publisher_verified")}
        sources = {}
        with s.open("native-runtime.tar.gz") as f, tarfile.open(fileobj=f, mode="r|gz") as t:
            for member in t:
                for key, path in PATHS.items():
                    if member.name == PREFIX + path:
                        require(member.isfile() and key not in sources and member.size < 10000000, "source member")
                        sources[key] = t.extractfile(member).read()
        require(sources.keys() == PATHS.keys(), "missing actual source members")
        require(b'path.join(NODE_MODULES, "mermaid/dist/mermaid.min.js")' in sources["config"] and b"vendor/mermaid/mermaid.min.js" in sources["config"], "original build path")
        require(b"vendor/mermaid/mermaid.min.js?v=${cacheBuster}" in sources["editor"] and b"await mermaid.render(" in sources["editor"], "original browser consumer")
        rows = []
        for v in VERSIONS:
            raw = m.read("mermaid-" + v + ".tgz")
            if v == VERSIONS[0]:
                integrity = "sha512-" + base64.b64encode(hashlib.sha512(raw).digest()).decode()
                require(integrity == lock["packages"]["node_modules/mermaid"]["integrity"], "old lock integrity")
            else:
                require(sha(raw) == publishers[v], "candidate publisher provenance")
            with tarfile.open(fileobj=io.BytesIO(raw)) as t:
                manifest = json.load(t.extractfile("package/package.json"))
                require(manifest["name"] == "mermaid" and manifest["version"] == v, "publisher identity")
                js = t.extractfile("package/dist/mermaid.min.js").read()
                license_bytes = t.extractfile("package/LICENSE").read()
            version = embedded_version(js)
            require(version == ("0.16.47" if v == VERSIONS[0] else "0.18.11"), "unexpected embedded version")
            same = js == sources["vendor"]
            require(same == (v == VERSIONS[0]), "actual served asset provenance")
            marker = fixed_marker(js)
            require(marker == (v != VERSIONS[0]), "browser marker gate")
            rows.append({"mermaid": v, "declared_katex": manifest["dependencies"]["katex"], "embedded_katex": version, "publisher_sha256": sha(raw), "bundle_sha256": sha(js), "bundle_bytes": len(js), "license_sha256": sha(license_bytes), "original_served_bytes_equal": same, "historical_fix_marker_passed": marker})
        # The old bytes must remain a negative control even if a future lock claims a new version.
        require(not fixed_marker(sources["vendor"]), "old served artifact falsely passed")
        report = {"source_sha256": {k: sha(v) for k,v in sources.items()}, "records": rows, "old_runtime_rejected": True, "browser_marker_checks": 5, "actual_browser_functional_test": False, "complete_bundled_component_inventory": False, "source_or_dependency_baseline_changed": False, "formal_repair45": False, "production_clearance": False, "distribution_clearance": False}
        (output / "browser-bundle-provenance.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report))
if __name__ == "__main__":
    main()
