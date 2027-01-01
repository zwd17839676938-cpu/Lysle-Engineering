"""Read-only checks of the locked public ModelAudit package and Cargo archives.
See D04 stage/restore, Cargo registry package documentation and Maturin CycloneDX.
Never load or run the extension or any source under inspection.
"""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile
import tomllib
from zipfile import ZipFile


MANIFESTS = Path(__file__).resolve().parents[1] / "manifests"
CRATES = "registry+https://github.com/rust-lang/crates.io-index"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def table(name, digest):
    data = (MANIFESTS / name).read_bytes()
    assert sha(data) == digest, name
    return [line.split("\t") for line in data.decode().splitlines()]


def inputs():
    sources = table("r98-d04-picklescan-sources.tsv",
                    "a68b97c200185a336b0fca0c9f904d8efef2505bad5ad29c5569317884400f84")
    deps = table("r98-d04-picklescan-crates.tsv",
                 "78c1e6d4d91792b9330aa5ad912cf316936937824391ed4fd6648cbcf48297b1")
    assert len(sources) == len({r[0] for r in sources}) == 25
    assert len(deps) == len({r[0] for r in deps}) == 14
    return sources, {r[0]: r[1:] for r in deps}


def check_sources(root):
    sources, deps = inputs()
    for name, _, size, digest in sources:
        path = root / name
        assert path.is_file() and not path.is_symlink()
        assert int(size) == path.stat().st_size and sha(path.read_bytes()) == digest, name
    files = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    assert files == {x[0] for x in sources}
    lock = tomllib.loads((root / "Cargo.lock").read_text())
    packages = lock["package"]
    assert lock["version"] == 4 and len(packages) == len({p["name"] for p in packages}) == 15
    registry = {p["name"]: p for p in packages if "source" in p}
    assert registry.keys() == deps.keys()
    for name, (version, checksum, _, _) in deps.items():
        p = registry[name]
        assert (p["source"], p["version"], p["checksum"]) == (CRATES, version, checksum), name
    local, = [p for p in packages if "source" not in p]
    assert local == dict(name="modelaudit-picklescan-rust", version="0.2.1", dependencies=["pyo3"])
    graph = {p["name"]: sorted(p.get("dependencies", [])) for p in packages}
    assert sum(map(len, graph.values())) == 23
    assert all(set(edges) <= set(registry) for edges in graph.values())
    return graph


def check_sbom(root, wheel):
    graph = check_sources(root)
    _, deps = inputs()
    with ZipFile(wheel) as z:
        assert len(z.namelist()) == len(set(z.namelist())) and z.testzip() is None
        data = z.read("modelaudit_picklescan-0.2.1.dist-info/sboms/modelaudit-picklescan-rust.cyclonedx.json")
        sbom = json.loads(data)
    assert (sbom["bomFormat"], sbom["specVersion"]) == ("CycloneDX", "1.5")
    assert len(sbom["components"]) == len(deps)
    assert {c["name"] for c in sbom["components"]} == set(deps)
    refs = {}
    for component in sbom["components"]:
        name = component["name"]
        version, expected, license_text, vcs = deps[name]
        assert component["version"] == version
        assert component["purl"] == "pkg:cargo/" + name + "@" + version
        assert component["hashes"] == [dict(alg="SHA-256", content=expected)]
        assert component["licenses"] == [dict(expression=license_text)]
        assert [r["url"] for r in component["externalReferences"] if r["type"] == "vcs"] == [vcs]
        ref = CRATES + "#" + name + "@" + version
        assert component["bom-ref"] == ref
        refs[ref] = name
    root_ref = sbom["metadata"]["component"]["bom-ref"]
    assert root_ref.startswith("path+file:") and root_ref.endswith("#modelaudit-picklescan-rust@0.2.1")
    refs[root_ref] = "modelaudit-picklescan-rust"
    assert len(sbom["dependencies"]) == len(refs)
    assert {refs[d["ref"]]: sorted(refs[i] for i in d.get("dependsOn", []))
            for d in sbom["dependencies"]} == graph
    return dict(components=len(deps), nodes=len(refs), edges=sum(map(len, graph.values())),
                sbom_sha256=sha(data))


def inspect_crate(raw, name, expected):
    version, checksum, license_text, vcs = expected
    assert not raw.is_symlink() and raw.is_file() and raw.stat().st_size < 20000000
    assert sha(raw.read_bytes()) == checksum, "crate checksum " + name
    prefix = name + "-" + version
    with tarfile.open(raw, "r:gz") as t:
        members = t.getmembers()
        assert 0 < len(members) == len({m.name for m in members}) <= 10000
        assert sum(m.size for m in members) < 128000000
        assert all(m.isfile() and m.name.startswith(prefix + "/") and
                   ".." not in PurePosixPath(m.name).parts for m in members)
        pkg = tomllib.loads(t.extractfile(prefix + "/Cargo.toml").read().decode())["package"]
        assert (pkg["name"], pkg["version"]) == (name, version)
        assert pkg["license"].replace("/", " OR ") == license_text, (name, pkg["license"], license_text)
        assert pkg["repository"].rstrip("/").removesuffix(".git").lower() == vcs.lower(), name
        info = json.load(t.extractfile(prefix + "/.cargo_vcs_info.json"))
        commit = info["git"]["sha1"]
        assert re.fullmatch("[a-f0-9]{40}", commit)
        notices = {}
        for m in members:
            if re.match(r"(LICENSE|LICENCE|COPYING|NOTICE|COPYRIGHT)([._-]|$)",
                        PurePosixPath(m.name).name, re.I):
                body = t.extractfile(m).read()
                assert body.strip()
                notices[m.name] = sha(body)
        assert notices, "no notice " + name
        return dict(name=name, version=version, sha256=checksum, repository=vcs,
                    archive_members=len(members), archive_bytes=raw.stat().st_size,
                    vcs_commit_claim=commit, dirty=info["git"].get("dirty", False),
                    vcs_path=info.get("path_in_vcs", ""), license=license_text, notices=notices)


def main(mode, project, extra):
    graph = check_sources(project)
    _, deps = inputs()
    result = dict(mode=mode, locked_files=25, packages=len(deps), edges=sum(map(len, graph.values())),
                  admission=False, execution=False)
    if mode == "crates":
        assert len(extra) == 1
        crates, = extra
        expected = [name + "-" + v[0] + ".crate" for name, v in deps.items()]
        assert sorted(expected) == sorted(p.name for p in crates.iterdir())
        result["crates"] = [inspect_crate(crates / p, name, deps[name])
                            for p, name in zip(expected, deps, strict=True)]
    elif mode == "sbom":
        wheel, = extra
        result.update(check_sbom(project, wheel))
    else:
        assert mode == "sources" and not extra
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) < 3:
        raise SystemExit("python3 -IB SCRIPT sources|crates|sbom SOURCE_DIRECTORY [INPUT]")
    main(sys.argv[1], Path(sys.argv[2]), list(map(Path, sys.argv[3:])))
