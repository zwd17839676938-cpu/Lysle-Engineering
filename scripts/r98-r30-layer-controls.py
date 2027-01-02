"""ONNX checker / ORT quantization controls on isolated in-memory metadata."""
from pathlib import Path
import runpy
import unittest

module = runpy.run_path(str(Path(__file__).with_name("r98-r30-layer-edges.py")))
Node, Graph, trace, compare = (module[k] for k in ("Node", "Graph", "trace", "compare"))
ATT = "/encoder/layer.0/attention/self/"
Q = ATT + "query/MatMul_quant"
K = ATT + "key/MatMul_quant"


def swap(graph, left, right, index):
    # Swap operands without losing any consumer, even for same-shaped matrices.
    n = {x.name: x for x in graph.nodes}
    a, b = n[left], n[right]
    assert a.inputs[index] != b.inputs[index]
    for x, y in ((a, b), (b, a)):
        items = list(x.inputs)
        items[index] = y.inputs[index]
        n[x.name] = x._replace(inputs=tuple(items))
    return graph._replace(nodes=list(n.values()))


class Topology(unittest.TestCase):
    # ONNX checker_test.py examples, without instantiating any ONNX objects.
    def test_duplicate_output(self):
        nodes = [Node("relu1", "Relu", ("X",), ("Z",)), Node("relu2", "Relu", ("Y",), ("Z",))]
        with self.assertRaisesRegex(AssertionError, "duplicate output"):
            trace(Graph(nodes, {}, ("X", "Y"), ("Z",)))

    def test_topological_order(self):
        nodes = [Node("n2", "Scale", ("Y",), ("Z",)), Node("n1", "Scale", ("X",), ("Y",))]
        with self.assertRaisesRegex(AssertionError, "out-of-order"):
            trace(Graph(nodes, {}, ("X",), ("Z",)))

    def test_missing_output(self):
        with self.assertRaisesRegex(AssertionError, "missing output"):
            trace(Graph([Node("relu", "Relu", ("X",), ("Y",))], {}, ("X",), ("Z",)))

    def test_unreachable(self):
        nodes = [Node("relu1", "Relu", ("X",), ("Z",)), Node("relu2", "Relu", ("X",), ("Y",))]
        with self.assertRaisesRegex(AssertionError, "unreachable node"):
            trace(Graph(nodes, {}, ("X",), ("Z",)))


class Roles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fp, cls.target, cls.names = module["inputs"](Path("."))

    def reject(self, changed):
        # An edge or attribute mismatch must fail even where the topology passes.
        trace(changed)
        with self.assertRaisesRegex(AssertionError, "edge or attribute mismatch"):
            compare(self.fp, changed, self.names)

    def test_weight(self):
        self.reject(swap(self.target, Q, K, 1))

    def test_weight_zero(self):
        self.reject(swap(self.target, Q, K, 3))

    def test_scale(self):
        self.reject(swap(self.target, Q + "_scales_mul", K + "_scales_mul", 1))

    def test_output_product(self):
        self.reject(swap(self.target, Q + "_output_scale_mul", K + "_output_scale_mul", 1))

    def test_table_scale(self):
        suffix = "/Gather_output_0_DequantizeLinear"
        self.reject(swap(self.target, "/embeddings/word_embeddings" + suffix,
                         "/embeddings/token_type_embeddings" + suffix, 1))

    def test_bias(self):
        self.reject(swap(self.target, ATT + "query/Add", ATT + "key/Add", 0))

    def test_cast_attribute(self):
        n = next(x for x in self.target.nodes if x.op == "Cast" and x.name != "/Cast")
        changed = n._replace(attrs=(n.attrs[0].replace(b"\x18\x01", b"\x18\x02"),))
        self.assertNotEqual(n, changed)
        self.reject(self.target._replace(nodes=[changed if x == n else x for x in self.target.nodes]))

    def test_checkpoint_role(self):
        rows = dict(self.names)
        q, k = [next(w for w, v in rows.items() if v["checkpoint_name"].endswith(s))
                for s in ("0.attention.self.query.weight", "0.attention.self.key.weight")]
        rows[q], rows[k] = rows[k], rows[q]
        with self.assertRaisesRegex(AssertionError, "checkpoint role"):
            compare(self.fp, self.target, rows)

    def test_source_projection(self):
        changed = swap(self.fp, ATT + "query/MatMul", ATT + "key/MatMul", 1)
        trace(changed)
        with self.assertRaisesRegex(AssertionError, "checkpoint role"):
            compare(changed, self.target, self.names)

    def test_boundary(self):
        changed = self.target._replace(outputs={"last_hidden_state": b""})
        with self.assertRaisesRegex(AssertionError, "different boundary types"):
            compare(self.fp, changed, self.names)


if __name__ == "__main__":
    unittest.main(verbosity=2)
