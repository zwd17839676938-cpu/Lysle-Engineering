"""D04 offline readback of the packageurl release experiment. No backend imports."""
import io
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BUILD = runpy.run_path(str(HERE / "r98-d04-packageurl.py"))
CHECK = runpy.run_path(str(HERE / "r98-d04-picklescan-readback.py"))
WHEEL = BUILD["WHEEL"]
META = BUILD["META"]
LICENSES = BUILD["LICENSES"]
sha = BUILD["sha"]
ARC = "889efcb147ab3690f2f79f711c799bd6841c6d4f32637e3c3d06558dddda1eaa"


def entries(raw):
    with ZipFile(io.BytesIO(raw)) as z:
        assert not z.comment and z.testzip() is None
        names = z.namelist()
        assert len(names) == len(set(names)) == 17
        starts = [i.header_offset for i in z.infolist()] + [z.start_dir]
        parts = {}
        for info, first, last in zip(z.infolist(), starts[:-1], starts[1:], strict=True):
            assert not info.flag_bits and not info.extra
            head = info.FileHeader()
            assert raw[first:last - info.compress_size] == head
            parts[info.filename] = (info, raw[last - info.compress_size:last])
        return parts


def compare_zip(a, b):
    x, y = entries(a), entries(b)
    assert list(x) == list(y) and len(a) == len(b)
    modes = []
    for name in x:
        old, raw = x[name]
        new, raw2 = y[name]
        assert raw == raw2 and old.date_time != new.date_time
        for key in ("file_size", "compress_size", "create_version", "create_system", "extract_version",
                    "header_offset", "CRC", "compress_type", "comment", "internal_attr", "volume"):
            assert getattr(old, key) == getattr(new, key)
        if old.external_attr != new.external_attr:
            assert (old.external_attr >> 16, new.external_attr >> 16) == (0o100644, 0o100600)
            modes.append(name)
    assert len(modes) == 15
    return dict(compressed_payloads_equal=len(x), timestamps_differ=len(x), mode_changes=modes,
                whole_zip_equal=a == b)


def evidence(path, ref):
    files = CHECK["read_zip"](path, 2672803, ARC, 98)
    raw = BUILD["read"](ref, "31a85c2717bc41dd818f3c62908685ff9eebcb68588213745b14a6ee9e7df7c9")
    prefix = "purl-build/runs/"
    rec = {k.removeprefix(prefix): v for k, v in files.items() if k.startswith(prefix)}
    for label, code, commit in [
        ("pass-1", 1, "ea37970d6e5426e8ff8b1aa0cbeb4a586f53401a"),
        ("pass-2", 0, "e77282f571cba8c05bc51a9108e3148dc2646a82")
    ]:
        assert rec[label + ".commit"] == rec[label + "/commit"] == (commit + "\n").encode()
        assert int(rec[label + ".exit"]) == int(rec[label + "/unchanged.exit"]) == code
        assert int(rec[label + "/prepare.exit"]) == 0
    assert b"IndexError: 1" in rec["pass-1/unchanged.log"]
    assert rec["pass-1/prepare.out"] == rec["pass-2/prepare.out"]
    stage = json.loads(rec["pass-2/prepare.out"])
    assert len(stage["project"]) == 30 and len(stage["backend"]["git_and_sdist"]) == 505
    for name in ("prepare", "unchanged", "notices", "verify"):
        assert int(rec[f"pass-2/{name}.exit"]) == 0
    summaries = []
    for mode in ("unchanged", "notices"):
        key = "pass-2/" + mode
        lines = rec[key + ".log"].decode().splitlines()
        assert lines[0] != rec["pass-2/host.net"].decode().strip()
        assert lines[2].startswith("1: lo: ") and "state DOWN" in lines[2]
        CHECK["isolation"](lines[1:], 2)
        count = sum("contains invalid characters" in line for line in lines)
        assert count == (5 if mode == "unchanged" else 0)
        obj = json.loads(rec[key + ".out"].splitlines()[-1])
        assert obj["interpreter"] == "3.12.16" and obj["backend"] == "80.9.0"
        assert obj["mode"] == mode and obj["package_imported"] is False
        summaries.append(dict(invalid_patterns=count, **obj))
    reports = json.loads(rec["pass-2/verify.out"])
    assert rec["pass-2/verify.out"] == rec["pass-2.out"]
    a = rec["pass-2/unchanged/" + WHEEL]
    b = rec["pass-2/notices/" + WHEEL]
    assert [sha(t) for t in (raw, a, b)] == [reports[k] for k in (
        "original_sha256", "upstream_rebuild_sha256", "test_only_sha256")]
    release, rebuilt, candidate = [BUILD["wheel"](r, BUILD["DIST"]) for r in (raw, a, b)]
    assert release == rebuilt and len(candidate) == 22
    assert {k for k in candidate if k not in release} == {META + "licenses/" + n for n in LICENSES}
    assert {k for k in release if release[k] != candidate[k]} == {META + "METADATA", META + "RECORD"}
    materials = {}
    for name in LICENSES:
        data = files["p13/purl/mit.LICENSE" if name == "mit.LICENSE" else "purl-build/purl/" + name]
        assert sha(data) == stage["project"][name] and candidate[META + "licenses/" + name] == data
        materials[name] = data
    assert sha(materials["mit.LICENSE"]) == BUILD["MIT"]
    return materials, dict(processes=summaries, zip=compare_zip(raw, a), original=reports,
                           scripts_executed_from_wheel=False, admission=False)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 4 or sys.argv[1] not in ("members", "exact"):
        raise SystemExit("python3 -IB SCRIPT members|exact READBACK_ZIP REFERENCE_WHEEL")
    notices, result = evidence(*map(Path, sys.argv[2:]))
    print(json.dumps(dict(result, verified_licenses={n: sha(v) for n, v in notices.items()}),
                     sort_keys=True, indent=2))
    if sys.argv[1] == "exact" and not result["zip"]["whole_zip_equal"]:
        raise SystemExit(3)
