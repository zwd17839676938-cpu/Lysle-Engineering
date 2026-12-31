"""Private restoration of the fixed D inspection package archives only.

python3 -IB scripts/r98-d04-private-stage.py wheels NEW_DIRECTORY ARCHIVE...
Repeat with sdists in another new directory. Supply only the direct ZIPs and
both parts of each split ZIP for that group, plus its inherited archive.
Use private copies under their recorded names. Do not run in public Actions.
Adapted from r98-private-r30-stage.py and the CPython archive examples.
"""
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import zipfile


MANIFESTS = Path(__file__).resolve().parents[1] / "manifests"
RECEIPT = "791511b7aa042421c798ab166749998b1b550b41cd41771f4249027514a59159"
LOCK = "2705586897ae4a01160191eab9f388bcabb158942d2d373600a4a0f4e6e49aab"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def filehash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verified_zip(raw, record):
    require(len(raw) == record["bytes"], "archive size")
    require(sha(raw) == record["sha256"], "archive hash")
    z = zipfile.ZipFile(io.BytesIO(raw))
    require(len(set(z.namelist())) == len(z.infolist()) == record["zip_members"],
            "exact member count")
    require(all(not i.is_dir() and stat.S_IFMT(i.external_attr >> 16) in (0, stat.S_IFREG)
                for i in z.infolist()), "regular files only")
    require(z.testzip() is None, "archive CRC")
    return z


def read_archive(paths, record):
    path = paths[record["name"]]
    require(not path.is_symlink() and path.is_file(), "archive type")
    with path.open("rb") as f:
        require(os.fstat(f.fileno()).st_size == record["bytes"], "archive size")
        raw = f.read(record["bytes"] + 1)
    return verified_zip(raw, record)


def package_zip(paths, record):
    if "volumes" not in record:
        return read_archive(paths, record)
    streams = []
    for i, part in enumerate(record["volumes"], 1):
        name = Path(record["name"]).stem + ".part" + str(i)
        with read_archive(paths, part) as z:
            require(set(z.namelist()) == {name, "SHA256SUMS"}, "volume members")
            data = z.read(name)
            require(z.read("SHA256SUMS") == f"{sha(data)}  {name}\n".encode(), "volume hash")
            streams.append(data)
    return verified_zip(b"".join(streams), record)


def stage(group, dest, archives):
    require(group in ("wheels", "sdists"), "choose wheels or sdists")
    receipt = (MANIFESTS / "r98-d-onnx-static-receipts.json").read_bytes()
    lock = (MANIFESTS / "r98-d04-onnx-inspection.tsv").read_bytes()
    require(sha(receipt) == RECEIPT and sha(lock) == LOCK, "pinned inputs")
    delivery = json.loads(receipt)["private_delivery"]
    files = {}
    for line in lock.decode("ascii").splitlines():
        row = line.split("\t")
        name, size, digest = row[2:5] if group == "wheels" else row[5:8]
        require(Path(name).name == name and name not in files, "package name")
        files[name] = (int(size), digest)
    require(len(files) == 83, "lock count")
    records = [r for r in delivery["packages"] + delivery["reuse"]
               if all(item.startswith(group + "/") for item in r["files"])]
    selected = [f for r in records for f in r["files"]]
    require(len(selected) == len(files) and set(selected) == {group + "/" + n for n in files},
            "complete package set")
    expected = [v["name"] for r in records for v in r.get("volumes", [r])]
    paths = {p.name: p for p in archives}
    require(len(archives) == len(paths) == len(expected) and set(paths) == set(expected),
            "exact archive set")
    parent = dest.parent
    st = parent.stat()
    require(not parent.is_symlink() and parent.is_dir() and st.st_uid == os.getuid()
            and st.st_mode & 0o077 == 0, "private destination parent required")
    require(not dest.exists() and not dest.is_symlink(), "destination must not exist")
    dest.mkdir(mode=0o700)
    try:
        for record in records:
            with package_zip(paths, record) as z:
                if "member_prefix" not in record:
                    require(z.read("pins.tsv") == lock and
                            set(z.namelist()) == set(record["files"]) | {"pins.tsv", "SHA256SUMS"},
                            "package volume inventory")
                for item in record["files"]:
                    name = Path(item).name
                    member = record.get("member_prefix", group + "/") + name
                    size, digest = files[name]
                    require(z.getinfo(member).file_size == size, "package size")
                    out = dest / name
                    with z.open(member) as src, out.open("xb") as dst:
                        shutil.copyfileobj(src, dst, length=1024 * 1024)
                    require(filehash(out) == digest, "package integrity")
                    out.chmod(0o400)
        require(all(filehash(dest / n) == h for n, (_, h) in files.items()), "post-stage integrity")
        with (dest / "SHA256SUMS").open("x", encoding="ascii") as manifest:
            for name, (_, digest) in sorted(files.items()):
                manifest.write(f"{digest}  {name}\n")
        (dest / "SHA256SUMS").chmod(0o400)
    except BaseException:
        # As in the historical stage, remove only a directory just created by this call.
        shutil.rmtree(dest)
        raise
    return dict(group=group, archives=len(archives), packages=len(files),
                bytes=sum(n for n, _ in files.values()), sha256sums=filehash(dest / "SHA256SUMS"),
                installed=False, built=False, runtime_admission=False)


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) < 4:
        raise SystemExit("usage: wheels|sdists NEW_DIRECTORY ARCHIVE...")
    print(json.dumps(stage(sys.argv[1], Path(sys.argv[2]), list(map(Path, sys.argv[3:]))),
                     sort_keys=True))
