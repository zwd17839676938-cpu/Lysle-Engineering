"""R30 fixed-file provenance diagnostic, outside the inference and admission paths.

Adapted from PyTorch ZIP storage / ONNX linear layout and ONNX Runtime's
quant_utils.py and onnx_quantizer.py. See r98-r30-static-weight-comparison-origins
for sources, changes and notices. Do not import torch, unpickle or execute a graph.
"""
from array import array
from collections import Counter
from hashlib import file_digest, sha256
import json
import math
from pathlib import Path
import runpy
import struct
import sys
from zipfile import ZIP_STORED, ZipFile


LOCKS = {
    "checkpoint.bin": (90888945, "c3a85f238711653950f6a79ece63eb0ea93d76f6a6284be04019c53733baf256"),
    "fp32.onnx": (90387606, "759c3cd2b7fe7e93933ad23c4c9181b7396442a2ed746ec7c1d46192c469c46e"),
    "r30.onnx": (22972370, "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1"),
    "named.safetensors": (90868376, "53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db"),
}
SCHEMA = Path(__file__).with_name("r98-r30-quantization-lineage.py")
if not __debug__ or sha256(SCHEMA.read_bytes()).hexdigest() != (
    "38f7796f54e0631ab2677bc26d0ba3f67f2badb840a50dcf9ec1088d711889e7"
):
    raise SystemExit("require assertions and pinned wire reader")
wire = runpy.run_path(str(SCHEMA))
fields, initializer, varint = (wire[k] for k in ("fields", "initializer", "varint"))
FLOAT = struct.Struct("<f")


def verify(f, name):
    size, identity = LOCKS[name]
    assert f.seek(0, 2) == size, "input length"
    f.seek(0)
    assert file_digest(f, "sha256").hexdigest() == identity, "input digest"
    f.seek(0)


def checkpoint_entries(f):
    # PyTorch writes data.pkl separately. Never open it or extract any member.
    with ZipFile(f) as archive:
        keys = {f"archive/data/{n}" for n in range(104)}
        assert len(archive.infolist()) == 106
        assert set(archive.namelist()) == keys | {"archive/data.pkl", "archive/version"}
        entries = {}
        for key in sorted(keys):
            info = archive.getinfo(key)
            assert info.compress_type == ZIP_STORED and info.compress_size == info.file_size
            assert 0 < info.file_size <= 46881792
            with archive.open(info) as reader:
                digest = file_digest(reader, "sha256").hexdigest()
            entries[key] = (info.file_size, digest)
        return entries


def storage_names(f, storage):
    # Confirm storage labels against the later public Safetensors variant.
    # This file supplies names by exact content, not a dated build record.
    length, = struct.unpack("<Q", f.read(8))
    assert 2 <= length <= 65536
    raw = f.read(length)
    assert raw.startswith(b"{")

    def unique(pairs):
        row = dict(pairs)
        assert len(row) == len(pairs)
        return row

    header = json.loads(raw.decode("utf8"), object_pairs_hook=unique)
    header.pop("__metadata__", None)
    assert len(header) == len(storage)
    reverse = {value: key for key, value in storage.items()}
    assert len(reverse) == len(storage)
    labels, cursor = {}, 0
    for name, info in sorted(header.items(), key=lambda x: x[1]["data_offsets"]):
        assert set(info) == {"dtype", "shape", "data_offsets"}
        start, stop = info["data_offsets"]
        shape = tuple(info["shape"])
        width = {"F32": 4, "I64": 8}[info["dtype"]]
        assert len(shape) in (1, 2) and all(0 < dim <= 30522 for dim in shape)
        assert start == cursor and stop - start == width * math.prod(shape)
        digest = sha256()
        for chunk in blocks(f, (None, None, None, 8 + length + start, stop - start)):
            digest.update(chunk)
        slot = reverse.pop((stop - start, digest.hexdigest()))
        labels[slot] = name, shape, info["dtype"]
        cursor = stop
    assert not reverse and 8 + length + cursor == LOCKS["named.safetensors"][0]
    return labels


