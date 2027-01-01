"""D04 compare the six distributed CPython cache files without running package code.
Use CPython's own py_compile API on exact, read-only Git sources. The published
bytecode is only a byte string for equality, never passed to an interpreter.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import py_compile
import struct
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


PROJECT = "/home/runner/work/modelaudit/modelaudit/packages/modelaudit-picklescan/"
TIME = 1797285742  # original public checkout second, 2026-12-14 22:02:22 UTC


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compile_source(data, name, filename, timestamp):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / name
        output = Path(tmp) / "verified.pyc"
        with path.open("xb") as f:
            f.write(data)
        os.utime(path, (timestamp, timestamp))
        py_compile.compile(str(path), cfile=str(output), dfile=filename, doraise=True, optimize=0,
                           invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
        return output.read_bytes()


def main(context):
    # CPython interns the names from its loaded standard library. Loading these
    # two modules before compilation can change constant sharing for frozensets.
    # No pickle data is processed. Neither the package nor a .pyc is imported.
    if context in ("dis", "both"):
        import dis  # noqa: F401
    if context in ("pickletools", "both"):
        import pickletools  # noqa: F401
    assert sys.version_info[:2] == (3, 12) and sys.flags.isolated and sys.flags.dont_write_bytecode
    lock = Path("/pins.tsv").read_bytes()
    assert sha(lock) == "a68b97c200185a336b0fca0c9f904d8efef2505bad5ad29c5569317884400f84"
    rows = [s.split("\t") for s in lock.decode("ascii").splitlines()
            if s.startswith("src/modelaudit_picklescan/") and s.split("\t")[0].endswith(".py")]
    assert len(rows) == 6
    wheel = Path("/upstream.whl")
    assert wheel.stat().st_size == 1078642
    with wheel.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == "9cfae221084f057961887d434513e66feddfbae1270a2d1ad715b35b13c9e906"
    same = size_sum = 0
    seen = set()
    with ZipFile(wheel) as z:
        assert len(z.namelist()) == len(set(z.namelist())) == 18 and z.testzip() is None
        for rel, _, size, digest in rows:
            path = Path("/project") / rel
            assert path.is_file() and not path.is_symlink()
            data = path.read_bytes()
            assert len(data) == int(size) and sha(data) == digest and data == z.read(rel[4:])
            member = "modelaudit_picklescan/__pycache__/" + path.stem + ".cpython-312.pyc"
            raw = z.read(member)
            assert raw[:4] == importlib.util.MAGIC_NUMBER
            assert struct.unpack("<III", raw[4:16]) == (0, TIME, len(data))
            filename = PROJECT + rel
            new = compile_source(data, path.name, filename, TIME)
            different_date = compile_source(data, path.name, filename, TIME + 1)
            different_name = compile_source(data, path.name, "/tmp/" + path.name, TIME)
            assert different_date != raw and different_date[16:] == new[16:]
            assert different_name != raw and different_name[16:] != new[16:]
            first_diff = next((i for i, pair in enumerate(zip(raw, new)) if pair[0] != pair[1]), None)
            if first_diff is None and len(new) != len(raw):
                first_diff = min(len(new), len(raw))
            same += int(new == raw)
            size_sum += len(raw)
            seen.add(member)
            print(json.dumps(dict(file=member, source=digest, published=sha(raw), compiled=sha(new),
                                  length=len(raw), compiled_length=len(new), first_difference=first_diff,
                                  equal=raw == new, payload_equal=new[16:] == raw[16:],
                                  wrong_time_refused=True, wrong_name_refused=True), sort_keys=True))
        assert seen == {name for name in z.namelist() if name.endswith(".pyc")}
    print(json.dumps(dict(compiler=sys.version.split()[0], context=context, total=len(seen), byte_equal=same,
                          controls=2 * len(seen), cache_bytes=size_sum, source_execution=False,
                          acceptance=False), sort_keys=True))
    return 0 if same == len(seen) else 3


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) > 2 or sys.argv[1:] not in ([], ["dis"], ["pickletools"], ["both"]):
        raise SystemExit("use D04 private wrapper and an explicit standard-library context")
    raise SystemExit(main(sys.argv[1] if len(sys.argv) == 2 else "cold"))
