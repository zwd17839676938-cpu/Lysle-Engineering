"""Reconcile D04's pinned distribution, CI output and private cache transcripts.
Read content only. Never import, load or repackage either wheel.
"""
import base64
import hashlib
import io
import json
from pathlib import Path
import re
import runpy
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
READER = runpy.run_path(str(HERE / "r98-d04-publisher-readback.py"))
BUILD = runpy.run_path(str(HERE / "r98-d04-picklescan-product.py"))
REPLAY = runpy.run_path(str(HERE / "r98-d04-replay-build-archives.py"))
SOURCE = BUILD["SOURCE"]
EXPECTED = runpy.run_path(str(HERE / "r98-d04-restore-python316.py"))["EXPECTED"]
sha = READER["sha"]
WHEEL = BUILD["WHEEL"]
RECORD = BUILD["STEM"] + "RECORD"
SBOM = BUILD["STEM"] + "sboms/modelaudit-picklescan-rust.cyclonedx.json"
NATIVE = BUILD["NATIVE"]
SRC_HASH = "f425a5e61da0e5fcdd625c2cf14f745c64fb3e6ece2c39b6c4b57bb35561423b"
BUILD_HASH = "94832c5bd6efe160902cc79745b2d8d9b0a9953949def37e700dccb2279445a7"
BUILD_COMMIT = "5c4fc25b13f7fd0dc900d75dba135801e6d562c6"
IMAGE = "quay.io/pypa/manylinux_2_28_x86_64@sha256:a68affc83eb85ea2d53c3ae9a72166148da53633b0a0e78b09b4ada08d958f5e"


def read_zip(path, size, digest, count, checksums=True):
    READER["checked"](path, size, digest)
    with ZipFile(path) as z:
        assert len(z.namelist()) == len(set(z.namelist())) == count
        assert sum(m.file_size for m in z.infolist()) < 32_000_000
        assert z.testzip() is None
        data = {name: z.read(name) for name in z.namelist()}
    if checksums:
        assert READER["inventory"](data.pop("SHA256SUMS")) == {k: sha(v) for k, v in data.items()}
    return data


def isolation(lines, offset):
    assert re.match(r"uid=[1-9]", lines[0])
    assert [line.split(":")[0] for line in lines[offset:offset + 5]] == [
        "CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb"]
    assert all(re.fullmatch(r"Cap\w+:\s+0+", s) for s in lines[offset:offset + 5])
    assert re.fullmatch(r"NoNewPrivs:\s+1", lines[offset + 5])


def check_build(src, built, logs):
    assert src["commit.txt"].strip() == b"6e493604c9359e2f4a6e909b1a92f29fbb407dd1"
    assert src["check.exit"] == src["cargo-fetch.exit"] == b"0\n"
    assert sha(src["LICENSE"]) == "883be3f9d75f3b746d26eae419c112faf79cd17f7ca3bd5c446fd32939ee973c"
    assert src["crate-check.json"] == built["crate-check.json"]
    assert built["commit.txt"].strip().decode() == BUILD_COMMIT
    assert built["input.sha256"].decode().strip() == SRC_HASH + "  -"
    assert all(built[p + ".exit"] == b"0\n" for p in ("prepare", "compile", "build", "product"))
    assert set(built["inputs.log"].decode().splitlines()) == {"./" + k + ": OK" for k in src}
    assert built["image.txt"].decode().strip() == IMAGE and json.loads(built["repo-digests.json"]) == [IMAGE]
    assert sha(built[BUILD["MATURIN"]]) == "804add817bf3b8a3760324ace2e2c39c345f7a99b3ace1296aeed1abc3a1d8c4"
    raw = built["build.log"].decode()
    lines = raw.splitlines()
    isolation(lines, 1)
    assert [s.split(":")[0].strip() for s in lines[9:] if s.strip().startswith("lo:")] == ["lo"]
    assert lines[9].split() == ["lo:"] + ["0"] * 16 and lines[10].startswith("rustc ")
    assert built["runner-rustc.txt"].decode() in raw
    assert "commit-hash: 20ddd01716a87c0fcf06ae4752d85a4abc15bcdf" in raw
    assert "commit-hash: 3acc79c0c841844675bc53a605922dbfc441e750" in raw
    assert "maturin===1.13.3" in raw and "maturin 1.16.0" in raw
    assert "Finished frozen public wheel" in built["compile.log"].decode()
    log = logs["actions-job-164756802033.log"]
    assert len(log) == 25115 and sha(log) == "3826d71db6226d200e1786aa62cce73c4a37625b3400e11cf29a2e30f33ee69a"
    for marker in (BUILD_COMMIT, BUILD_HASH, "Artifact ID 18427875720", "11742156 bytes"):
        assert marker.encode() in log


