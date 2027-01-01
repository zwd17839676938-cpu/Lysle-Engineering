"""Read back three unchanged upstream GitHub ZIPs and one private evidence archive.
Use D04's lock, ZIP reader and offline Sigstore runner. No network or imports
from the recovered distributions. Output goes exclusively to fresh directories.
"""
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
reader = runpy.run_path(str(ROOT / "scripts/r98-d04-publisher-readback.py"))
sha = reader["sha"]
table = reader["table"]
material = reader["material"]


def inventory():
    rows = table(ROOT / "manifests/r98-d04-public-bundle-subjects.tsv",
                 "a7cd2a985d8a3bc4b46d217e5000de7cb8dcbe9227771ab5d022d2f727d4ef87")
    assert len(rows) == 4 and len({r[1] for r in rows}) == 4
    return {name: (int(size), digest) for _, name, size, digest in rows}


def read_upstream(paths, inputs, root):
    archives = [
        (16814858424, 1628866, "30dde75de89daba36906c5f754e00d57f1d410a28c0770d438b7b92b06319b7c", 2),
        (14528626984, 522885, "b3d0c7b8281cf46a4648e9ad96a1f99a9fa68f1d7017978a7a294d03f30434c0", 1),
        (14529502164, 2259257, "bab4e8983cd1be8e34e1deee3ad6a2ac1335233a642fe43e005cd315c32764a8", 1),
    ]
    recovered = {}
    for path, (asset, size, digest, count) in zip(paths, archives, strict=True):
        assert not path.is_symlink() and path.is_file() and path.stat().st_size == size
        with path.open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == digest
            with ZipFile(f) as z:
                assert len(z.namelist()) == len(set(z.namelist())) == count
                assert all(n in inputs and n not in recovered for n in z.namelist())
                assert all(item.file_size == inputs[item.filename][0] for item in z.infolist())
                assert z.testzip() is None
                for name in z.namelist():
                    data = z.read(name)
                    assert (len(data), sha(data)) == inputs[name]
                    base = root / ("wheels" if name.endswith(".whl") else "sdists")
                    with (base / name).open("xb") as out:
                        out.write(data)
                    recovered[name] = asset
    assert set(recovered) == set(inputs)
    return recovered


def check_lookup(raw):
    rows = [json.loads(x) for x in raw.splitlines()]
    summary = rows.pop()
    assert rows[0]["result"] == "listed_unverified" and rows[0]["records_seen"] == 4
    assert rows[1]["result"] == "empty" and rows[1]["records_seen"] == 0
    assert all(row["http"] == 200 and row["exit"] == 0 for row in rows[:2])
    queries = [r for r in rows[2:] if r["file"] is not None]
    public = [r for r in rows[2:] if r["file"] is None]
    assert len(public) == len({r["repo"] for r in public}) == 25
    assert all(r["http"] == 200 and r["result"] == "public" and r["exit"] == 0 for r in public)
    lock = table(ROOT / "manifests/r98-d04-onnx-inspection.tsv",
                 "2705586897ae4a01160191eab9f388bcabb158942d2d373600a4a0f4e6e49aab")
    scopes = table(ROOT / "manifests/r98-d04-publication-scopes.tsv",
                   "c09f7605ccfae10127d4f5aa99437fdb3ac382fc4f020f325de9f5413a3a9d55")
    pairs = {(p, v): [(w, wh), (s, sh)] for p, v, w, _, wh, s, _, sh in lock}
    expected = {(repo, name, h) for p, v, repos, _, _ in scopes
                for repo in repos.split(",") for name, h in pairs[p, v]}
    assert len(queries) == 52 and len({r["sha256"] for r in queries}) == 50
    assert expected == {(r["repo"], r["file"], r["sha256"]) for r in queries}
    listed = [r for r in queries if r["result"] == "listed_unverified"]
    unknown = [r for r in queries if r["result"] == "not_found_unresolved"]
    assert len(listed) == 2 and len(unknown) == 50
    assert all(r["repo"] == "pydantic/pydantic" and r["http"] == 200 and r["exit"] == 0 and
               r["records_seen"] == 1 for r in listed)
    assert all(r["http"] == 404 and r["exit"] == 1 for r in unknown)
    assert summary["admission"] is False and summary["signatures_verified"] == 0
    return len({r["sha256"] for r in unknown} - {r["sha256"] for r in listed})


