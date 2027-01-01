"""Private D04 packageurl build comparison. Keep both originals unchanged.
The only build backend is the unmodified Setuptools 80.9.0 build_meta.__legacy__.
Do not load packageurl, install a wheel or place a test package on the runtime path.
"""
import base64
import csv
import difflib
from email.parser import BytesHeaderParser
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import tarfile
import zipfile


DIST = "packageurl_python-0.17.6"
WHEEL = DIST + "-py3-none-any.whl"
META = DIST + ".dist-info/"
TOOL = "setuptools-80.9.0"
MIT = "8e442c79545ac0c0a1a2cf0cf213312a45826acd6cdc6af223447dd5f708ee5d"
LICENSES = ("mit.LICENSE", "AUTHORS.rst", "README.rst", "CONTRIBUTING.rst", "CHANGELOG.rst")
ORIGINAL = "04b755ccc388d6a53bb5277d1f95de4baa727deb"
TOOL_COMMIT = "9c4d383631d3951fcae0afd73b5d08ff5a262976"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, expected):
    assert path.is_file() and not path.is_symlink() and path.stat().st_size <= 3000000
    b = path.read_bytes()
    assert sha(b) == expected, path.name
    return b


def tree(path, expected, commit, count):
    obj = json.loads(read(path, expected))
    assert obj["sha"] == commit and not obj["truncated"]
    files = {r["path"]: r for r in obj["tree"] if r["type"] == "blob"}
    assert len(files) == count
    return files


def git_file(entry, body):
    # Git's public blob identifier, in addition to the SHA-256 distribution checks.
    assert entry["mode"] in ("100644", "100755") and entry["size"] == len(body)
    assert hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest() == entry["sha"]


def safe(name):
    p = PurePosixPath(name)
    assert not p.is_absolute() and p.parts and ".." not in p.parts and p.as_posix() == name


def source(raw, name, size):
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as t:
        all_members = t.getmembers()
        assert len(all_members) == len({m.name for m in all_members}) == size
        assert sum(m.size for m in all_members) < 8000000
        files = {}
        for item in all_members:
            safe(item.name)
            assert item.isfile() or item.isdir()
            assert PurePosixPath(item.name).parts[0] == name
            if item.isfile():
                rel = item.name.removeprefix(name + "/")
                safe(rel)
                files[rel] = t.extractfile(item).read()
        return files


def wheel(raw, name):
    assert len(raw) < 2000000
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert len(set(z.namelist())) == len(z.namelist()) < 600
        assert sum(i.file_size for i in z.infolist()) < 6000000 and z.testzip() is None
        data = {}
        for item in z.infolist():
            safe(item.filename)
            assert not item.is_dir() and (item.external_attr >> 28) != 10
            data[item.filename] = z.read(item)
    record = name + ".dist-info/RECORD"
    rows = list(csv.reader(io.StringIO(data[record].decode())))
    assert len(rows) == len(data) and {row[0] for row in rows} == data.keys()
    for key, h, size in rows:
        if key == record:
            assert h == size == ""
            continue
        digest = base64.urlsafe_b64encode(hashlib.sha256(data[key]).digest()).decode().rstrip("=")
        assert h == "sha256=" + digest and int(size) == len(data[key]), key
    return data


def save(root, name, data):
    safe(name)
    path = root / name
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with path.open("xb") as out:
        out.write(data)
    return path


def prepare_tool(inputs, dest):
    entries = tree(inputs / "setuptools-tree.json",
                   "c0b2dba0ea48f156ba0f5d703c39b81d94a79356e45c2e76d66c8f2bf0e9a663", TOOL_COMMIT, 619)
    src = source(read(inputs / (TOOL + ".tar.gz"),
                      "f36b47402ecde768dbfafc46e8e4207b4360c654f1f3bb84475f0a28628fb19c"), TOOL, 666)
    files = wheel(read(inputs / (TOOL + "-py3-none-any.whl"),
                       "062d34222ad13e0cc312a4c02d73f059e86a4acbfbdea8f8f76b28c99f306922"), TOOL)
    assert len(files) == 512 and len(src) == 582
    prefix = TOOL + ".dist-info/"
    extras = {prefix + key for key in ("licenses/LICENSE", "METADATA", "WHEEL", "entry_points.txt",
                                       "top_level.txt", "RECORD")} | {"distutils-precedence.pth"}
    assert set(files) - src.keys() == extras
    assert files[prefix + "licenses/LICENSE"] == src["LICENSE"]
    for name in ("LICENSE", "setup.py", "pyproject.toml"):
        git_file(entries[name], src[name])
    direct = []
    for name, data in files.items():
        if name not in extras:
            assert data == src[name]
            git_file(entries[name], data)
            direct.append(name)
        if not name.endswith((".exe", ".pth")):
            save(dest / "backend", name, data)
    assert len(direct) == 505 and len([n for n in direct if n.endswith(".py")]) == 355
    return dict(git_and_sdist=sorted(direct), generated_or_metadata=sorted(extras),
                excluded=sorted(n for n in files if n.endswith((".exe", ".pth"))),
                license_sha256=sha(src["LICENSE"]), executed_pth=False)


