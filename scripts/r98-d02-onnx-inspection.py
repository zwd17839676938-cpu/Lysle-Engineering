"""R98 D02, pinned ModelAudit OnnxScanner tests. No inference or model admission.
Adapted from promptfoo/modelaudit tests/scanners/test_onnx_scanner.py,
MIT, Copyright (c) 2025 Promptfoo, Inc. See upstream/r98-d/modelaudit/LICENSE.
"""
import hashlib
import json
import sys
from importlib.metadata import version
from pathlib import Path

import onnx
from onnx import TensorProto, helper
from modelaudit.scanners.base import CheckStatus, IssueSeverity, INCONCLUSIVE_SCAN_OUTCOME
from modelaudit.scanners.onnx_scanner import OnnxScanner


def require(condition, label):
    if not condition:
        raise RuntimeError(label)


def create_onnx_model(path, *, custom=False, missing_external=False):
    # Upstream create_onnx_model and _make_external_tensor, restricted to
    # a Relu, a non-executable test domain, or a missing fixture sidecar.
    x = helper.make_tensor_value_info("input", TensorProto.FLOAT, [1])
    y = helper.make_tensor_value_info("output", TensorProto.FLOAT, [1])
    if custom:
        node = helper.make_node("CustomOp", ["input"], ["output"], domain="com.test", name="custom")
    else:
        node = helper.make_node("Relu", ["input"], ["output"], name="relu")
    if missing_external:
        tensor = TensorProto(name="W", data_type=TensorProto.FLOAT, dims=[1],
                             data_location=TensorProto.EXTERNAL)
        tensor.external_data.add(key="location", value="missing.bin")
    else:
        tensor = helper.make_tensor("W", TensorProto.FLOAT, [1], vals=[1.0])
    graph = helper.make_graph([node], "graph", [x], [y], initializer=[tensor])
    onnx.save(helper.make_model(graph), str(path))
    return path


def observe(label, path):
    require(OnnxScanner.can_handle(str(path)), "unsupported ONNX path")
    with path.open("rb") as f:
        identity = hashlib.file_digest(f, "sha256").hexdigest()
    result = OnnxScanner().scan(str(path))
    checks = [{"name": c.name, "status": c.status.value,
               "incomplete": bool((c.details or {}).get("analysis_incomplete")),
               "hash": (c.details or {}).get("sha256")}
              for c in result.checks]
    # Record the native result even if it did not meet the test expectation.
    print(json.dumps(dict(case=label, version=version("modelaudit"), sha256=identity,
                          size=path.stat().st_size, scanned=result.bytes_scanned,
                          success=result.success, errors=result.has_errors, checks=checks,
                          issues=[i.severity.value for i in result.issues],
                          parse=result.metadata.get("onnx_structure_parse"),
                          outcome=result.metadata.get("scan_outcome"),
                          reasons=result.metadata.get("scan_outcome_reasons", []),
                          inference=False, admission=False), sort_keys=True), flush=True)
    return result


def positive(label, path):
    result = observe(label, path)
    require(result.success and not result.has_errors, "incomplete scan")
    require(result.bytes_scanned == path.stat().st_size > 0, "byte coverage")
    require(not result.issues and result.metadata.get("scan_outcome") != INCONCLUSIVE_SCAN_OUTCOME,
            "scanner finding or incomplete result")
    require(result.metadata["onnx_structure_parse"]["parse_mode"] == "in_memory_model_proto",
            "unexpected parser")
    require(all(c.status == CheckStatus.PASSED and not (c.details or {}).get("analysis_incomplete")
                for c in result.checks), "check not passed")
    names = {c.name for c in result.checks}
    require({"ONNX Schema Validation", "File Integrity Hash"} <= names, "missing native checks")
    with path.open("rb") as f:
        expected = hashlib.file_digest(f, "sha256").hexdigest()
    require(any(c.name == "File Integrity Hash" and c.details.get("sha256") == expected
                for c in result.checks), "missing scanner digest")


def controls(folder):
    positive("relu", create_onnx_model(folder / "input.onnx"))
    other = folder / "unsupported.txt"
    other.write_text("fixture")
    require(not OnnxScanner.can_handle(str(other)), "unexpected format")
    print(json.dumps(dict(case="unsupported", can_handle=False, admission=False)), flush=True)

    custom = observe("custom", create_onnx_model(folder / "custom.onnx", custom=True))
    require(any("custom operator" in i.message.lower() for i in custom.issues), "custom operator")
    require(any(c.name == "Custom Operator Domain Check" and c.status == CheckStatus.FAILED
                for c in custom.checks), "domain check")

    external = observe("missing", create_onnx_model(folder / "external.onnx", missing_external=True))
    require(any(c.name == "External Data Reference Check" and c.severity == IssueSeverity.WARNING
                and "file may not be present" in c.message for c in external.checks), "sidecar")
    require(external.metadata.get("scan_outcome") == INCONCLUSIVE_SCAN_OUTCOME,
            "schema coverage unreported")

    for level in ["root", "nested"]:
        case = observe(level, folder / (level + ".onnx"))
        require(case.metadata.get("scan_outcome") == INCONCLUSIVE_SCAN_OUTCOME, "unknown coverage")
        require(case.metadata["onnx_structure_parse"]["unknown_field_bytes_discarded"] > 0,
                "unknown bytes not reported")
        require(any(c.name == "ONNX Structure Parse Coverage" and c.status == CheckStatus.FAILED
                    for c in case.checks), "unknown field check")


if __name__ == "__main__":
    mode, arg = sys.argv[1:]
    require(version("modelaudit") == "0.3.3", "scanner version")
    path = Path(arg)
    if mode == "controls":
        controls(path)
    elif mode == "observe":
        require(path.stat().st_size == 22972370, "size")
        with path.open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() ==
                    "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1",
                    "weight digest")
        positive("fixed-public-onnx", path)
    else:
        raise ValueError("unknown test mode")