def read_records(archive, inputs, root):
    files = material(archive, "416fbdc1f03d91cc76258f84425ae1a78f72db54f0faac47024a4d4f7d92c453")
    assert len(files) == 175
    prefix = "missing-proof-check/observations/"
    assert files[prefix + "exit"] == b"3\n"
    assert check_lookup(files[prefix + "observations.jsonl"]) == 48
    prefix = "d04-public-bundles/"
    for label, rc in [("get-1/exit", 1), ("get-2/exit", 0), ("verify-1.exit", 0),
                      ("verify-1/bundles.exit", 0)]:
        assert int(files[prefix + label]) == rc
    index = json.loads(files[prefix + "run-index.json"])
    total = 0
    for record in index["upstream"]:
        is_pick = record["repo"] == "promptfoo/modelaudit"
        key = "pick" if is_pick else "pydantic"
        run = json.loads(files[prefix + "upstream/" + key + "-run.json"])
        assert run["head_sha"] == record["commit"] and run["id"] == record["run_id"]
        assert run["conclusion"] == record["conclusion"] and run["run_attempt"] == 1
        jobs = [json.loads(line) for line in files[prefix + "upstream/" + key + "-jobs.jsonl"].splitlines()]
        assert len(jobs) == len({j["job"] for j in jobs}) == (23 if is_pick else 124)
        assert {j["job"] for j in jobs if j["conclusion"] == "failure"} == (
            set() if is_pick else {135576216726})
        directory = "rust-replay/upstream/" if is_pick else prefix + "upstream/"
        for job in record["job_logs"]:
            raw = files[directory + job["name"]]
            assert len(raw) == job["bytes"] and sha(raw) == job["sha256"]
            total += 1
        for original in record["original_archives"]:
            log = files[directory + "job-" + str(original["job_id"]) + ".log"]
            assert str(original["id"]).encode() in log and original["sha256"].encode() in log
            assert str(original["bytes"]).encode() in log
    assert total == 8
    data = prefix + "get-2/data/"
    for name in inputs:
        proof = name + ".0.sigstore.json"
        with (root / "proofs" / proof).open("xb") as f:
            f.write(files[data + proof])
    return files[prefix + "verify-1/bundles.out"]


def main(env, dest, records, *paths):
    assert not env.is_symlink() and env.is_dir()
    dest.mkdir(mode=0o700)
    for p in ("wheels", "sdists", "proofs"):
        (dest / p).mkdir(mode=0o700)
    inputs = inventory()
    recovered = read_upstream(paths, inputs, dest)
    original = read_records(records, inputs, dest)
    with_report = dest / "check"
    cmd = ["bash", "--noprofile", "--norc", "scripts/r98-d04-private-verifier.sh",
           "bundles", env, with_report, dest, dest / "proofs"]
    proc = subprocess.run(cmd, cwd=ROOT, timeout=200, check=True)
    assert proc.returncode == int((with_report / "bundles.exit").read_text()) == 0
    output = (with_report / "bundles.out").read_bytes()
    assert output == original
    result = json.loads(output.splitlines()[-1])
    assert result == dict(subjects=4, distinct_verified_envelopes=3, refusals=15,
                          production=False, admission=False)
    log = (with_report / "bundles.log").read_text().splitlines()
    assert log[0] != (with_report / "host.net").read_text().strip()
    assert re.match(r"uid=[1-9]", log[1]) and log[2].startswith("1: lo: ") and "state DOWN" in log[2]
    assert all(re.fullmatch(r"Cap\w+:\s+0+", x) for x in log[3:8])
    assert re.fullmatch(r"NoNewPrivs:\s+1", log[8])
    print(json.dumps(dict(result, archives=4, assets=recovered, bytes=sum(v[0] for v in inputs.values()),
                          status_404_without_other_result=48, upstream_logs=8, replay_equal=True), sort_keys=True))


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 7:
        raise SystemExit("python3 -IB SCRIPT ENV NEW_PRIVATE_DIR RECEIPTS PICK_ZIP PYD_SOURCE_ZIP PYD_WHEEL_ZIP")
    main(*map(Path, sys.argv[1:]))
