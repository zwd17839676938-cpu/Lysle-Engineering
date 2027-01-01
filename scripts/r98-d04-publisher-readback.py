"""R98 private evidence consistency check. Use python3 -IB SCRIPT READBACK_ZIP PACKAGE_ROOT.
Adapted from r98-d06-live-readback.py and r98-d04-verify-distributions.py.
Read archived transcripts. Do not perform or claim new signature verification.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys
from zipfile import ZipFile


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def material(path, expected):
    # Same digest, member uniqueness and CRC checks as D04 private staging.
    path = Path(path)
    assert path.stat().st_size <= 5_000_000
    with path.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == expected
        with ZipFile(f) as z:
            assert len(set(z.namelist())) == len(z.namelist())
            assert sum(i.file_size for i in z.infolist()) <= 32_000_000
            assert z.testzip() is None
            files = {p: z.read(p) for p in z.namelist()}
    index = inventory(files.pop("SHA256SUMS"))
    assert index == {p: sha(b) for p, b in files.items()}
    return files


def inventory(raw):
    out = {}
    for line in raw.decode().splitlines():
        digest, name = line.split("  ", 1)
        name = name.removeprefix("./")
        assert re.fullmatch("[a-f0-9]{64}", digest) and name not in out
        assert ".." not in PurePosixPath(name).parts
        out[name] = digest
    return out


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def table(path, digest):
    content = Path(path).read_bytes()
    require(hashlib.sha256(content).hexdigest() == digest, "inventory digest")
    return [line.split("\t") for line in content.decode("ascii").splitlines()]


def checked(path, size, expected):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size == int(size), "file type or size")
    with path.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == expected, "file digest")


def audit(path, root):
    files = material(path, "6ac9648317dce87aa623a56f2e5c190be23a074ffb842884de27e8c9fc55607f")
    return check_records(files, root)


def check_records(files, root):
    assert len(files) == 757
    mapping = json.loads(files["p13/run-mapping.json"])
    assert mapping["input_commit"] == "a2048a950943094df1fcf32db3b912df4b3c1e78"
    assert mapping["verifier_commit"] == "a7d31b36a12c6c437df3e9477971c9e3012b5036"
    repo = Path(__file__).resolve().parents[1] / "manifests"
    pairs = table(repo / "r98-d04-onnx-inspection.tsv",
                  "2705586897ae4a01160191eab9f388bcabb158942d2d373600a4a0f4e6e49aab")
    origins = table(repo / "r98-d04-publisher-repositories.tsv",
                    "78a6c3a3168054cd059acf481b9a4256aaebd71aa9ea4d764f8808fb9644efca")
    assert len(pairs) == len(origins) == 83
    for phase in ("recovery", "fetch-1"):
        assert files["p13/" + phase + ".exit"] == b"0\n"
    logs = {}
    outputs = {}
    for phase, labels in [("install", ("create", "install")), ("verify", ("check", "freeze", "version")),
                          ("controls", ("controls",)), ("observe", ("observe",))]:
        prefix = "p13/verification/" + phase + "-1"
        expected = b"3\n" if phase == "observe" else b"0\n"
        assert files[prefix + ".exit"] == expected
        host = files[prefix + "/host.net"].decode().strip()
        for label in labels:
            stem = prefix + "/" + label
            assert files[stem + ".exit"] == expected
            outputs[label] = files[stem + ".out"]
            lines = files[stem + ".log"].decode().splitlines()
            assert re.fullmatch(r"net:\[[0-9]+\]", lines[0]) and lines[0] != host
            assert re.match(r"uid=[1-9]", lines[1]) and lines[2].startswith("1: lo: ") and "state DOWN" in lines[2]
            assert all(re.fullmatch(r"Cap" + name + r":\s+0+", line) for name, line in
                       zip(("Inh", "Prm", "Eff", "Bnd", "Amb"), lines[3:8], strict=True))
            assert re.fullmatch(r"NoNewPrivs:\s+1", lines[8])
            logs[label] = [json.loads(line) for line in lines[9:] if label in ("controls", "observe")]

    assert outputs["version"].strip() == b"pypi-attestations 0.0.32"
    assert outputs["check"].strip() == b"No broken requirements found."
    pins = (repo / "r98-d04-verifier-requirements.txt").read_bytes()
    assert sha(pins) == "e1dad6a3f7bd2a159cb4dd294ba0561e7936a7d93997cc2bb7272a3246a10d37"
    requirements = dict(line.split(" --hash=sha256:") for line in pins.decode().splitlines())
    installed = json.loads(outputs["install"])["install"]
    assert len(installed) == len(requirements) == len(outputs["freeze"].splitlines()) == 29
    assert set(requirements.values()) == {p["download_info"]["archive_info"]["hashes"]["sha256"]
                                          for p in installed}
    assert all(p["download_info"]["url"].startswith("file:///wheels/") for p in installed)
    changed, wrong = logs["controls"]
    assert changed["exit"] == wrong["exit"] == 1 and changed["file"] == wrong["file"]
    assert changed["case"] == "changed" and "subject does not match distribution digest" in changed["stderr"]
    assert wrong["case"] == "wrong_repository" and "provenance was signed by repository" in wrong["stderr"]
    rows = [json.loads(line) for line in outputs["observe"].splitlines()]
    summary = rows.pop()
    original = {r["file"]: r for r in logs["observe"]}
    assert len(rows) == 166 and len(original) == len(logs["observe"]) == 116
    counts, missing, seen = Counter(), [], set()
    checked_bytes = 0
    for i, ((p, v, w, wz, wh, s, sz, sh), (name, release, kind, publisher, wd, sd)) in enumerate(
            zip(pairs, origins, strict=True)):
        assert (p, v) == (name, release)
        for j, (group, f, size, expected, digest) in enumerate(
                (("wheels", w, wz, wh, wd), ("sdists", s, sz, sh, sd))):
            row = rows[i * 2 + j]
            assert (row["project"], row["version"], row["group"], row["issuer"]) == (p, v, group, kind)
            assert row["authorized"] is False and f not in seen
            seen.add(f)
            checked(root / group / f, size, expected)
            checked_bytes += int(size)
            stem = "p13/integrity/" + f
            raw = files[stem + ".json"]
            assert sha(raw) == digest and files[stem + ".exit"] == b"0\n"
            http, size = files[stem + ".status"].split()
            assert int(size) == len(raw)
            body = json.loads(raw)
            if kind == "none":
                assert http == b"404" and body == {"message": "No provenance available for " + f}
                assert row["exit"] is None and row["proof"] == "absent" and row["verified"] is False
                assert f not in original
                if j == 0:
                    missing.append(p)
            else:
                assert http == b"200" and row["exit"] == 0 and row["proof"] == "present"
                bundle, = body["attestation_bundles"]
                assert bundle["publisher"]["kind"] == kind and len(bundle["attestations"]) == 1
                if kind == "GitHub":
                    assert publisher == bundle["publisher"]["repository"]
                else:
                    assert kind == "Google" and publisher == "-"
                receipt = original[f]
                assert receipt["case"] == "original" and receipt["exit"] == 0 and row["verified"] is True
                assert receipt["stderr"].splitlines()[-1] == "OK: " + f
            counts[kind] += 1
    assert counts == {"Google": 22, "GitHub": 94, "none": 50} and len(missing) == 25
    assert summary == dict(verified=116, missing=50, failures=0, production=False, approval=False)
    assert checked_bytes == 252265380 and set(original) <= seen
    return dict(files=len(seen), bytes=checked_bytes, recorded_outcomes=summary,
                issuer_counts=counts, missing_on_both=missing, observed_exit=3, verifier_wheels=29,
                fresh_signature_run=False, production=False, admission=False)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("use python3 -IB and provide the downloaded ZIP and original distribution root")
    print(json.dumps(audit(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