def prepare(packages, inputs, dest):
    # Only the host-side preparation phase has access to the repository.
    root = Path(__file__).resolve().parents[1]
    dest.mkdir(mode=0o700)
    candidates = inputs / "original"
    backend = prepare_tool(candidates, dest)
    entries = tree(candidates / "purl-tree.json",
                   "87c8fc04438c0305474e2fc40b4c7122babe115f2e937d02b8c394f25be35609", ORIGINAL, 44)
    release = json.loads(read(candidates / "release.json",
                              "b1a702bb163c06320cd713b4688d82a77919480f90c8ba4ca38aeab5012e7ace"))
    assert release["tag_name"] == "v0.17.6" and release["id"] == 264833811
    lock = read(root / "manifests/r98-d04-onnx-inspection.tsv",
                "2705586897ae4a01160191eab9f388bcabb158942d2d373600a4a0f4e6e49aab")
    row, = [s.split("\t") for s in lock.decode().splitlines() if s.startswith("packageurl_python\t")]
    _, version, whl, wn, wh, tar, sn, sh = row
    assert version == "0.17.6" and whl == WHEEL and tar == DIST + ".tar.gz"
    assert {(x["id"], x["name"], x["size"], x["digest"]) for x in release["assets"]} == {
        (320280243, whl, int(wn), "sha256:" + wh), (320280242, tar, int(sn), "sha256:" + sh)}
    published = read(packages / "wheels" / whl, wh)
    files = wheel(published, DIST)
    save(dest, "reference.whl", published)
    sdist = source(read(packages / "sdists" / tar, sh), DIST, 47)
    assert len(sdist) == 36 and len(files) == 17
    assert "AUTHORS.rst" not in sdist and sha(sdist["mit.LICENSE"]) == MIT
    assert sdist["mit.LICENSE"] == read(root / "upstream/r98-d/packageurl-python/mit.LICENSE", MIT)
    extras = {k for k in sdist if k.startswith("src/packageurl_python.egg-info/") or k == "PKG-INFO"}
    assert len(extras) == 7 and not extras.intersection(entries)
    main = {k: v for k, v in sdist.items() if k not in extras and k != "setup.cfg"}
    assert len(main) == 28
    main["setup.cfg"] = read(packages / "p13/purl/setup.cfg",
                             "1b82d60c954b4b54dc05e75bb1f7903397443f1944b2e34f9334f4e9fef18f91")
    main["AUTHORS.rst"] = read(inputs / "purl/AUTHORS.rst",
                               "32b7fa77116bf8786ab65e595d4e4a54a4f632caeea9ccbb9e432121b6eacf13")
    assert {k for k in entries if k.startswith("src/")} == {k for k in main if k.startswith("src/")}
    for key, data in main.items():
        git_file(entries[key], data)
        save(dest / "project", key, data)
    assert {k: v for k, v in files.items() if k.startswith("packageurl/")} == {
        k[4:]: v for k, v in main.items() if k.startswith("src/packageurl/")}
    print(json.dumps(dict(project={k: sha(v) for k, v in main.items()}, backend=backend,
                          sdist_generated=sorted(extras), sdist_config_sha256=sha(sdist["setup.cfg"]),
                          original_sha256=wh, source_sha256=sh, installation=False), sort_keys=True))


