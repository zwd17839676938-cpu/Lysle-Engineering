"""D03 static tests adapted from ONNX external_data_test/numpy_helper_test and
protobuf unknown_fields_test. See manifests/r98-d-onnx-static-origins.json.
Only self-generated, digest-checked fixtures are allowed to read a sidecar.
"""
import collections
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import onnx
from google.protobuf.unknown_fields import UnknownFieldSet
from onnx import TensorProto, checker, helper, numpy_helper
from onnx.external_data_helper import load_external_data_for_model, set_external_data


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def enumerate_fields(model):
    # Same bounded walk as the retained recursive inventory. UnknownFieldSet
    # complements ListFields, which deliberately omits unknown wire fields.
    stack = [(model, 0)]
    items = 0
    unknown, tensors = [], []
    while stack:
        m, depth = stack.pop()
        items += 1
        require(depth <= 64 and items <= 200000, "message bound")
        for f in UnknownFieldSet(m):
            unknown.append((m.DESCRIPTOR.name, f.field_number, f.wire_type))
        if isinstance(m, TensorProto):
            tensors.append(m)
        for field, value in m.ListFields():
            if field.type == field.TYPE_MESSAGE:
                for child in (value if field.is_repeated else [value]):
                    stack.append((child, depth + 1))

    # Measure a separate message. The source is never normalized or saved.
    other = onnx.ModelProto()
    other.CopyFrom(model)
    before = other.ByteSize()
    other.DiscardUnknownFields()
    removed = before - other.ByteSize()
    require(not unknown and removed == 0, "unknown protobuf field")
    return items, tensors, removed


def synthetic(folder):
    # ONNX TestLoadExternalDataSingleFile, including an attribute tensor.
    inputs = np.arange(6).reshape(3, 2).astype(np.float32) + 512
    values = np.arange(6).reshape(2, 3).astype(np.float32) + 256
    tensors = []
    sidecar = folder / "tensors.bin"
    with sidecar.open("xb") as data_file:
        for value, name in [(inputs, "input_value"), (values, "attribute_value")]:
            tensor = numpy_helper.from_array(value)
            offset = data_file.tell()
            if offset % 4096 != 0:
                data_file.write(b"\0" * (4096 - offset % 4096))
                offset = data_file.tell()
            data_file.write(tensor.raw_data)
            set_external_data(tensor, location=sidecar.name, offset=offset,
                              length=data_file.tell() - offset)
            tensor.name = name
            tensor.ClearField("raw_data")
            tensors.append(tensor)
    constant = helper.make_node("Constant", [], ["values"], value=tensors[1])
    graph = helper.make_graph([constant], "test_graph",
                              [helper.make_tensor_value_info("input_value", TensorProto.FLOAT, inputs.shape)],
                              [], initializer=[tensors[0]])
    path = folder / "model.onnx"
    onnx.save_model(helper.make_model(graph), path)
    checker.check_model(str(path))
    m = onnx.load_model(path, load_external_data=False)
    _, found, _ = enumerate_fields(m)
    require(len(found) == 2 and all(t.data_location == TensorProto.EXTERNAL
                                    and not t.raw_data for t in found), "external inventory")
    load_external_data_for_model(m, str(folder))
    np.testing.assert_array_equal(numpy_helper.to_array(m.graph.initializer[0]), inputs)
    np.testing.assert_array_equal(numpy_helper.to_array(m.graph.node[0].attribute[0].t), values)

    # Upstream protobuf testDiscardUnknownFields and testListFields use a
    # second message type. Here both messages are benign ONNX fixtures.
    root = onnx.ModelProto()
    root.CopyFrom(m)
    root.MergeFromString(onnx.NodeProto(input=["fixture"]).SerializeToString())
    nested = onnx.ModelProto()
    nested.CopyFrom(m)
    nested.graph.node[0].MergeFromString(onnx.ModelProto(ir_version=1).SerializeToString())
    for changed, location in [(root, root), (nested, nested.graph.node[0])]:
        require(len(UnknownFieldSet(location)) == 1, "missing test field")
        other = onnx.ModelProto()
        other.CopyFrom(changed)
        other.DiscardUnknownFields()
        require(other == m and changed.ByteSize() > other.ByteSize(), "discard control")
    (folder / "root.onnx").write_bytes(root.SerializeToString())
    (folder / "nested.onnx").write_bytes(nested.SerializeToString())
    return dict(sidecar_bytes=sidecar.stat().st_size, offsets=[0, 4096],
                initializers=1, attribute_tensors=1, inference=False)


def inspect_file(path):
    # No external loading or reserialization of the historical input.
    model = onnx.load_model(path, load_external_data=False)
    items, tensors, removed = enumerate_fields(model)
    require(all(not t.external_data and t.data_location != TensorProto.EXTERNAL
                for t in tensors), "sidecar outside fixture scope")
    require(len(tensors) == 326 and len(model.graph.node) == 772, "inventory mismatch")
    counts = collections.Counter()
    elements = 0
    for t in tensors:
        array = numpy_helper.to_array(t)
        require(array.shape == tuple(t.dims), "array shape")
        counts[TensorProto.DataType.Name(t.data_type)] += 1
        elements += array.size
    require(counts == {"FLOAT": 153, "INT64": 95, "INT8": 72, "UINT8": 6}
            and elements == 22607512, "tensor decoding")
    return dict(messages=items, unknown_bytes=removed, external_tensors=0,
                types=counts, elements=elements, inference=False, admission=False)


if __name__ == "__main__":
    mode, arg = sys.argv[1:]
    path = Path(arg)
    if mode == "fixture":
        result = synthetic(path)
    elif mode == "observe":
        require(path.stat().st_size == 22972370, "size")
        with path.open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() ==
                    "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1",
                    "weight digest")
        result = inspect_file(path)
    elif mode == "control":
        # Fail in a separate process. The harness checks the exact refusal.
        enumerate_fields(onnx.load_model(path, load_external_data=False))
        raise RuntimeError("control was accepted")
    else:
        raise ValueError("unknown test mode")
    print(json.dumps(result, sort_keys=True))
