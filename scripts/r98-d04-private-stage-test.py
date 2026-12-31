"""Private D04 replay and refusal tests, using disposable copies only.
Run GROUP BASELINE_FOLDER NEW_RESULTS_DIRECTORY ARCHIVE... with read-back ZIPs.
BASELINE_FOLDER holds the first acquisition's files for this group only.
Test origins: manifests/r98-d04-private-stage-origins.json.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import subprocess
import sys

os.umask(0o077)
if not __debug__ or len(sys.argv) < 6 or sys.argv[1] not in ("wheels", "sdists"):
    raise SystemExit("usage: GROUP BASELINE_FOLDER NEW_RESULTS_DIRECTORY ARCHIVE...")
group = sys.argv[1]
originals, base = map(Path, sys.argv[2:4])
base.mkdir(mode=0o700)
command = [sys.executable, "-IB", Path(__file__).with_name("r98-d04-private-stage.py"), group]
paths = list(map(Path, sys.argv[4:]))
assert len(paths) == (6 if group == "wheels" else 8)
with TemporaryDirectory(dir=base) as tmp:
    tmp = Path(tmp)
    out = tmp / group

    def check(label, args, expected):
        result = subprocess.run([*command, out, *args], capture_output=True, timeout=90)
        (base / (group + "-" + label + ".log")).write_bytes(result.stderr)
        (base / (group + "-" + label + ".out")).write_bytes(result.stdout)
        (base / (group + "-" + label + ".exit")).write_text(str(result.returncode)+"\n")
        if expected:
            assert result.returncode == 1 and result.stderr.decode().splitlines()[-1] == "ValueError: "+expected
            if label != "occupied":
                assert not out.exists()
        else:
            assert result.returncode == 0, result.stderr[-300:]
            data=json.loads(result.stdout)
            assert data["packages"]==83 and not data["installed"] and not data["runtime_admission"]
        print(group, label, result.returncode, flush=True)

    check("missing", paths[1:], "exact archive set")
    check("duplicate", paths + [paths[1]], "exact archive set")
    # Last archive is read after all direct and split package groups.
    bad = tmp / paths[-1].name
    blob = bytearray(paths[-1].read_bytes())
    blob[-1] ^= 1
    bad.write_bytes(blob)
    check("changed", [*paths[:-1], bad], "archive hash")
    part = tmp / paths[1].name
    part.write_bytes(paths[1].read_bytes()[:-1])
    check("short", [paths[0],part,*paths[2:]], "archive size")
    check("replay", list(reversed(paths)), None)
    verify = subprocess.run(["sha256sum","--strict","-c","SHA256SUMS"], cwd=out,
                             check=True, capture_output=True)
    (base / (group + "-native.txt")).write_bytes(verify.stdout)
    assert len(verify.stdout.splitlines()) == 83
    before = (out / "SHA256SUMS").read_bytes()
    check("occupied", paths, "destination must not exist")
    assert (out / "SHA256SUMS").read_bytes() == before
    items = sorted(f.name for f in out.iterdir() if f.name != "SHA256SUMS")
    assert len(items) == 83 and all((out / item).stat().st_mode & 0o777 == 0o400 for item in items)
    for item in items:
        subprocess.run(["cmp","--",out / item, originals / item],check=True)
    print("native cmp", group, len(items), "files", flush=True)
    if group == "wheels":
        lock = Path(__file__).resolve().parents[1] / "manifests/r98-d04-onnx-inspection.tsv"
        requirements = base / "requirements.txt"
        with requirements.open("x") as f:
            for line in lock.read_text().splitlines():
                row = line.split("\t")
                print(f"{row[0]}=={row[1]} --hash=sha256:{row[4]}", file=f)
        report = base / "resolution.json"
        r = subprocess.run(
            [sys.executable, "-IB", "-m", "pip", "--isolated", "--disable-pip-version-check",
             "install", "--dry-run", "--no-cache-dir", "--ignore-installed", "--no-index",
             "--only-binary=:all:", "--find-links", out, "--require-hashes", "--report", report,
             "-r", requirements], capture_output=True, timeout=50)
        (base / "offline-dry.stdout").write_bytes(r.stdout)
        (base / "offline-dry.stderr").write_bytes(r.stderr)
        assert r.returncode == 0, r.stderr[-220:]
        records = json.loads(report.read_bytes())["install"]
        assert len(records) == 83
        expected = {row[4] for row in (line.split("\t") for line in lock.read_text().splitlines())}
        assert {x["download_info"]["archive_info"]["hashes"]["sha256"] for x in records} == expected
        assert all(x["download_info"]["url"].startswith(out.resolve().as_uri() + "/")
                   for x in records)
        print("local pip resolution", len(records), "locked wheels")