def build(mode):
    assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    assert sys.version_info[:2] == (3, 12)
    assert not any("site-packages" in p or "dist-packages" in p for p in sys.path)
    assert Path("/out").is_dir() and not list(Path("/out").iterdir())
    sys.path.insert(0, "/backend")
    import setuptools
    from setuptools.build_meta import __legacy__ as backend
    assert setuptools.__version__ == "80.9.0" and Path(setuptools.__file__).is_relative_to("/backend")
    assert not any(Path("/backend").rglob("*.pth"))
    here = Path("/tmp/project")
    shutil.copytree("/project", here)
    os.chdir(here)
    cfg = Path("setup.cfg")
    before = cfg.read_bytes()
    assert sha(before) == "1b82d60c954b4b54dc05e75bb1f7903397443f1944b2e34f9334f4e9fef18f91"
    old = "license_files =\n" + "".join(f"    - {n}\n" for n in LICENSES)
    new = "license_files =\n" + "".join(f"    {n}\n" for n in LICENSES)
    assert before.count(old.encode()) == 1
    if mode == "notices":
        cfg.write_bytes(before.replace(old.encode(), new.encode()))
    after = cfg.read_bytes()
    diff = difflib.unified_diff(before.decode().splitlines(True), after.decode().splitlines(True),
                                "original/setup.cfg", "candidate/setup.cfg")
    print("Configuration diff", "".join(diff))
    name = backend.build_wheel("/out")
    assert name == WHEEL and not any(m == "packageurl" or m.startswith("packageurl.") for m in sys.modules)
    print(json.dumps(dict(mode=mode, configuration_sha256=sha(after), wheel=name, backend=setuptools.__version__,
                          interpreter=sys.version.split()[0], package_imported=False), sort_keys=True))


def compare(original, upstream, proposed, project):
    old = wheel(original, DIST)
    cold = wheel(upstream, DIST)
    new = wheel(proposed, DIST)
    assert len(old) == 17 and old == cold, "original wheel members"
    assert b"Generator: setuptools (80.9.0)" in old[META + "WHEEL"]
    assert not any(k.startswith(META + "licenses/") for k in old)
    assert not BytesHeaderParser().parsebytes(old[META + "METADATA"]).get_all("License-File")
    assert set(new) == set(old) | {META + "licenses/" + n for n in LICENSES}
    for n in LICENSES:
        assert new[META + "licenses/" + n] == (project / n).read_bytes(), n
    assert sha(new[META + "licenses/mit.LICENSE"]) == MIT
    metadata = new[META + "METADATA"]
    headers = BytesHeaderParser().parsebytes(metadata)
    assert sorted(headers.get_all("License-File")) == sorted(LICENSES)
    assert headers["License"] == "MIT" and headers["Version"] == "0.17.6"
    assert [k for k in old if old[k] != new[k]] == [META + "METADATA", META + "RECORD"]
    lines = metadata.splitlines(keepends=True)
    delta = list(difflib.unified_diff(old[META + "METADATA"].decode().splitlines(),
                                     metadata.decode().splitlines(), n=0))
    assert b"".join(s for s in lines if not s.startswith((b"License-File: ", b"Dynamic: license-file"))) == old[META + "METADATA"]
    return dict(original_sha256=sha(original), upstream_rebuild_sha256=sha(upstream),
                test_only_sha256=sha(proposed), upstream_member_equality=len(old),
                upstream_whole_wheel_equal=original == upstream, upstream_notices=0, test_notices=len(LICENSES),
                code_and_type_files_unchanged=sum(k.startswith("packageurl/") for k in old),
                test_additions=sorted(set(new) - set(old)), metadata_diff=delta, installation=False,
                replacement=False, production=False, clearance=False)


def verify(staged, out):
    original = read(staged / "reference.whl", "31a85c2717bc41dd818f3c62908685ff9eebcb68588213745b14a6ee9e7df7c9")
    raw = []
    for mode in ("unchanged", "notices"):
        base = out / mode
        assert [n.name for n in base.iterdir()] == [WHEEL]
        path = base / WHEEL
        assert not path.is_symlink() and path.stat().st_size < 300000
        raw.append(path.read_bytes())
    result = compare(original, raw[0], raw[1], staged / "project")
    refused = []
    for label, first, second in [("unchanged as correction", raw[0], raw[0]),
                                 ("correction as historical build", raw[1], raw[1])]:
        try:
            compare(original, first, second, staged / "project")
        except AssertionError:
            refused.append(label)
        else:
            raise RuntimeError("expected refusal: " + label)
    result["refused"] = refused
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) < 2:
        raise SystemExit("use the private wrapper")
    os.umask(0o077)
    mode = sys.argv[1]
    if mode == "prepare" and len(sys.argv) == 5:
        prepare(*map(Path, sys.argv[2:]))
    elif mode == "verify" and len(sys.argv) == 4:
        verify(*map(Path, sys.argv[2:]))
    elif mode in ("unchanged", "notices") and len(sys.argv) == 2:
        build(mode)
    else:
        raise SystemExit("invalid operation")
