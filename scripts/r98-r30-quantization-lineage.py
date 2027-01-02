"""Read known ONNX graph metadata to compare two published R30 revisions.

Wire tags follow the pinned ONNX proto and protobuf's wire-format documentation.
Tensor value fields are skipped by seeking over their byte ranges. The file
identity is checked separately by streaming SHA-256. No model or tensor loader.
"""
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys


INPUTS = {
    "may27": (22868510, "2f9a2cd8a5955f62908d5087be47516e9d91849f50579c3e47c73fd2c563b224"),
    "may30": (22972370, "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1"),
}


def varint(f, limit):
    value = 0
    for shift in range(0, 70, 7):
        assert f.tell() < limit, "truncated varint"
        b = f.read(1)
        assert b, "empty byte"
        value |= (b[0] & 127) << shift
        if b[0] < 128:
            assert value < 1 << 64
            return value
    raise ValueError("oversized varint")


def fields(f, limit):
    while f.tell() < limit:
        tag = varint(f, limit)
        number, kind = tag >> 3, tag & 7
        assert 0 < number < (1 << 29)
        if kind == 0:
            yield number, kind, varint(f, limit)
        elif kind in (1, 2, 5):
            size = varint(f, limit) if kind == 2 else (8 if kind == 1 else 4)
            end = f.tell() + size
            assert end <= limit, "field range outside parent"
            yield number, kind, end
            f.seek(end)
        else:
            raise ValueError("unsupported wire type")
    assert f.tell() == limit


def string(f, stop):
    size = stop - f.tell()
    assert 0 <= size <= 2048
    return f.read(size).decode("utf-8")


def node(f, stop):
    inputs, outputs, op = [], [], None
    for k, kind, value in fields(f, stop):
        if k in (1, 2, 4):
            assert kind == 2
            if k == 4:
                assert op is None
                op = string(f, value)
            else:
                (inputs if k == 1 else outputs).append(string(f, value))
    assert op
    return op, inputs, outputs


def initializer(f, stop):
    dims, name, dtype = [], None, None
    for k, kind, value in fields(f, stop):
        if k == 1:
            if kind == 0:
                dims.append(value)
            else:
                assert kind == 2
                while f.tell() < value:
                    dims.append(varint(f, value))
        elif k == 2:
            assert kind == 0 and dtype is None
            dtype = value
        elif k == 8:
            assert kind == 2 and name is None
            name = string(f, value)
        elif k in (13, 14):
            assert k == 14 and kind == 0 and value == 0, "external tensor metadata"
        # In particular do not interpret raw_data (field 9) or packed values.
    assert name and dtype and len(dims) <= 8 and all(0 < dim < 100000 for dim in dims)
    return name, tuple(dims), dtype


def inspect_graph(f, stop):
    nodes, tensors = [], {}
    for k, kind, value in fields(f, stop):
        if k in (1, 5):
            assert kind == 2
            if k == 1:
                nodes.append(node(f, value))
            else:
                name, dims, dtype = initializer(f, value)
                assert name not in tensors
                tensors[name] = (dims, dtype)
    assert 0 < len(nodes) < 5000 and 0 < len(tensors) < 5000
    use_count = Counter(name for _, inputs, _ in nodes for name in inputs)
    pairs = []
    for op, inputs, _ in nodes:
        if op != "MatMulInteger" or len(inputs) < 2 or inputs[1] not in tensors:
            continue
        name = inputs[1]
        assert name.endswith("_quantized")
        weight, dtype = tensors[name]
        assert len(weight) == 2 and dtype in (2, 3)
        candidate = name.removesuffix("_quantized")
        scale = candidate + "_scale"
        zero = candidate + "_zero_point"
        assert use_count[scale] > 0
        assert len(inputs) >= 4 and inputs[3] == zero
        s_dims, s_type = tensors[scale]
        zp_dims, zp_type = tensors[zero]
        assert s_type == 1 and zp_type == dtype and s_dims == zp_dims
        pairs.append(dict(weight_name=name, shape=weight, type=dtype, scale_dims=s_dims,
                          zero_point_dims=zp_dims, per_output_channel=s_dims == weight[1:],
                          scalar=s_dims in ((), (1,))))
    assert pairs and len({row["weight_name"] for row in pairs}) == len(pairs)
    assert all(row["per_output_channel"] != row["scalar"] for row in pairs)
    return dict(nodes=len(nodes), initializers=len(tensors),
                operators=dict(Counter(op for op, _, _ in nodes)), quantized_matmuls=pairs,
                scalar=sum(row["scalar"] for row in pairs),
                per_output_channel=sum(row["per_output_channel"] for row in pairs))


def main(mode, path):
    size, identity = INPUTS[mode]
    assert path.is_file() and not path.is_symlink() and path.stat().st_size == size, "file type or length"
    with path.open("rb") as f:
        assert file_digest(f, "sha256").hexdigest() == identity, "whole-file SHA-256"
        f.seek(0)
        header, graph = {}, None
        for k, kind, value in fields(f, size):
            if k == 1:
                assert kind == 0
                header["ir_version"] = value
            elif k in (2, 3):
                assert kind == 2
                header[{2: "producer_name", 3: "producer_version"}[k]] = string(f, value)
            elif k == 7:
                assert kind == 2 and graph is None
                graph = inspect_graph(f, value)
    assert header == dict(ir_version=6, producer_name="onnx.quantize", producer_version="0.1.0")
    assert graph is not None
    print(json.dumps(dict(revision=mode, sha256=identity, size=size, model_tensor_values_interpreted=False,
                          inference=False, header=header, graph=graph), sort_keys=True, indent=2))


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3 or sys.argv[1] not in INPUTS:
        raise SystemExit("python3 -IB SCRIPT may27|may30 PINNED_FILE")
    main(sys.argv[1], Path(sys.argv[2]))
