"""Compare each public Cargo source member with the pinned upstream Git trees.
Inputs are the unmodified source CI archive, retained API tree responses, and
the pinned VCS table. No checkout, symlink traversal or package execution.
"""
from collections import Counter
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import runpy
import subprocess
import sys
import tarfile
from zipfile import ZipFile


SCRIPTS = Path(__file__).resolve().parent
source = runpy.run_path(str(SCRIPTS / "r98-d04-picklescan-sources.py"))
sha = source["sha"]
inventory = runpy.run_path(str(SCRIPTS / "r98-d04-publisher-readback.py"))["inventory"]


def git_blob(data):
    return subprocess.check_output(["git", "hash-object", "--stdin"], input=data).decode().strip()


def tree_data(folder):
    rows = source["table"](SCRIPTS.parent / "manifests/r98-d04-picklescan-vcs.tsv",
                           "d005ff2b2d45fe5ee32154ab02c3872e339bc7401dda61ea414e6b8c1075a6fe")
    trees = {}
    for url, commit, tree, digest in rows:
        assert (folder / (commit + ".ref")).read_text().split() == [commit, tree]
        raw = (folder / (commit + ".tree")).read_bytes()
        assert sha(raw) == digest
        obj = json.loads(raw)
        assert obj["sha"] == tree and obj["truncated"] is False
        members = {r["path"]: r for r in obj["tree"]}
        assert len(members) == len(obj["tree"])
        trees[url, commit] = members
    assert len(trees) == len(rows) == 10
    return trees


def classify(path, relative, blob, tree):
    # cargo-package rewrites manifests, can generate a lock and records VCS metadata.
    # Cargo.toml.orig must still match the actual upstream manifest.
    if relative == ".cargo_vcs_info.json":
        return "vcs_record"
    if relative == "Cargo.toml":
        return "packaged_manifest"
    if relative == "Cargo.toml.orig":
        path = path.removesuffix(".orig")
    entry = tree.get(path, {})
    if entry.get("type") == "blob" and entry["mode"] in ("100644", "100755") and entry["sha"] == blob:
        return "git_blob"
    if relative == "Cargo.lock":
        return "packaged_lock"
    leaf = PurePosixPath(path).name
    if (entry.get("mode") == "120000" and leaf in ("LICENSE-MIT", "LICENSE-APACHE")
            and relative in (leaf, path) and path.count("/") == 1):
        # A nested package may be included in the workspace crate, or packed separately.
        # Require the original link and its exact regular target in the same Git tree.
        target = tree[leaf]
        if (entry["sha"] == git_blob(("../" + leaf).encode())
                and target["mode"] == "100644" and target["sha"] == blob):
            return "git_license_target"
    return "unresolved"


def compare(archive, folder):
    trees = tree_data(folder)
    expected = source["inputs"]()[1]
    assert archive.stat().st_size == 14585076
    with archive.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == "f425a5e61da0e5fcdd625c2cf14f745c64fb3e6ece2c39b6c4b57bb35561423b"
        with ZipFile(f) as z:
            assert len(z.infolist()) == len(set(z.namelist())) == 73
            assert sum(m.file_size for m in z.infolist()) < 50000000 and z.testzip() is None
            sums = inventory(z.read("SHA256SUMS"))
            assert sums == {p: sha(z.read(p)) for p in z.namelist() if p != "SHA256SUMS"}
            assert z.read("commit.txt").decode().strip() == "6e493604c9359e2f4a6e909b1a92f29fbb407dd1"
            assert z.read("check.exit") == z.read("cargo-fetch.exit") == b"0\n"
            report = json.loads(z.read("crate-check.json"))
            packages = {p["name"]: p for p in report["crates"]}
            assert packages.keys() == expected.keys() and len(packages) == len(report["crates"])
            seen = set()
            totals = Counter()
            rust = notices = 0
            for name, (version, digest, license_text, url) in expected.items():
                item = packages[name]
                assert (item["version"], item["sha256"], item["license"], item["repository"]) == (
                    version, digest, license_text, url)
                prefix = name + "-" + version
                raw = z.read("crates/" + prefix + ".crate")
                assert sha(raw) == digest
                with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
                    members = t.getmembers()
                    assert len(members) == len({m.name for m in members}) == item["archive_members"]
                    assert sum(m.size for m in members) < 128000000 and all(m.isfile() for m in members)
                    info = json.load(t.extractfile(prefix + "/.cargo_vcs_info.json"))
                    ref = (url, info["git"]["sha1"])
                    assert not info["git"].get("dirty", False) and ref[1] == item["vcs_commit_claim"]
                    tree = trees[ref]
                    seen.add(ref)
                    assert info["path_in_vcs"] == item["vcs_path"]
                    names = {m.name for m in members}
                    assert prefix + "/Cargo.toml.orig" in names
                    for m in members:
                        assert m.name.startswith(prefix + "/") and ".." not in PurePosixPath(m.name).parts
                        rel = m.name.removeprefix(prefix + "/")
                        path = str(PurePosixPath(info["path_in_vcs"]) / rel)
                        data = t.extractfile(m).read()
                        blob = git_blob(data)
                        kind = classify(path, rel, blob, tree)
                        totals[kind] += 1
                        rust += int(rel.endswith(".rs"))
                        if m.name in item["notices"]:
                            assert item["notices"][m.name] == sha(data)
                            notices += 1
                        print(json.dumps(dict(package=name, path=rel, git_blob=blob, sha256=sha(data),
                                              kind=kind), sort_keys=True))
    assert seen == set(trees) and sum(totals.values()) == 1240 and notices == 30
    print(json.dumps(dict(outcomes=totals, packages=len(expected), trees=len(trees), rust=rust,
                          notices=notices, acceptance=False, binary_equivalence=False), sort_keys=True))
    return 3 if totals["unresolved"] else 0


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("python3 -IB SCRIPT SOURCE_ZIP GIT_TREE_DIRECTORY")
    raise SystemExit(compare(*map(Path, sys.argv[1:])))
