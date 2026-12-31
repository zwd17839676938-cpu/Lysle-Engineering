"""Private transfer tests. Arguments: INDEX CHECKPOINT NEW_WORK_DIRECTORY VOLUME...
Only a successful, verified restoration remains in the private work directory.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


if not __debug__ or len(sys.argv) != 32:
    raise SystemExit("INDEX CHECKPOINT NEW_WORK_DIRECTORY VOLUME...")
os.umask(0o077)
index, checkpoint, base = map(Path, sys.argv[1:4])
volumes = sorted(map(Path, sys.argv[4:]))
command = [sys.executable, "-IB", Path(__file__).with_name("r98-d01-private-volume-stage.py")]
base.mkdir(mode=0o700)
out = base / "verified"
evidence = base / "results"
evidence.mkdir(mode=0o700)


def check(label, args, expected, *, manifest=index, proof=checkpoint):
    items = set(base.iterdir())
    proc = subprocess.run([*command, manifest, proof, out, *args], capture_output=True, timeout=75)
    (evidence / (label + ".stdout")).write_bytes(proc.stdout)
    (evidence / (label + ".stderr")).write_bytes(proc.stderr)
    (evidence / (label + ".exit")).write_text(str(proc.returncode) + "\n")
    print(label, proc.returncode, flush=True)
    if expected:
        assert proc.returncode == 1 and proc.stderr.decode().splitlines()[-1] == "ValueError: " + expected
        assert not proc.stdout and set(base.iterdir()) == items
        assert not out.exists() or label == "occupied"
    else:
        assert proc.returncode == 0, proc.stderr[-240:]
        result = json.loads(proc.stdout)
        assert result["historical_files_verified"] == result["volumes"] == 28
        assert result["crc_verified"] and not result["runtime_admission"] and not result["formal_repair"]
        assert set(base.iterdir()) == items | {out}


with TemporaryDirectory(dir=base) as tmp:
    tmp = Path(tmp)
    check("missing", volumes[:-1], "exact volume set")
    check("duplicate", volumes[:-1] + [volumes[0]], "exact volume set")
    bad_index = tmp / "changed"
    body = bytearray(index.read_bytes())
    body[-1] ^= 1
    bad_index.write_bytes(body)
    check("index", volumes, "index digest", manifest=bad_index)
    link = tmp / volumes[0].name
    link.symlink_to(volumes[0].resolve())
    check("symlink", [link, *volumes[1:]], "volume type")
    first = tmp / volumes[1].name
    first.write_bytes(volumes[1].read_bytes()[:-1])
    check("short", [volumes[0], first, *volumes[2:]], "volume size")
    last = tmp / volumes[-1].name
    body = bytearray(volumes[-1].read_bytes())
    body[-1] ^= 1
    last.write_bytes(body)
    check("late-change", [*volumes[:-1], last], "volume digest")
    check("checkpoint", volumes, "archive size", proof=index)
    out.mkdir()
    (out / "untouched").write_bytes(b"occupied")
    check("occupied", volumes, "occupied destination")
    assert list(out.iterdir()) == [out / "untouched"] and (out / "untouched").read_bytes() == b"occupied"
    (out / "untouched").unlink()
    out.rmdir()
    check("reversed", list(reversed(volumes)), None)

expected = {}
for line in (out / "SHA256SUMS").read_text().splitlines():
    h, p = line.split("  ./", 1)
    assert p not in expected
    expected[p] = h
actual = {}
for f in sorted(out.rglob("*")):
    if not f.is_file() or f == out / "SHA256SUMS":
        continue
    assert not f.is_symlink() and f.stat().st_mode & 0o777 == 0o400
    with f.open("rb") as stream:
        actual[f.relative_to(out).as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
assert len(actual) == 28 and actual == expected
print("independent payload checks", len(actual))
