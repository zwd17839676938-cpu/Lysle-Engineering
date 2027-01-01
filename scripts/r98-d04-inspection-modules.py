"""D04 read-only comparison of an isolated installation to the retained public wheels.
Adapted from r98-d04-onnx-archives.py and the CPython importlib.metadata records.
This routine never imports the model inspection tool or opens a model.
"""
from base64 import urlsafe_b64encode
from collections import Counter
import hashlib
from importlib import metadata
import json
from pathlib import Path
from runpy import run_path
import sys
import sysconfig
from zipfile import ZipFile

here = Path(__file__).resolve()
manifests = here.parents[1] / "manifests"
archives = here.with_name("r98-d04-onnx-archives.py")
if hashlib.sha256(archives.read_bytes()).hexdigest() != "e94b095ccb95732d908de385ec1625bff483e437e3167a4f0e8d2d4cd427307c":
    raise RuntimeError("archive reader identity")
reader = run_path(str(archives))
require, checked, filehash = (reader[k] for k in ("require", "checked", "filehash"))
lock = manifests / "r98-d04-onnx-inspection.tsv"
program = manifests / "r98-d02-modelaudit-program.tsv"
require(hashlib.sha256(lock.read_bytes()).hexdigest() ==
        "2705586897ae4a01160191eab9f388bcabb158942d2d373600a4a0f4e6e49aab", "wheel pins")
require(hashlib.sha256(program.read_bytes()).hexdigest() ==
        "d7a839d49b0e14ea4da78740532930136469b50827ce188fa5f590187bb405c1", "source list")


def source_program(binary, source):
    rows = [line.split("\t") for line in program.read_text().splitlines()]
    expected = {name: sha for name, _, _, sha in rows}
    require(len(expected) == len(rows) == 256, "program inventory")
    for scope, members in [("wheel", binary), ("source", source)]:
        actual = {k: v for k, v in members.items() if k.startswith("modelaudit/")}
        require(actual == expected, scope + " program identity")
    return len(expected)


def compare(wheels, source, report):
    pins = [line.split("\t") for line in lock.read_text().splitlines()]
    require(len(pins) == 83 and {p.name for p in wheels.iterdir()} == {r[2] for r in pins},
            "complete public wheel set")
    items = json.loads(report.read_bytes())["install"]
    resolved = {r["download_info"]["url"]: r["download_info"]["archive_info"]["hashes"]["sha256"]
                for r in items}
    require(len(items) == len(resolved) == len(pins) and resolved ==
            {(wheels / r[2]).as_uri(): r[4] for r in pins}, "installed wheel hashes")
    root = Path(sys.prefix)
    site = Path(sysconfig.get_path("purelib"))
    require(root != Path(sys.base_prefix) and site.is_relative_to(root), "isolated site")
    counts = Counter()
    for project, version, whl, wz, wh, tar, tz, th in pins:
        wheel = wheels / whl
        checked(wheel, wz, wh)
        require(metadata.version(project) == version, "distribution " + project)
        members = reader["wheel_members"](wheel)
        if project == "modelaudit":
            require(source.name == tar, "source file")
            checked(source, tz, th)
            source_files, skipped = reader["source_members"](source)
            require(not skipped, "non-regular ModelAudit source")
            counts["modelaudit_program_files"] = source_program(members, source_files)
        for name, digest in members.items():
            if name.endswith(".dist-info/RECORD"):
                counts["regenerated_record"] += 1
                continue
            if name == "jmespath-1.1.0.data/scripts/jp.py":
                with ZipFile(wheel) as z:
                    raw = z.read(name)
                require(raw.startswith(b"#!python\n") and (root / "bin/jp.py").read_bytes() ==
                        b"#!" + sys.executable.encode() + raw[8:], "pip shebang")
                counts["rewritten_shebang"] += 1
                continue
            path = site / name
            require(path.resolve().is_relative_to(site) and path.is_file() and not path.is_symlink(),
                    "installed file " + name)
            with path.open("rb") as f:
                require(filehash(f) == digest, "bytes " + name)
            counts["byte_identical"] += 1
    dists = list(metadata.distributions())
    require(len(dists) == 83, "installed distribution count")
    for dist in dists:
        require(dist.files, "missing installed inventory")
        for item in dist.files:
            path = item.locate()
            require(path.resolve().is_relative_to(root) and not path.is_symlink() and path.is_file(),
                    "installed inventory path")
            if item.hash is None:
                require(str(item).endswith(".dist-info/RECORD") and item.size is None, "unhashed entry")
                counts["self_record"] += 1
                continue
            require(item.hash.mode == "sha256" and item.size == path.stat().st_size, "record metadata")
            with path.open("rb") as f:
                actual = urlsafe_b64encode(hashlib.file_digest(f, "sha256").digest()).rstrip(b"=")
            require(actual.decode() == item.hash.value, "record digest")
            counts["installed_record_hashes"] += 1
    require(counts["regenerated_record"] == counts["self_record"] == 83 and
            counts["rewritten_shebang"] == 1 and counts["byte_identical"] == 8376 and
            counts["modelaudit_program_files"] == 256, "incomplete comparison")
    print(json.dumps(dict(wheels=len(pins), counts=counts, model_loaded=False, admission=False),
                     sort_keys=True))


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