def check_caches(archive, published):
    prefix = "rust-replay/wheel-verify/"
    files = {k.removeprefix(prefix): v for k, v in archive.items() if k.startswith(prefix)}
    attempts = [
        ("pass-1", "33dbbf111ebfca9f197a638f6322ed5a6c994cc6", 3),
        ("pass-2", "eb1146ce432d467fd99d55926f5315536c66a75f", 3),
        ("matrix-1", "729d0835867d0ca1c9e61671af8c3c6419487654", 0),
    ]
    for tag, commit, rc in attempts:
        assert files[tag + ".commit"].decode().strip() == commit and int(files[tag + ".exit"]) == rc
    assert files["pass-2/restored.json"] == files["matrix-1/restored.json"]
    tool = json.loads(files["pass-2/restored.json"])
    assert tool["archive_members"] == 4634 and tool["selected"] == len(tool["hashes"]) == 813
    assert all(tool["hashes"][k] == v for k, v in EXPECTED.items())
    names = {k for k in published if k.endswith(".pyc")}
    assert len(names) == 6
    missing = {"api", "call_graph"}
    trials = [("pass-1", "bytecode", missing), ("pass-2", "bytecode", missing),
              ("matrix-1", "dis", {"api"}), ("matrix-1", "pickletools", {"call_graph"}),
              ("matrix-1", "both", set())]
    results = []
    for tag, label, different in trials:
        stem = tag + "/" + label
        rc = int(files[stem + ".exit"])
        assert rc == (3 if different else 0)
        log = files[stem + ".log"].decode().splitlines()
        assert log[0] != files[tag + "/host.net"].decode().strip()
        assert len(log) == 9 and log[2].startswith("1: lo: ") and "state DOWN" in log[2]
        isolation(log[1:], 2)
        rows = [json.loads(s) for s in files[stem + ".out"].splitlines()]
        last = rows.pop()
        assert len(rows) == 6 and {r["file"] for r in rows} == names
        assert last["compiler"] == ("3.12.14" if tag == "pass-1" else "3.12.16")
        assert last["total"] == 6 and last["controls"] == 12 and last["byte_equal"] == 6 - len(different)
        assert last["cache_bytes"] == sum(len(published[n]) for n in names) == 801482
        assert last["source_execution"] is False and last["acceptance"] is False
        if label != "bytecode":
            assert last["context"] == label
        for row in rows:
            key = row["file"]
            mod = Path(key).name.split(".")[0]
            assert row["source"] == sha(published["modelaudit_picklescan/" + mod + ".py"])
            assert row["published"] == sha(published[key]) and row["length"] == len(published[key])
            assert row["wrong_time_refused"] and row["wrong_name_refused"]
            assert row["equal"] == row["payload_equal"] == (row["published"] == row["compiled"]) == (mod not in different)
        results.append(dict(tag=tag, process=label, exit=rc, **last))
    return results


def compare_sbom(left, right):
    a, b = map(json.loads, (left, right))
    fields = [(a.pop("serialNumber"), b.pop("serialNumber")),
              (a["metadata"].pop("timestamp"), b["metadata"].pop("timestamp"))]
    assert a == b, "SBOM content changed"
    # Compare the exact bytes outside the two recorded values, including whitespace.
    parts = [[raw] for raw in (left, right)]
    for field, (x, y) in enumerate(fields):
        pattern = (r"urn:uuid:[0-9a-f-]{36}", r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{9}Z")[field]
        assert x != y and re.fullmatch(pattern, x) and re.fullmatch(pattern, y)
        for index, value in enumerate((x, y)):
            tail = parts[index].pop()
            assert tail.count(value.encode()) == 1
            parts[index].extend(tail.split(value.encode()))
    assert parts[0] == parts[1], "SBOM encoding changed"
    return dict(serialNumber=fields[0], timestamp=fields[1])


def check_record(contents):
    lines = []
    for name, raw in contents.items():
        if name != RECORD:
            h = base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).decode().rstrip("=")
            lines.append(f"{name},sha256={h},{len(raw)}\n")
    assert contents[RECORD] == ("".join(lines) + RECORD + ",,\n").encode(), "RECORD differs"


def compare_members(old, new):
    caches = {k for k in old if k.endswith(".pyc")}
    assert len(old) == 18 and len(caches) == 6
    assert list(new) == [k for k in old if k not in caches], "wheel member set or order changed"
    changed = [k for k in new if old[k] != new[k]]
    assert changed == [SBOM, RECORD], "unexpected common member difference"
    assert old[NATIVE] == new[NATIVE] and sha(old[NATIVE]) == BUILD["LIBRARY"]
    fields = compare_sbom(old[SBOM], new[SBOM])
    check_record(old)
    check_record(new)
    return dict(exact_common=len(new) - len(changed), changed_common=changed,
                published_only=sorted(caches), sbom_field_values_published_then_rebuilt=fields)


