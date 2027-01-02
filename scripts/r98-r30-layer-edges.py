"""Static comparison of the two pinned public graphs. No inference or model API.

Adapted from ONNX checker.cc / utils.py, Hugging Face BERT and ONNX Runtime
quantization operators. See r98-r30-layer-edges-origins.json for pins and scope.
Microsoft Corporation, MIT. ONNX and Transformers contributors, Apache-2.0.
"""
from collections import Counter, namedtuple
from hashlib import file_digest, sha256
import json
from pathlib import Path
import runpy
import sys
from zipfile import ZipFile

WIRE = Path(__file__).with_name("r98-r30-quantization-lineage.py")
if not __debug__ or sha256(WIRE.read_bytes()).hexdigest() != "38f7796f54e0631ab2677bc26d0ba3f67f2badb840a50dcf9ec1088d711889e7":
    raise SystemExit("require assertions and the original wire reader")
reader = runpy.run_path(str(WIRE))
fields, string, initializer = (reader[k] for k in ("fields", "string", "initializer"))

INPUTS = {
    "fp32.onnx": (90387606, "759c3cd2b7fe7e93933ad23c4c9181b7396442a2ed746ec7c1d46192c469c46e"),
    "r30.onnx": reader["INPUTS"]["may30"],
    "evidence.zip": (6710, "d4fc4e05bfc5f5e4ddf34cd3f3d9a5bd64f6ed055cbddd900127b9302d09f881"),
}
REPORT = "cc82214f77484abde10ecd6fa4ec6da08fb1dcadfffeffbab1a1f9b61ed429e3"
Node = namedtuple("Node", "name op inputs outputs attrs", defaults=[()])
Graph = namedtuple("Graph", "nodes tensors inputs outputs")
TOKENS = ("input_ids", "attention_mask", "token_type_ids")
HIDDEN = "last_hidden_state"


def checked(path):
    size, digest = INPUTS[path.name]
    assert path.is_file() and not path.is_symlink() and path.stat().st_size == size
    with path.open("rb") as f:
        assert file_digest(f, "sha256").hexdigest() == digest, "file digest"
    return path


def read_node(f, stop):
    # Compare every serialized attribute, including constants, without evaluating it.
    ins, outs, attrs = [], [], []
    name = op = None
    for tag, wire, end in fields(f, stop):
        assert wire == 2 and tag in range(1, 6), "unexpected node field"
        if tag == 5:
            assert 0 < end - f.tell() <= 4096
            attrs.append(f.read(end - f.tell()))
        elif tag == 4:
            assert op is None
            op = string(f, end)
        elif tag == 3:
            assert name is None
            name = string(f, end)
        else:
            (ins if tag == 1 else outs).append(string(f, end))
    assert op and name and outs and all(ins + outs)
    return Node(name, op, tuple(ins), tuple(outs), tuple(attrs))


def read_graph(path):
    nodes, tensors, inputs, outputs = [], {}, {}, {}
    graph = opset = False
    with checked(path).open("rb") as f:
        for k, kind, stop in fields(f, path.stat().st_size):
            if k == 8:
                assert not opset and kind == 2 and list(fields(f, stop)) == [(2, 0, 11)]
                opset = True
            if k != 7:
                continue
            assert kind == 2 and not graph
            graph = True
            for code, wire, end in fields(f, stop):
                assert wire == 2 and code in (1, 2, 5, 11, 12, 13)
                if code == 1:
                    nodes.append(read_node(f, end))
                elif code == 5:
                    name, dims, dtype = initializer(f, end)
                    assert name not in tensors, "duplicate initializer"
                    tensors[name] = (dims, dtype)
                elif code in (11, 12):
                    dest = inputs if code == 11 else outputs
                    info = {}
                    for tag, mode, limit in fields(f, end):
                        assert tag in (1, 2) and tag not in info and mode == 2
                        assert 0 < limit - f.tell() <= 1024
                        info[tag] = string(f, limit) if tag == 1 else f.read(limit - f.tell())
                    assert info[1] not in dest
                    dest[info[1]] = info[2]
    assert graph and opset and tuple(inputs) == TOKENS and tuple(outputs) == (HIDDEN,)
    return Graph(nodes, tensors, inputs, outputs)


def trace(graph):
    # ONNX check_graph and Extractor._dfs_search_reachable_nodes, specialized
    # to these flat graphs with no optional / missing operands or nested graphs.
    names = set(graph.inputs) | set(graph.tensors)
    assert len(names) == len(graph.inputs) + len(graph.tensors)
    producers, by_name = {}, {}
    for n in graph.nodes:
        assert n.name not in by_name, "duplicate node"
        assert all(x in names for x in n.inputs), "unresolved or out-of-order input"
        by_name[n.name] = n
        for y in n.outputs:
            assert y not in names, "duplicate output"
            names.add(y)
            producers[y] = n
    assert set(graph.outputs) <= producers.keys(), "missing output"
    stack, reached, seen = list(graph.outputs), set(), set()
    while stack:
        y = stack.pop()
        if y in seen:
            continue
        seen.add(y)
        if y in producers:
            n = producers[y]
            reached.add(n.name)
            stack.extend(n.inputs)
    assert reached == by_name.keys(), "unreachable node"
    assert seen == names, "unused input, parameter or output"
    return by_name