def index(f, size, expected):
    # Locate one packed or raw payload per top-level TensorProto in these files.
    result = {}
    graphs = 0
    for k, kind, end in fields(f, size):
        if k != 7:
            continue
        graphs += 1
        assert graphs == 1 and kind == 2
        for tag, wire_type, stop in fields(f, end):
            if tag != 5:
                continue
            assert wire_type == 2
            start = f.tell()
            name, shape, dtype = initializer(f, stop)
            assert name not in result and len(shape) <= 2
            f.seek(start)
            data = []
            for key, encoding, limit in fields(f, stop):
                if key in (1, 2, 8):
                    continue
                assert key in (4, 5, 9) and encoding == 2
                data.append((key, f.tell(), limit - f.tell()))
            assert len(data) == 1
            result[name] = shape, dtype, *data[0]
    assert graphs == 1 and len(result) == expected
    return result


def blocks(f, item, length=65536):
    _, _, _, start, size = item
    f.seek(start)
    while size:
        data = f.read(min(size, length))
        assert data
        size -= len(data)
        yield data


def storage_id(f, item, transpose):
    shape, dtype, key, _, size = item
    assert key == 9 and dtype in (1, 7)
    assert size == math.prod(shape) * (4 if dtype == 1 else 8)
    result = sha256()
    if transpose:
        # Compare opaque groups of four bytes, one linear layer at a time.
        assert dtype == 1 and len(shape) == 2 and size <= 2359296
        words = array("I")
        assert words.itemsize == 4
        for data in blocks(f, item):
            words.frombytes(data)
        for column in range(shape[1]):
            result.update(words[column::shape[1]])
    else:
        for data in blocks(f, item):
            result.update(data)
    return size, result.hexdigest()


def real_blocks(src, spec):
    assert spec[1:3] == (1, 9)
    for chunk in blocks(src, spec):
        yield struct.unpack(f"<{len(chunk) // 4}f", chunk)


def parameters(src, spec, matmul, reduced):
    # ORT symmetric max-abs scale, per output channel for MatMul / scalar for Gather.
    columns = spec[0][1] if matmul else 1
    peaks = [0.0] * columns
    offset = 0
    for floats in real_blocks(src, spec):
        for i, value in enumerate(floats, offset):
            assert math.isfinite(value)
            col = i % columns
            peaks[col] = max(peaks[col], abs(value))
        offset += len(floats)
    assert offset == math.prod(spec[0]) and min(peaks) > 0
    divisor = (64 if reduced else 127) if matmul else 127.5
    return [FLOAT.unpack(FLOAT.pack(p / divisor))[0] for p in peaks]


def compare(src, dst, spec, weight, scale, zero, matmul, reduced):
    shape, dtype, key, _, n = weight
    assert shape == spec[0] and dtype == (3 if matmul else 2)
    assert key == 9 and n == math.prod(shape)
    dims = shape[1:] if matmul else ()
    count = math.prod(dims)
    assert scale[:3] == (dims, 1, 4) and scale[4] == 4 * count
    assert zero[:3] == (dims, dtype, 5) and zero[4] <= count * 2
    scales = parameters(src, spec, matmul, reduced)
    assert b"".join(blocks(dst, scale)) == struct.pack(f"<{count}f", *scales), "scale mismatch"
    dst.seek(zero[3])
    stop = zero[3] + zero[4]
    zp = 0 if matmul else 128
    for _ in range(count):
        assert varint(dst, stop) == zp, "zero point mismatch"
    assert dst.tell() == stop
    # Match ORT's float32 division and ties-to-even rounding. Do not retain
    # or write any derived weight. Only counts and extrema leave this loop.
    seen, differences, low, high = 0, 0, 256, -129
    for floats, octets in zip(real_blocks(src, spec), blocks(dst, weight, 16384), strict=True):
        values = memoryview(octets).cast("b" if matmul else "B")
        assert len(values) == len(floats)
        low, high = min(low, min(values)), max(high, max(values))
        for i, (x, q) in enumerate(zip(floats, values, strict=True), seen):
            units = FLOAT.unpack(FLOAT.pack(x / scales[i % count]))[0]
            expected = round(units) + zp
            if not matmul:
                expected = max(0, min(255, expected))
            differences += q != expected
        seen += len(values)
    assert seen == n
    if differences:
        raise ValueError(f"{differences} encoded elements differ out of {seen}")
    return dict(elements=seen, scale_count=count, differences=differences, minimum=low, maximum=high)