def controls(old, new, records):
    refused = []

    def reject(label, fn, *args):
        try:
            fn(*args)
        except AssertionError:
            refused.append(label)
        else:
            raise RuntimeError(label + " was accepted")

    reject("native byte changed", compare_members, old, {**new, NATIVE: new[NATIVE][:-1] + b"x"})
    reject("extra file", compare_members, old, {**new, "extra": b""})
    reject("removed source", compare_members, old, {k: v for k, v in new.items() if not k.endswith("api.py")})
    reject("changed SBOM component", compare_sbom, old[SBOM], new[SBOM].replace(b'"pyo3"', b'"other"', 1))
    reject("changed SBOM format", compare_sbom, old[SBOM], new[SBOM] + b" ")
    reject("changed RECORD", compare_members, old, {**new, RECORD: new[RECORD][:-1]})
    key = "rust-replay/wheel-verify/matrix-1/both.out"
    reject("cache digest mismatch", check_caches, {**records, key: records[key].replace(
        b'"compiled": "', b'"compiled": "0', 1)}, old)
    key = "rust-replay/wheel-verify/matrix-1/dis.exit"
    reject("suppressed partial result", check_caches, {**records, key: b"0\n"}, old)
    return refused


def run(mode, source, publisher, build, log, cache):
    src = read_zip(source, 14585076, SRC_HASH, 73)
    original = read_zip(publisher, 1628866, "30dde75de89daba36906c5f754e00d57f1d410a28c0770d438b7b92b06319b7c", 2, False)
    built = read_zip(build, 11742156, BUILD_HASH, 25)
    logs = read_zip(log, 6208, "2a5cd2e2ce1023bfd1ad8346cc2077ad6529db2857191b5d2b5b5d60942e0cc4", 2)
    records = read_zip(cache, 749642, "1f1454fd3fa7930bc720dce9d6c62197cec94c0ecb8ae18107baeeec4ad52fb5", 100)
    check_build(src, built, logs)
    for name, data in original.items():
        assert REPLAY["inventory"]()[name] == (len(data), sha(data))
    assert sha(built[WHEEL]) == "abed78d120990fc8fe8d6a9fd1678599252a052e1179a89e753e7aed0a39a59b"
    reports, contents, chunks = [], [], []
    with TemporaryDirectory() as tmp:
        project = Path(tmp) / "project"
        for name, _, _, _ in SOURCE["inputs"]()[0]:
            path = project / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as f:
                f.write(src["project/" + name])
        for label, raw in [("published", original[WHEEL]), ("rebuilt", built[WHEEL])]:
            wheel = Path(tmp) / label / WHEEL
            wheel.parent.mkdir()
            wheel.write_bytes(raw)
            native = wheel.parent / "native.so"
            report = BUILD["product"](project, wheel, native)
            assert report["native_equal"] and native.read_bytes() == built["native-result.so"]
            reports.append(report)
            with ZipFile(io.BytesIO(raw)) as z:
                contents.append({k: z.read(k) for k in z.namelist()})
                # Compare local ZIP headers and compressed streams together, without central offsets.
                offsets = [m.header_offset for m in z.infolist()] + [z.start_dir]
                assert offsets[0] == 0 and offsets == sorted(set(offsets))
                chunks.append({k: raw[a:b] for k, a, b in zip(z.namelist(), offsets[:-1], offsets[1:], strict=True)})
    assert reports[1] == json.loads(built["product.json"])
    old, new = contents
    data = compare_members(old, new)
    trials = check_caches(records, old)
    assert [k for k in new if chunks[0][k] != chunks[1][k]] == [SBOM, RECORD]
    refused = controls(old, new, records)
    equal = original[WHEEL] == built[WHEEL]
    result = dict(published=reports[0], rebuilt=reports[1], caches=trials, comparison=data,
                  common_local_zip_entries_equal=10, controls_refused=refused, whole_wheel_equal=equal,
                  wheels_executed=False, approved=False, admission=False, production=False)
    print(json.dumps(result, sort_keys=True, indent=2))
    return 3 if mode == "exact" and not equal else 0


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 7 or sys.argv[1] not in {"members", "exact"}:
        raise SystemExit("python3 -IB SCRIPT members|exact SOURCE_ZIP PUBLISHER_ZIP BUILD_ZIP LOG_ZIP CACHE_ZIP")
    raise SystemExit(run(sys.argv[1], *map(Path, sys.argv[2:])))
