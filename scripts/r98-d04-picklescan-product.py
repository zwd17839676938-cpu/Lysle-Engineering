"""D04 public frozen build: extract the two pinned packaging tools and inspect output.
Use the existing source and CycloneDX checks. Never import or load a wheel.
"""
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import runpy
import sys
import tarfile
import tomllib
from zipfile import ZipFile


SOURCE = runpy.run_path(str(Path(__file__).with_name("r98-d04-picklescan-sources.py")))
SHA = SOURCE["sha"]
WHEEL = "modelaudit_picklescan-0.2.1-cp310-abi3-manylinux_2_28_x86_64.whl"
STEM = "modelaudit_picklescan-0.2.1.dist-info/"
NATIVE = "modelaudit_picklescan/_rust.abi3.so"
LIBRARY = "2be86de2e4af526fbcdb2a027046d9186d2b0418e143bca1cb793a0bd22bd657"
TARGET = "x86_64-unknown-linux-gnu"
CARGO = "cargo-1.100.1-" + TARGET
MATURIN = "maturin-x86_64-unknown-linux-musl.tar.gz"


def extract(path, digest, name, output):
    assert path.is_file() and not path.is_symlink() and path.stat().st_size < 25000000
    assert SHA(path.read_bytes()) == digest, "tool distribution digest"
    with tarfile.open(path) as t:
        member, = [m for m in t if m.name.removeprefix("./") == name]
        assert member.isfile() and 1000000 < member.size < 100000000
        data = t.extractfile(member).read()
        assert len(data) == member.size
        with output.open("xb") as f:
            f.write(data)
    output.chmod(0o500)
    return SHA(data)


def tools(root, archive, dest):
    SOURCE["check_sources"](root / "project")
    raw = (root / "channel-rust-1.100.1.toml").read_bytes()
    assert SHA(raw) == "5b7037aed7436905b9c8ebc5af92554df9e045408a294a8f08f216ff7687d273"
    manifest = tomllib.loads(raw.decode())
    assert manifest["pkg"]["rustc"]["git_commit_hash"] == "20ddd01716a87c0fcf06ae4752d85a4abc15bcdf"
    components = {n: manifest["pkg"][n]["target"][TARGET]["xz_hash"] for n in ("cargo", "rustc", "rust-std")}
    assert components["cargo"] == "f0a81f7ea2e3238e85fadb3b9f5bc03111ed368697a04dd350567f6ed836d638"
    cargo = extract(root / (CARGO + ".tar.xz"), components["cargo"], CARGO + "/cargo/bin/cargo", dest / "cargo")
    assert cargo == "f5feea24962b670205ff7e8d9d465e4a2444f8e5b741beb063d3060d09c40f7f"
    assert archive.name == MATURIN and archive.stat().st_size == 10440643
    maturin = extract(archive, "804add817bf3b8a3760324ace2e2c39c345f7a99b3ace1296aeed1abc3a1d8c4", "maturin", dest / "maturin")
    return dict(cargo_executable=cargo, maturin_executable=maturin, release_manifest_xz_digests=components)


def product(project, wheel, out):
    assert wheel.name == WHEEL and not wheel.is_symlink() and wheel.stat().st_size < 8000000
    with ZipFile(wheel) as z:
        names = z.namelist()
        assert len(names) == len(set(names)) and sum(m.file_size for m in z.infolist()) < 20000000
        assert z.testzip() is None
        record = STEM + "RECORD"
        entries = list(csv.reader(io.StringIO(z.read(record).decode())))
        assert len(entries) == len(names) and {r[0] for r in entries} == set(names)
        for name, digest, size in entries:
            if name == record:
                assert digest == size == ""
            else:
                data = z.read(name)
                value = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
                assert (digest, size) == ("sha256=" + value, str(len(data))), name
        headers = z.read(STEM + "WHEEL").decode().splitlines()
        assert "Generator: maturin (1.16.0)" in headers
        assert "Tag: cp310-abi3-manylinux_2_28_x86_64" in headers
        files = [name[4:] for name, *_ in SOURCE["inputs"]()[0] if name.startswith("src/")]
        assert len(files) == 7
        for name in files:
            assert z.read(name) == (project / "src" / name).read_bytes()
        assert [name for name in names if name.endswith(".so")] == [NATIVE]
        raw = z.read(NATIVE)
        assert raw.startswith(b"\x7fELF")
        with out.open("xb") as f:
            f.write(raw)
        caches = [name for name in names if name.endswith(".pyc")]
    sbom = SOURCE["check_sbom"](project, wheel)
    return dict(wheel_sha256=SHA(wheel.read_bytes()), wheel_bytes=wheel.stat().st_size,
                wheel_members=len(names), recorded_digests=len(entries) - 1, python_files=len(files),
                caches=len(caches), native_bytes=len(raw), native_sha256=SHA(raw),
                expected_native_sha256=LIBRARY, native_equal=SHA(raw) == LIBRARY,
                full_wheel_equal=SHA(wheel.read_bytes()) == "9cfae221084f057961887d434513e66feddfbae1270a2d1ad715b35b13c9e906",
                production=False, admission=False, inference=False, **sbom)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 5 or sys.argv[1] not in ("tools", "product"):
        raise SystemExit("use python3 -IB SCRIPT tools SOURCE ARCHIVE BIN or product PROJECT WHEEL NEW_LIBRARY")
    mode = sys.argv[1]
    result = (tools if mode == "tools" else product)(*map(Path, sys.argv[2:]))
    print(json.dumps(result, indent=2, sort_keys=True))
    if mode == "product" and not result["native_equal"]:
        raise SystemExit(3)