def main(directory, mode):
    for name in LOCKS:
        path = directory / name
        assert path.is_file() and not path.is_symlink()
    with ((directory / "checkpoint.bin").open("rb") as cp,
          (directory / "fp32.onnx").open("rb") as src,
          (directory / "r30.onnx").open("rb") as dst,
          (directory / "named.safetensors").open("rb") as named):
        files = (cp, src, dst, named)
        for f, name in zip(files, LOCKS, strict=True):
            verify(f, name)
        storage = checkpoint_entries(cp)
        labels = storage_names(named, storage)
        source = index(src, LOCKS["fp32.onnx"][0], 102)
        target = index(dst, LOCKS["r30.onnx"][0], 180)
        matches, examined, results = {}, set(), {}
        totals = Counter()
        for name, item in sorted(source.items(), reverse=True):
            matmul = name.startswith("onnx::MatMul_")
            fingerprint = storage_id(src, item, matmul and mode != "no-transpose")
            keys = [key for key, value in storage.items() if value == fingerprint]
            assert len(keys) == 1, "no unique matching storage"
            key = keys[0]
            label, shape, dtype = labels[key]
            assert dtype == {1: "F32", 7: "I64"}[item[1]]
            assert shape == (item[0][::-1] if matmul else item[0])
            if not matmul:
                assert label == name
            matches[name] = dict(storage=key, checkpoint_name=label, transposed=matmul)
            del storage[key]
            totals["matched_source_bytes"] += fingerprint[0]
            if name in target:
                assert not matmul and item[:3] == target[name][:3]
                assert fingerprint == storage_id(dst, target[name], False)
                examined.add(name)
                totals["unchanged"] += 1
                continue
            assert matmul or name.startswith("embeddings.")
            names = [name + suffix for suffix in ("_quantized", "_scale", "_zero_point")]
            assert not examined.intersection(names)
            examined.update(names)
            row = compare(src, dst, item, *(target[k] for k in names), matmul, mode != "full-range")
            results[name] = row
            totals["matmul" if matmul else "embedding"] += 1
            totals["encoded_elements"] += row["elements"]
            totals["scale_zero_pairs"] += row["scale_count"]
        assert examined == set(target)
        assert (totals["matmul"], totals["embedding"], totals["unchanged"]) == (36, 3, 63)
        assert len(matches) == 102 and len(storage) == 2
        excluded = {k: labels[k] for k in storage}
        assert {v[0] for v in excluded.values()} == {"pooler.dense.weight", "pooler.dense.bias"}
        assert mode == "compare", "negative hypothesis unexpectedly matched"
        for f, name in zip(files, LOCKS, strict=True):
            verify(f, name)
    print(json.dumps(dict(inputs=LOCKS, source_items=len(source), target_items=len(target),
                          checkpoint_storage_count=104, matched=matches, omitted=excluded,
                          totals=totals, details=results, inference=False, unpickled=False,
                          historical_build_attested=False, admission=False),
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("compare", "full-range", "no-transpose"):
        raise SystemExit("python3 -IB SCRIPT DIRECTORY compare|full-range|no-transpose")
    main(Path(sys.argv[1]), sys.argv[2])
