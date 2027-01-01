"""Private tests. Use a new root, the original stable and security package
directories, and the eight independently fetched ZIP files. Never install them.
Adapted from r98-d04-private-stage-test.py. Run under python3 -IB.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def main(root, stable, security, *paths):
    if not __debug__ or len(paths) != 8:
        raise SystemExit("eight readback ZIPs and enabled checks required")
    os.umask(0o077)
    base = root / "evidence"
    dest = root / "replay"
    base.mkdir(mode=0o700)
    command = [sys.executable, "-IB", Path(__file__).with_name("r98-d04-offline-tool-store.py"),
               "stage", dest]

    def check(label, args, expected):
        result = subprocess.run([*command, *args], capture_output=True, timeout=60)
        (base / (label + ".log")).write_bytes(result.stderr)
        (base / (label + ".out")).write_bytes(result.stdout)
        (base / (label + ".exit")).write_text(str(result.returncode) + "\n")
        if expected:
            assert result.returncode == 1, label
            assert result.stderr.decode().splitlines()[-1] == "ValueError: " + expected, label
            if label != "occupied":
                assert not dest.exists() and not dest.is_symlink()
        else:
            assert result.returncode == 0, result.stderr[-300:]
            data = json.loads(result.stdout)
            assert data["files"] == 81 and data["bytes"] == 124046420
            assert data["archives"] == 8 and data["installed"] is False
        print(label, result.returncode, flush=True)

    part = next(p for p in paths if p.name.endswith("-part2.zip"))
    last = next(p for p in paths if p.name.endswith("-06.zip"))
    check("missing", [p for p in paths if p != part], "exact archive set")
    check("duplicate", [*paths, part], "exact archive set")
    with TemporaryDirectory(dir=root) as tmp:
        tmp = Path(tmp)
        changed = tmp / last.name
        blob = bytearray(last.read_bytes())
        blob[-1] ^= 1
        changed.write_bytes(blob)
        check("changed", [changed if p == last else p for p in paths], "archive hash")
        short = tmp / part.name
        short.write_bytes(part.read_bytes()[:-1])
        check("short", [short if p == part else p for p in paths], "archive size")
        original = next(p for p in paths if p not in (last, part))
        link = tmp / original.name
        link.symlink_to(original.resolve())
        check("link", [link if p.name == link.name else p for p in paths], "archive type")

    check("reverse", list(reversed(paths)), None)
    before = (dest / "SHA256SUMS").read_bytes()
    check("occupied", paths, "destination must not exist")
    assert (dest / "SHA256SUMS").read_bytes() == before
    native = subprocess.run(["sha256sum", "--strict", "-c", "SHA256SUMS"], cwd=dest,
                            check=True, capture_output=True)
    (base / "native.txt").write_bytes(native.stdout)
    assert len(native.stdout.splitlines()) == 81
    for name, originals, count in (("stable", stable, 75), ("security", security, 6)):
        restored = sorted((dest / name).iterdir())
        assert len(restored) == count
        assert {p.name for p in restored} == {p.name for p in originals.iterdir()}
        for p in restored:
            assert not p.is_symlink() and p.is_file() and p.stat().st_mode & 0o777 == 0o400
            subprocess.run(["cmp", "--", p, originals / p.name], check=True)
        print("native cmp", name, count, flush=True)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
