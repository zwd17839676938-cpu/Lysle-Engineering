"""D04 private transport of the exact Debian inspection tools, never installation.

pack NEW_OUTPUT STABLE_PACKAGES SECURITY_PACKAGES
stage NEW_OUTPUT STORED_ZIP...   (use the committed volume list and original names)
Only use reviewed repository inputs. No network or package hooks.
"""
import hashlib
import io
import json
import os
from pathlib import Path
from runpy import run_path
import shutil
import sys
from zipfile import ZipFile, ZipInfo

here = Path(__file__).resolve()
manifests = here.parents[1] / "manifests"
profiles = manifests / "r98-d04-offline-tools"
stage = here.with_name("r98-d04-private-stage.py")
source = here.with_name("r98-d01-private-volume-stage.py")
if hashlib.sha256(source.read_bytes()).hexdigest() != "91ddf7dbe94364244218b41e798b15e73fdb369955805501dc4ccb47fdbf3964":
    raise ValueError("reader pin")
reader = run_path(str(source))
require, digest, read_exact = (reader[k] for k in ("require", "digest", "read_exact"))
require(digest(stage.read_bytes()) == "9497b73290a463de2222189d9ddb71aa7f366ce454eef52f6414ab753f152c28", "stage pin")
zipreader = run_path(str(stage))
filehash, package_zip = zipreader["filehash"], zipreader["package_zip"]
pins = {"stable": "e9e0e1c75bca1a0ad7e6646f25e410050982c182d4600e8cebe773522c2e3aa0",
        "security": "57092e62f190627fb16aa6f94b6daf208bf759329f52df47700e30feb79baa21"}
limit = 20 * 1024 * 1024


def inputs():
    files = {}
    for profile, pin in pins.items():
        lines = []
        for kind, offset in (("packages", 3), ("sources", 2)):
            source = profiles / profile / (kind + ".tsv")
            for row in source.read_text(encoding="ascii").splitlines():
                lines.append("\t".join(row.split("\t")[offset:offset+3]) + "\n")
        require(digest("".join(lines).encode("ascii")) == pin, "signed file list")
        for line in lines:
            sha, size, path = line.rstrip().split("\t")
            name = profile + "/" + Path(path).name
            require(name not in files and int(size) > 0, "unique input")
            files[name] = (int(size), sha)
    require(len(files) == 81, "inventory")
    return files


def stored(content):
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as z:
        checks = []
        for name, data in content.items():
            z.writestr(ZipInfo(name), data)
            checks.append(f"{digest(data)}  {name}\n")
        z.writestr(ZipInfo("SHA256SUMS"), "".join(checks).encode("ascii"))
    return buffer.getvalue()


def pack(dest, stable, security):
    roots = {"stable": stable, "security": security}
    files = inputs()
    batches = []
    batch, total = [], 0
    for name, (size, _) in files.items():
        if batch and total + size > limit:
            batches.append(batch)
            batch, total = [], 0
        batch.append(name)
        total += size
    batches.append(batch)
    records = []
    for i, selected in enumerate(batches, 1):
        content = {}
        for item in selected:
            profile, filename = item.split("/")
            content[item] = read_exact(roots[profile] / filename, *files[item], "public input")
        stem = f"R98-D04-tools-a0e201161bd8-{i:02}"
        raw = stored(content)
        row = dict(name=stem + ".zip", bytes=len(raw), sha256=digest(raw),
                   zip_members=len(content)+1, files=selected)
        if len(raw) > limit + 65536:
            volumes = []
            for n, pos in enumerate(range(0, len(raw), limit), 1):
                part = stored({f"{stem}.part{n}": raw[pos:pos+limit]})
                path = dest / f"{stem}-part{n}.zip"
                with path.open("xb") as dst:
                    dst.write(part)
                volumes.append(dict(name=path.name, bytes=len(part), sha256=digest(part), zip_members=2))
            row["volumes"] = volumes
        else:
            with (dest / row["name"]).open("xb") as dst:
                dst.write(raw)
        records.append(row)
    return records


def restore(dest, *archives):
    records = json.loads((manifests / "r98-d04-offline-tool-volumes.json").read_bytes())
    files = inputs()
    expected = [p["name"] for r in records for p in r.get("volumes", [r])]
    paths = {a.name: a for a in archives}
    require(len(archives) == len(paths) == len(expected) and set(paths) == set(expected),
            "exact archive set")
    require([n for r in records for n in r["files"]] == list(files), "exact file set")
    for profile in pins:
        (dest / profile).mkdir(mode=0o700)
    for record in records:
        with package_zip(paths, record) as z:
            require(set(z.namelist()) == set(record["files"]) | {"SHA256SUMS"}, "member inventory")
            checks = []
            for item in record["files"]:
                size, sha = files[item]
                require(z.getinfo(item).file_size == size, "member size")
                out = dest / item
                with z.open(item) as src, out.open("xb") as dst:
                    shutil.copyfileobj(src, dst, length=1024 * 1024)
                require(filehash(out) == sha, "member digest")
                out.chmod(0o400)
                checks.append(f"{sha}  {item}\n")
            require(z.read("SHA256SUMS") == "".join(checks).encode("ascii"), "member checksums")
    with (dest / "SHA256SUMS").open("x", encoding="ascii") as manifest:
        for name, (_, sha) in files.items():
            require(filehash(dest / name) == sha, "post-stage integrity")
            manifest.write(f"{sha}  {name}\n")
    (dest / "SHA256SUMS").chmod(0o400)
    return dict(files=len(files), bytes=sum(n for n, _ in files.values()), archives=len(paths),
                sha256sums=filehash(dest / "SHA256SUMS"), installed=False)


if __name__ == "__main__":
    os.umask(0o077)
    command, dest = sys.argv[1], Path(sys.argv[2])
    require(command in ("pack", "stage"), "mode")
    parent = dest.parent
    st = parent.stat()
    require(not parent.is_symlink() and parent.is_dir() and st.st_uid == os.getuid()
            and st.st_mode & 0o077 == 0, "private destination parent required")
    require(not dest.exists() and not dest.is_symlink(), "destination must not exist")
    dest.mkdir(mode=0o700)
    try:
        action = pack if command == "pack" else restore
        print(json.dumps(action(dest, *map(Path, sys.argv[3:])), indent=2))
    except BaseException:
        shutil.rmtree(dest)
        raise
