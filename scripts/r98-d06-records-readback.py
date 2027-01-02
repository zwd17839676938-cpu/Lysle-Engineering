"""Replay the fixed R30 records comparison and D06 systemd marker journals.
Use the two original public Actions ZIPs, training records first. No application
launch or approval. Adapted from r98-d06-live-readback.py.
"""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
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


def verify_signature(payload, signature, good=True):
    with tempfile.TemporaryDirectory() as d:
        for name, blob in {"key": files["fixture/fixture-public.pem"], "input": payload, "sig": signature}.items():
            Path(d, name).write_bytes(blob)
        result = subprocess.run(
            ["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", "key",
             "-rawin", "-in", "input", "-sigfile", "sig"], cwd=d,
            timeout=10, capture_output=True
        )
        if good:
            assert result.returncode == 0 and result.stdout.strip() == b"Signature Verified Successfully"
        else:
            assert result.returncode == 1 and result.stdout.strip() == b"Signature Verification Failure"


def observation(label, role):
    unit = f"r98-d06-record-{role}@{label}.service"
    entries = [json.loads(line) for line in files[f"journal/{unit}.jsonl"].splitlines()]
    state = dict(row.split("=", 1) for row in files[f"journal/{unit}.state"].decode().splitlines())
    assert state["MainPID"] == "0"
    start = int(state["ExecMainStartTimestampMonotonic"])
    end = int(state["ExecMainExitTimestampMonotonic"])
    messages = [e for e in entries if e["unit"] == unit]
    if role == "marker" and label != "control":
        assert not messages and not state["InvocationID"] and start == end == 0
        assert state["ActiveState"] == "inactive"
        assert any(e["uid"] == "0" and e["msg"].startswith("Dependency failed for " + unit)
                   for e in entries)
        return []
    token = state["InvocationID"]
    assert re.fullmatch("[a-f0-9]{32}", token) and token not in seen
    seen.add(token)
    assert 0 < start <= end
    assert messages and all(e["invocation"] == token and e["uid"] == uids[role] for e in messages)
    assert state["ExecMainStatus"] == ("0" if label == "control" else "1")
    if role == "review":
        assert state["Result"] == ("success" if label == "control" else "exit-code")
        if label == "control":
            times["review_exit"] = end
    else:
        times["marker_start"] = start
    return [e["msg"] for e in messages]


def replay(label):
    prefix = f"fixture/cases/{label}/"
    manifest = files[prefix + "files.sha256"]
    verify_signature(manifest, files[prefix + "files.sig"], label != "signature")
    original = inventory(manifest)
    assert set(original) == {"comparison.json", "receipt.json", "label.txt"}
    diff = [k for k, h in original.items() if sha(files[prefix + k]) != h]
    assert diff == (["comparison.json"] if label == "changed" else [])
    expected = "control" if label == "replay" else label
    assert files[prefix + "label.txt"] == (expected + "\n").encode()
    if label == "observed":
        assert files[prefix + "comparison.json"] == training["comparison.json"]
        assert sha(files[prefix + "receipt.json"]) == "06667668473d967f665fad4af3e2f1144db797780a2bcc38163427d68c301522"
        comparison = json.loads(training["comparison.json"])
        assert comparison["gap"] == 2448839 and comparison["different_step_counts"] is True
        assert comparison["verified_dataset_rights"] is False
    trace = observation(label, "review")
    events = observation(label, "marker")
    assert trace == files[label + ".review"].decode().splitlines()
    assert trace[0] == f"review {label} {uids['review']}"
    assert bool(events) == (label == "control")
    if label == "control":
        assert events == ["diagnostic-marker control"]
        assert times["review_exit"] <= times["marker_start"]
        assert trace[-2:] == ["true", "diagnostic-fields-consistent"]
    elif label == "signature":
        assert trace[-1] == "Signature Verification Failure"
    elif label == "changed":
        assert "comparison.json: FAILED" in trace and "files-verified" not in trace
    elif label == "replay":
        assert trace[-1] == "files-verified"
    else:
        assert trace[-2:] == ["instance-verified", "false"]
    return [label, 0 if events else 1, 0 if events else 1, len(events)]


if not __debug__ or len(sys.argv) != 3:
    raise SystemExit("python3 -IB SCRIPT TRAINING_ZIP D06_ZIP")
training = material(sys.argv[1], "b9a554d3949d03fa4ef7a233e03cc7b30a16f8c854251e3f2572f06c1956c18a")
files = material(sys.argv[2], "a0b2837964708941c73fd988cb84c2c103b5347bc0604de0446015f1cf967fd5")
assert files["commit"].strip() == b"983b011aab9a5721a2cd7375b92db7e52be43da0"
assert training["commit"].strip() == b"b990fc3eb72dad72da779cbc6569ac849efd5d92"
assert files["cleanup.txt"].strip() == b"disposable units stopped and removed"
uids = {}
for role, user in (("review", "r98d06review"), ("marker", "r98d06fixture")):
    match, = re.findall(r"uid=(\d+)\(" + user + r"\)", files["identities.txt"].decode())
    assert match not in {"0", "65534"}
    uids[role] = match
assert len(set(uids.values())) == 2
labels = "control observed gap steps rights absent mistyped unbound multidoc changed signature replay".split()
seen, times = set(), {}
results = [replay(label) for label in labels]
assert len(seen) == 13
assert files["verdict.tsv"].decode() == "".join("\t".join(map(str, row)) + "\n" for row in results)
print(json.dumps(dict(cases=results, uids=uids, distinct_invocations=len(seen),
                      positive_timing_us=times, production_admission=False), sort_keys=True))
