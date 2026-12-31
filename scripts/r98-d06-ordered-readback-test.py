"""Test the ordered verifier against in-memory controls after an intact replay.

Use the four ORIGINAL NEW SHA256 COMMIT arguments of r98-d06-live-readback.py.
Archive files are only read by the original verifier. No modified copy is saved.
"""
from pathlib import Path
from runpy import run_path
import sys

if not __debug__ or len(sys.argv) != 5:
    raise SystemExit("usage: python3 -IB r98-d06-ordered-readback-test.py ORIGINAL NEW SHA256 COMMIT")
sys.argv.append("--ordered")
result = run_path(str(Path(__file__).with_name("r98-d06-live-readback.py")))
observe = result["ordered_observations"]
baseline = observe()


def reject(label, record, key, new):
    old = record[key]
    assert new != old
    try:
        record[key] = new
        try:
            observe()
        except AssertionError:
            print(label, "rejected")
        else:
            raise AssertionError("accepted " + label)
    finally:
        record[key] = old
    assert observe() == baseline


# A stop must precede the native pre-move message, including at equal timestamps.
started = next(r for r in result["journal"]("publish.service") if r["msg"].startswith("publication-ready "))
reject("overlapping-stop", result["term"][0], "t", started["t"])
reject("wrong-output-uid", result["events"][0], "uid", result["reviews"][0]["uid"])
reject("reused-invocation", result["term"][-1], "invocation", result["term"][-2]["invocation"])
reject("wrong-handler", result["stops"][0], "unit", "other.service")
print("original observations preserved")
