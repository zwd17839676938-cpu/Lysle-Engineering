"""Private, offline restoration from the exact R30 transfer volumes.

Arguments: INDEX CHECKPOINT NEW_DESTINATION VOLUME...
Use the historical two-archive verifier without altering it. Only its staged,
digest-checked copies persist. This command never authorizes model use.
"""
import hashlib
import json
import os
from pathlib import Path
from runpy import run_path
import stat
import sys
from tempfile import NamedTemporaryFile
from zipfile import ZipFile


INDEX = "c8c95a9848ffbe100a8638f80d40d944bd829ec031de4bb04fb072ce0c659f7d"
STAGE = "716acf6f1b9f084521f7b612bedfe7063d12a35f9379b2fd24ad7d988b8d66c7"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read_exact(path, size, expected, kind):
    require(path.is_file() and not path.is_symlink(), kind + " type")
    with path.open("rb") as f:
        info = os.fstat(f.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_size == size, kind + " size")
        raw = f.read(size + 1)
    require(len(raw) == size and digest(raw) == expected, kind + " digest")
    return raw


def restore(index, checkpoint, dest, volumes):
    info = dest.parent.stat()
    require(dest.parent.is_dir() and info.st_uid == os.getuid() and not info.st_mode & 0o077,
            "private parent")
    require(not dest.is_symlink() and not dest.exists(), "occupied destination")
    require(checkpoint.is_file() and not checkpoint.is_symlink(), "checkpoint type")
    source = Path(__file__).with_name("r98-private-r30-stage.py")
    require(digest(source.read_bytes()) == STAGE, "stage identity")
    original = run_path(str(source))
    idx = json.loads(read_exact(index, 5456, INDEX, "index"))
    require(idx["sha256"] == original["ORIGINAL"] and idx["bytes"] == 454818049 and
            idx["zip_members"] == 29 and idx["crc_pass"] is True, "archive identity")
    parts = idx["parts"]
    by_name = {p.name: p for p in volumes}
    require(len(parts) == len(volumes) == len(by_name) == 28 and
            set(by_name) == {p["name"] for p in parts}, "exact volume set")
    joined = hashlib.sha256()
    with NamedTemporaryFile(dir=dest.parent) as archive:
        for n, part in enumerate(parts, 1):
            require(part["name"] == idx["original"] + f".part{n:03d}", "sequence")
            block = read_exact(by_name[part["name"]], part["size"], part["sha256"], "volume")
            archive.write(block)
            joined.update(block)
        archive.flush()
        require(archive.tell() == idx["bytes"] and joined.hexdigest() == idx["sha256"], "assembled ZIP")
        with ZipFile(archive.name) as z:
            require(z.testzip() is None and len(z.infolist()) == idx["zip_members"], "ZIP CRC")
        result = original["stage"](Path(archive.name), checkpoint, dest)
    result.update(volumes=len(parts), zip_members=idx["zip_members"], zip_bytes=idx["bytes"],
                  zip_sha256=joined.hexdigest(), crc_verified=True)
    return result


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) < 5:
        raise SystemExit("INDEX CHECKPOINT NEW_DESTINATION VOLUME...")
    print(json.dumps(restore(*map(Path, sys.argv[1:4]), list(map(Path, sys.argv[4:]))),
                     sort_keys=True))
