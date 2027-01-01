"""Derive the read-only D04 notice index from two earlier, pinned public jobs.
No dependency install. Emit paths, counts and digests only. This is an input
to the private notice recovery, not license clearance.
"""
import io
import json
from pathlib import Path, PurePosixPath
import runpy
import sys
import tarfile


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
READ = runpy.run_path(str(HERE / "r98-d04-picklescan-readback.py"))
CARGO = READ["SOURCE"]
sha = READ["sha"]
PURL = "8e442c79545ac0c0a1a2cf0cf213312a45826acd6cdc6af223447dd5f708ee5d"
PICK = "883be3f9d75f3b746d26eae419c112faf79cd17f7ca3bd5c446fd32939ee973c"
INVENTORY = "20c18e1a5b8452c0cea177fc3d30fbb88b4be12438c1712be0565ac8825b498d"
OLD = "7cb9c1846ad21c7b65c91ccaacfa75a35e0747950fd7d4470a5c9a66a2e26f95"
LOCK = "2705586897ae4a01160191eab9f388bcabb158942d2d373600a4a0f4e6e49aab"
EXCEPTIONS = {
    "onnx": "a6d25487c184f71a72679f71df00d3e2e78bffd0aa5027d254cc978f629d8ccf",
    "numpy": "8c3433f4b8b93e30a2b54a376ef8d0576a3e1e8d14b14eb288da0a75e0c99627",
    "scipy": "17e7db9ffa4913121fa2df484633a362456a482da736c99db4711a98473770ea",
}


def lock():
    rows = READ["READER"]["table"](ROOT / "manifests/r98-d04-onnx-inspection.tsv", LOCK)
    assert len(rows) == len({r[0] for r in rows}) == 83
    return rows


def inventory(raw):
    assert sha(raw) == INVENTORY
    packages = json.loads(raw)["packages"]
    assert len(packages) == 83
    extra = {}
    wheel_count = source_count = same = 0
    missing = []
    for row, expected in zip(packages, lock(), strict=True):
        project, version, _, _, wh, _, _, sh = expected
        assert (row["project"], row["version"], row["wheel_sha256"], row["sdist_sha256"]) == (
            project, version, wh, sh)
        source = row["source_notices"]
        wheel = row["wheel_notices"]
        if not wheel:
            missing.append(project)
        if not source:
            assert project == "modelaudit_picklescan"
        if project == "packageurl_python":
            assert source == {"mit.LICENSE": PURL}
        source_count += len(source)
        wheel_count += len(wheel)
        for digest in wheel.values():
            if digest in source.values():
                same += 1
            else:
                assert project not in extra
                extra[project] = digest
    assert (source_count, wheel_count, same) == (170, 117, 114)
    assert missing == ["modelaudit_picklescan", "packageurl_python"] and extra == EXCEPTIONS
    assert sha((ROOT / "upstream/r98-d/onnx/NOTICE").read_bytes()) == extra["onnx"]
    return packages, dict(source_names=source_count, wheel_names=wheel_count,
                          wheel_hash_in_source=same, additional_wheel_texts=extra,
                          no_standalone_wheel_notice=missing)


def add(items, key, data, digest):
    path = PurePosixPath(key)
    assert key == path.as_posix() and not path.is_absolute() and ".." not in path.parts
    assert key not in items and data.strip() and sha(data) == digest
    items[key] = data


def cargo_notices(src, items):
    assert sha(src["crate-check.json"]) == "10b06c7cc63f5dc4b343f8e767600b9d102f8af4480e9398078fb2f7d4f94532"
    records = json.loads(src["crate-check.json"])["crates"]
    _, pins = CARGO["inputs"]()
    assert len(records) == len(pins) == 14 and {r["name"] for r in records} == set(pins)
    for row in records:
        name = row["name"]
        version, expected, license_text, url = pins[name]
        assert (row["version"], row["sha256"], row["license"], row["repository"]) == (
            version, expected, license_text, url)
        prefix = name + "-" + version
        data = src["crates/" + prefix + ".crate"]
        assert sha(data) == expected and row["notices"]
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as t:
            members = t.getmembers()
            assert len(members) == len({m.name for m in members}) == row["archive_members"]
            for key, digest in row["notices"].items():
                member = t.getmember(key)
                assert member.isfile() and member.size < 100000 and key.startswith(prefix + "/")
                add(items, "cargo/" + key, t.extractfile(member).read(), digest)
    assert len(items) == 30


def recover(previous, source):
    data = READ["read_zip"](previous, 52250, OLD, 50)
    src = READ["read_zip"](source, 14585076, READ["SRC_HASH"], 73)
    assert data["tested-commit"].strip() == b"3d033a16dcf7f86b7dc6bee041fc664a706a3ec3"
    assert src["commit.txt"].strip() == b"6e493604c9359e2f4a6e909b1a92f29fbb407dd1"
    assert src["check.exit"] == src["cargo-fetch.exit"] == b"0\n"
    packages, baseline = inventory(data["inventory.json"])
    items = {}
    cargo_notices(src, items)
    mit = (ROOT / "upstream/r98-d/packageurl-python/mit.LICENSE").read_bytes()
    add(items, "python/packageurl_python-0.17.6/mit.LICENSE", mit, PURL)
    add(items, "python/modelaudit_picklescan-0.2.1/LICENSE", src["LICENSE"], PICK)
    assert len(items) == 32
    return packages, baseline, items


def controls(raw, items):
    refused = []

    def refuse(label, func, *args):
        try:
            func(*args)
        except AssertionError:
            refused.append(label)
        else:
            raise RuntimeError("accepted " + label)
    key = "python/packageurl_python-0.17.6/mit.LICENSE"
    text = items[key]
    other = items["python/modelaudit_picklescan-0.2.1/LICENSE"]
    refuse("inventory change", inventory, raw[:-1])
    refuse("duplicated destination", add, items.copy(), key, text, PURL)
    refuse("unrelated notice", add, {}, key, other, PURL)
    refuse("empty notice", add, {}, key, b"", sha(b""))
    refuse("truncated notice", add, {}, key, text[:-1], PURL)
    refuse("outside destination", add, {}, "../notice", text, PURL)
    refuse("absolute destination", add, {}, "/notice", text, PURL)
    refuse("noncanonical destination", add, {}, "./notice", text, PURL)
    return refused


def main(previous, source):
    packages, baseline, items = recover(previous, source)
    with READ["ZipFile"](previous) as z:
        refused = controls(z.read("inventory.json"), items)
    files = {k: dict(bytes=len(v), sha256=sha(v)) for k, v in items.items()}
    result = dict(packages=len(packages), prior_name_inventory=baseline,
                  notice_files=files, notice_bytes=sum(len(v) for v in items.values()),
                  exact_sources=[18346534657, 18412594574], refused=refused,
                  clearance=False, installation=False, admission=False)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("python3 -IB SCRIPT INVENTORY_ZIP CARGO_ZIP")
    main(*map(Path, sys.argv[1:]))
