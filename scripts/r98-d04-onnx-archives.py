"""D04 diagnostic. Adapted from r98-joint-public-input-recovery.py (llama/private_zip)
and the pinned CPython zipfile/tarfile examples. Read only, never extract package code.
Source mapping and limits are in manifests/r98-d-onnx-static-origins.json.
"""
import hashlib
import json
import re
import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def filehash(f):
    return hashlib.file_digest(f, "sha256").hexdigest()


def checked(path, size, expected):
    require(not path.is_symlink() and path.is_file(), "input type " + path.name)
    require(path.stat().st_size == int(size), "size " + path.name)
    with path.open("rb") as f:
        require(filehash(f) == expected, "sha256 " + path.name)


def wheel_members(path):
    rows = {}
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        require(len(names) == len(z.namelist()) and z.testzip() is None, "ZIP CRC " + path.name)
        for n in sorted(names):
            p = PurePosixPath(n)
            require(not p.is_absolute() and ".." not in p.parts, "wheel path " + n)
            if not z.getinfo(n).is_dir():
                with z.open(n) as f:
                    rows[n] = filehash(f)
    return rows


def source_members(path):
    rows, roots, skipped = {}, set(), []
    with tarfile.open(path, "r|gz") as t:
        for x in t:
            p = PurePosixPath(x.name)
            require(p.parts and not p.is_absolute() and ".." not in p.parts, "source path")
            roots.add(p.parts[0])
            if x.isdir():
                continue
            if not x.isfile():
                skipped.append(x.name)  # Never follow or extract a link.
                continue
            n = "/".join(p.parts[1:])
            require(n and n not in rows, "duplicate source " + n)
            with t.extractfile(x) as f:
                rows[n] = filehash(f)
    require(len(roots) == 1 and rows, "source root " + path.name)
    return rows, skipped


def notices(rows):
    # Include mit.LICENSE, but exclude code such as license_checker.py.
    pattern = r"(?:[\w.-]+\.)?(?:licen[cs]e|copying|copyright|notice)(?:[.-][\w.-]+)?"
    return {k: v for k, v in rows.items()
            if re.fullmatch(pattern, PurePosixPath(k).name, re.I)
            and not k.lower().endswith((".py", ".pyi", ".js", ".ts", ".go", ".rs"))}


def inventory(lock, references, root):
    pins = [line.split("\t") for line in lock.read_text().splitlines()]
    sources = [line.split("\t") for line in references.read_text().splitlines()]
    require(len(pins) == len({p[0].lower() for p in pins}) == 83, "wheel closure")
    require(len(sources) == len({(p[0], p[1]) for p in sources}) == 24, "source count")
    rows, matched = [], []
    for project, version, whl, wz, wh, tar, tz, th in pins:
        require(Path(whl).name == whl and whl.startswith(f"{project}-{version}-")
                and whl.endswith(".whl"), "unexpected wheel " + whl)
        # Two retained sdists predate underscore-normalized archive names.
        require(Path(tar).name == tar and tar in
                (f"{project}-{version}.tar.gz", f"{project.replace('_', '-')}-{version}.tar.gz"),
                "unexpected source " + tar)
        wheel, sdist = root / "wheels" / whl, root / "sdists" / tar
        checked(wheel, wz, wh)
        checked(sdist, tz, th)
        binary = wheel_members(wheel)
        source, skipped = source_members(sdist)
        for package, name, where, repo, commit, path, expected in sources:
            if package != project:
                continue
            require(where in ("both", "sdist", "upstream", "wheel"), "source scope")
            if where in ("both", "sdist"):
                require(source.get(name) == expected, f"sdist differs {project} {name}")
            if where in ("both", "wheel"):
                if name in ("LICENSE", "NOTICE"):
                    name, = [k for k in binary if ".dist-info/" in k and k.endswith("/" + name)]
                require(binary.get(name) == expected, f"wheel differs {project} {name}")
            matched.append([project, where, path, expected])
        sn, wn = notices(source), notices(binary)
        rows.append(dict(project=project, version=version, wheel_sha256=wh, sdist_sha256=th,
                         wheel_files=len(binary), source_files=len(source),
                         non_regular_source_members=skipped, source_notices=sn, wheel_notices=wn,
                         wheel_notices_matching_source=sum(h in sn.values() for h in wn.values())))
    require(len(matched) == len(sources), "unbound reference")
    return dict(packages=rows, references=matched, production_admission=False)


if __name__ == "__main__":
    print(json.dumps(inventory(*map(Path, sys.argv[1:])), sort_keys=True, indent=2))