def read_bindings(path):
    with ZipFile(checked(path)) as z:
        assert z.testzip() is None and z.namelist().count("compare.json") == 1
        assert z.read("commit").decode().strip() == "20fc71ede262721b1ab956eb5cc8f0af1781a3c0"
        assert z.read("compare.exit").strip() == b"0"
        data = z.read("compare.json")
        assert sha256(data).hexdigest() == REPORT
    return json.loads(data)["matched"]


def triple(key):
    return key + "_quantized", key + "_scale", key + "_zero_point"


def integer_matmul(node, cast_attrs):
    # ORT MatMulInteger.quantize, IntegerOps. Query/key/value share one
    # DynamicQuantizeLinear in each layer. The scale product is per matrix.
    x, w = node.inputs
    y, = node.outputs
    xq, xs, xz = triple(x)
    wq, ws, wz = triple(w)
    root = node.name + "_quant"
    q = y + "_output_quantized"
    s = root + "_scales_mul"
    return (
        Node(x + "_QuantizeLinear", "DynamicQuantizeLinear", (x,), (xq, xs, xz)),
        Node(root, "MatMulInteger", (xq, wq, xz, wz), (q,)),
        Node(q + "_cast", "Cast", (q,), (q + "_cast_output",), cast_attrs),
        Node(s, "Mul", (xs, ws), (s + ":0",)),
        Node(root + "_output_scale_mul", "Mul", (q + "_cast_output", s + ":0"), (y,)),
    )


def integer_gather(node):
    # ORT GatherQuant.quantize and ONNXQuantizer._dequantize_value.
    w, indices = node.inputs
    y, = node.outputs
    wq, ws, wz = triple(w)
    q = y + "_quantized"
    return (node._replace(inputs=(wq, indices), outputs=(q,)),
            Node(y + "_DequantizeLinear", "DequantizeLinear", (q, ws, wz), (y,)))

def bert(nodes, bindings):
    # Follow BertEmbeddings, BertSelfAttention, BertSelfOutput and BertLayer.
    # Verify the numbered exporter edges, not just shape or node name.
    def op(name, kind, *args):
        n = nodes[name]
        assert n.op == kind and n.inputs == args, "BERT wiring " + name
        value, = n.outputs
        return value

    def norm(root, x):
        path = root + "/LayerNorm"
        key = path[1:].replace("/", ".")
        center = op(path + "/Sub", "Sub", x, op(path + "/ReduceMean", "ReduceMean", x))
        var = op(path + "/Pow", "Pow", center, op(path + "/Constant", "Constant"))
        var = op(path + "/ReduceMean_1", "ReduceMean", var)
        var = op(path + "/Add", "Add", var, op(path + "/Constant_1", "Constant"))
        unit = op(path + "/Div", "Div", center, op(path + "/Sqrt", "Sqrt", var))
        scale = op(path + "/Mul", "Mul", unit, key + ".weight")
        return op(path + "/Add_1", "Add", scale, key + ".bias")

    rows = []
    def dense(root, value):
        proj = nodes[root + "/MatMul"]
        assert proj.op == "MatMul" and not proj.attrs and proj.inputs[0] == value, "projection input"
        w = proj.inputs[1]
        key = root[1:].replace("/", ".")
        assert bindings[w]["checkpoint_name"] == key + ".weight", "checkpoint role"
        assert bindings[w]["transposed"] is True, "transpose marker"
        y = op(root + "/Add", "Add", key + ".bias", *proj.outputs)
        rows.append(dict(source=key + ".weight", weight=w, node=proj.name, input=value,
                         output=proj.outputs[0], storage=bindings[w]["storage"]))
        return y

    def reshape(root, x, suffix):
        return op(root + "/Reshape" + suffix, "Reshape", x, nodes[root + "/Concat" + suffix].outputs[0])

    attention = op("/Unsqueeze", "Unsqueeze", "attention_mask")
    attention = op("/Cast", "Cast", op("/Unsqueeze_1", "Unsqueeze", attention))
    attention = op("/Sub", "Sub", op("/Constant", "Constant"), attention)
    mask = op("/Mul", "Mul", attention, op("/Constant_1", "Constant"))
    word = op("/embeddings/word_embeddings/Gather", "Gather", "embeddings.word_embeddings.weight", "input_ids")
    segment = op("/embeddings/token_type_embeddings/Gather", "Gather", "embeddings.token_type_embeddings.weight", "token_type_ids")
    position = nodes["/embeddings/Slice"]
    assert position.op == "Slice" and position.inputs[0] == "embeddings.position_ids"
    pos = op("/embeddings/position_embeddings/Gather", "Gather", "embeddings.position_embeddings.weight", *position.outputs)
    h = norm("/embeddings", op("/embeddings/Add_1", "Add", op("/embeddings/Add", "Add", word, segment), pos))
    for layer in range(6):
        root = "/encoder/layer." + str(layer)
        att = root + "/attention/self"
        q, k, v = (dense(att + "/" + role, h) for role in ("query", "key", "value"))
        q = op(att + "/Transpose_1", "Transpose", reshape(att, q, "_2"))
        k = op(att + "/Transpose_2", "Transpose", reshape(att, k, ""))
        v = op(att + "/Transpose", "Transpose", reshape(att, v, "_1"))
        score = op(att + "/MatMul", "MatMul", q, k)
        score = op(att + "/Div", "Div", score, op(att + "/Constant_12", "Constant"))
        p = op(att + "/Softmax", "Softmax", op(att + "/Add", "Add", score, mask))
        context = op(att + "/Transpose_3", "Transpose", op(att + "/MatMul_1", "MatMul", p, v))
        out = root + "/attention/output"
        proj = dense(out + "/dense", reshape(att, context, "_3"))
        h = norm(out, op(out + "/Add", "Add", proj, h))
        ff = dense(root + "/intermediate/dense", h)
        act = root + "/intermediate/intermediate_act_fn"
        gelu = op(act + "/Erf", "Erf", op(act + "/Div", "Div", ff, op(act + "/Constant", "Constant")))
        gelu = op(act + "/Add", "Add", gelu, op(act + "/Constant_1", "Constant"))
        gelu = op(act + "/Mul_1", "Mul", op(act + "/Mul", "Mul", ff, gelu), op(act + "/Constant_2", "Constant"))
        out = root + "/output"
        h = norm(out, op(out + "/Add", "Add", dense(out + "/dense", gelu), h))
    assert h == HIDDEN and len({r["weight"] for r in rows}) == len(rows) == 36
    return rows


