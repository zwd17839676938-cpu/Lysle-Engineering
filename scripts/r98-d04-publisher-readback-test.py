"""Private controls adapted from r98-d06-ordered-readback-test.py and D04 staging.
Never edit or execute the distributions or the original ZIP. Run with python3 -IB.
"""
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


if not __debug__ or len(sys.argv) != 3:
    raise SystemExit("use python3 -IB SCRIPT DOWNLOADED_ZIP PACKAGE_ROOT")
source, root = map(Path, sys.argv[1:])
reader = run_path(str(Path(__file__).with_name("r98-d04-publisher-readback.py")))
expected = "6ac9648317dce87aa623a56f2e5c190be23a074ffb842884de27e8c9fc55607f"
data = reader["material"](source, expected)
check = reader["check_records"]
baseline = check(data, root)
prefix = "p13/verification/observe-1/"


def reject(label, key, updated):
    old = data[key]
    assert updated != old
    try:
        data[key] = updated
        try:
            check(data, root)
        except AssertionError:
            print(label, "rejected")
        else:
            raise AssertionError("accepted " + label)
    finally:
        data[key] = old


reject("false-success", prefix + "observe.exit", b"0\n")
lines = data[prefix + "observe.log"].splitlines(keepends=True)
reject("repeated-proof", prefix + "observe.log", b"".join(lines[:-1] + lines[-2:-1]))
reject("missing-proof-log", prefix + "observe.log", b"".join(lines[:-1]))
rows = data[prefix + "observe.out"].splitlines(keepends=True)
missing = next(i for i, line in enumerate(rows) if json.loads(line).get("proof") == "absent")
rows[missing] = rows[missing].replace(b'"verified": false', b'"verified": true')
reject("false-verification", prefix + "observe.out", b"".join(rows))
proof = next(p for p in data if p.startswith("p13/integrity/") and p.endswith(".json"))
reject("changed-response", proof, data[proof] + b" ")
with TemporaryDirectory() as tmp:
    path = Path(tmp)
    altered = path / "changed.zip"
    altered.write_bytes(source.read_bytes()[:-1])
    try:
        reader["material"](altered, expected)
    except AssertionError:
        print("short-zip rejected")
    else:
        raise AssertionError("accepted short ZIP")
    first = json.loads(lines[9])["file"]
    (path / "wheels").mkdir()
    wheel = bytearray((root / "wheels" / first).read_bytes())
    wheel[-1] ^= 1
    (path / "wheels" / first).write_bytes(wheel)
    try:
        check(data, path)
    except RuntimeError as exc:
        assert str(exc) == "file digest"
        print("changed-wheel rejected")
    else:
        raise AssertionError("accepted changed wheel")
assert check(reader["material"](source, expected), root) == baseline
print("original results preserved")
