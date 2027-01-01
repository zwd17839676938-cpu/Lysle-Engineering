"""D04 private restoration of the release selected by uv 0.13.15.
Accept the exact public installation archive only. Keep interpreter and stdlib;
exclude links, third-party site-packages and all non-runtime tools.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys
import tarfile


EXPECTED = {
    "lib/python3.12/pickletools.py": "a4242b8728b0c29d15d9534fac4f7303d9c562a8edb65c87f6bc09f764953412",
    "lib/python3.12/dis.py": "44c0b389c96124d8fb5cb0bc41c7a2aa7a6848ef4001b4000dcbd858efa4a1a2",
    "lib/python3.12/opcode.py": "192f6008508f28d3273bff42eaea9b01c8394dab1607cd36aea778bdd166c3a6",
    "lib/python3.12/pickle.py": "7e3447b6d993a6306a7893fd2fba916010ed79f8e09ceb56158a550fa8099a14",
    "bin/python3.12": "869ff4b1d2d51e48d4b8cbba2decabccf5a4dc1c57c3890079dd486070eb6dff",
    "lib/libpython3.12.so.1.0": "6b550ef114fe0c5ee457943b834a5bbb5d7c91917985d147b8e41be8ac8d297e",
    "lib/python3.12/LICENSE.txt": "3b2f81fe21d181c499c59a256c8e1968455d6689d269aa85373bfb6af41da3bf",
    "lib/python3.12/py_compile.py": "3464f04938b57a7aafbc5c394ccd4c46823ee607f7fe36b48b91ecbc30ff4e48",
    "lib/python3.12/importlib/_bootstrap_external.py": "e6ad72f3f0f9b65c99ab52598cd02ab748511dcdce1dd51f18dace9be9a680c6",
}


def restore(archive, dest):
    assert archive.is_file() and not archive.is_symlink() and archive.stat().st_size == 31012386
    with archive.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == "cd332a11067f6b347839bc5f88a350b0bc00437a1e1db7629d66e03a7d4fba56"
        f.seek(0)
        with tarfile.open(fileobj=f, mode="r:gz") as t:
            members = t.getmembers()
            assert len(members) == len({m.name for m in members}) == 4634
            assert sum(m.size for m in members) == 91587824
            assert all(m.isfile() or m.issym() for m in members)
            dest.mkdir(mode=0o700)
            extracted = {}
            for m in members:
                parts = PurePosixPath(m.name).parts
                assert parts[0] == "python" and ".." not in parts
                if not m.isfile() or "site-packages" in parts:
                    continue
                rel = "/".join(parts[1:])
                if not (rel in EXPECTED or rel.startswith("lib/python3.12/")):
                    continue
                target = dest / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                data = t.extractfile(m).read()
                assert len(data) == m.size
                extracted[rel] = hashlib.sha256(data).hexdigest()
                with target.open("xb") as out:
                    out.write(data)
                target.chmod(0o500 if rel == "bin/python3.12" else 0o400)
    assert all(extracted[k] == v for k, v in EXPECTED.items())
    print(json.dumps(dict(archive_members=len(members), selected=len(extracted), hashes=extracted),
                     sort_keys=True))


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("python3 -IB SCRIPT PINNED_ARCHIVE NEW_PRIVATE_PATH")
    os.umask(0o077)
    restore(*map(Path, sys.argv[1:]))