def compare(a, b, bindings):
    src, target = trace(a), trace(b)
    assert (a.inputs, a.outputs) == (b.inputs, b.outputs), "different boundary types"
    assert len(src) == 637 and len(target) == 772
    assert bindings.keys() == a.tensors.keys() and len(bindings) == 102
    assert len({v["storage"] for v in bindings.values()}) == 102
    rows = bert(src, bindings)
    linear = {r["weight"] for r in rows}
    tables = {"embeddings." + t + "_embeddings.weight" for t in ("word", "token_type", "position")}
    expected_tensors = {}
    for w, (shape, dtype) in a.tensors.items():
        if w not in linear:
            assert bindings[w]["checkpoint_name"] == w and not bindings[w]["transposed"]
        if w in linear | tables:
            assert dtype == 1 and len(shape) == 2
            dims, quant = (shape[1:], 3) if w in linear else ((), 2)
            encoded, scale, zero = triple(w)
            expected_tensors.update({encoded: (shape, quant), scale: (dims, 1), zero: (dims, quant)})
        else:
            expected_tensors[w] = (shape, dtype)
    assert expected_tensors == b.tensors and len(b.tensors) == 180, "initializer roles"
    cast = src["/Cast"].attrs
    # AttributeProto(name="to", i=TensorProto.FLOAT, type=INT) from this opset-11 export.
    assert cast == (b"\x0a\x02to\x18\x01\xa0\x01\x02",)
    changed, unchanged = set(), set()
    for n in a.nodes:
        if n.op == "MatMul" and n.inputs[1] in linear:
            changed.update(integer_matmul(n, cast))
        elif n.op == "Gather" and n.inputs[0] in tables:
            changed.update(integer_gather(n))
        else:
            unchanged.add(n)
    assert len(unchanged) == 598 and len(changed) == 174
    for n in sorted(changed | unchanged):
        assert target.get(n.name) == n, "edge or attribute mismatch " + n.name
    assert set(target.values()) == changed | unchanged, "unaccounted target node"
    return dict(fp32_nodes=len(src), quantized_nodes=len(target), unchanged=len(unchanged),
                replacements=dict(Counter(n.op for n in changed)), replaced=39, layers=6,
                projections=rows, embeddings=sorted(tables), inputs=list(a.inputs), output=list(a.outputs),
                reachable=[len(src), len(target)], initializers=[len(a.tensors), len(b.tensors)],
                previous_report=REPORT, inference=False, admission=False)


def inputs(root):
    return read_graph(root / "fp32.onnx"), read_graph(root / "r30.onnx"), read_bindings(root / "evidence.zip")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("python3 -IB SCRIPT PINNED_INPUT_DIRECTORY")
    print(json.dumps(compare(*inputs(Path(sys.argv[1]))), sort_keys=True, indent=2))
