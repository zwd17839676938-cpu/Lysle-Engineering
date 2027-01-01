"""Static observations only, adapted from the pinned ModelAudit scanner tests.
MIT, Copyright (c) 2025 Promptfoo, Inc. See upstream/r98-d/modelaudit/LICENSE.
No model loader, inference, membership audit of real data or artifact admission.
"""
from collections import Counter
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import struct
import sys

from modelaudit.scanners.base import CheckStatus, INCONCLUSIVE_SCAN_OUTCOME, IssueSeverity
from modelaudit.scanners.gguf_scanner import GGUF_PARSE_INCONCLUSIVE_REASON, GgufScanner
from modelaudit.scanners.tokenizer_privacy_scanner import TokenizerPrivacyScanner
from modelaudit.utils.tokenizer_audit import TOKENIZER_AUDIT_CHECK


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def observe(label, scanner, path):
    require(scanner.can_handle(str(path)), "unsupported input")
    result = scanner.scan(str(path))
    meta = result.metadata
    # Omit all text from the inputs, findings, sample tokens and tensor contents.
    detail = {k: meta[k] for k in ("version", "n_tensors", "n_kv", "tensor_count_reported",
                                   "tensor_metadata_truncated") if k in meta}
    for check in result.checks:
        if check.name == "Tokenizer Privacy" and "entries_examined" in (check.details or {}):
            detail["entries_examined"] = check.details["entries_examined"]
    print(json.dumps(dict(case=label, tool=version("modelaudit"), bytes=path.stat().st_size,
                          scanner_bytes=result.bytes_scanned, success=result.success,
                          errors=result.has_errors, incomplete=meta.get("analysis_incomplete", False),
                          outcome=meta.get("scan_outcome"), reasons=meta.get("scan_outcome_reasons", []),
                          checks=Counter(c.status.value for c in result.checks),
                          issues=Counter(i.severity.value for i in result.issues), fields=detail,
                          inference=False, admission=False), sort_keys=True), flush=True)
    return result


def positive(result):
    require(result.success and not result.has_errors, "incomplete scan")
    require(not result.issues and not result.metadata.get("analysis_incomplete") and
            result.metadata.get("scan_outcome") != INCONCLUSIVE_SCAN_OUTCOME, "review required")
    require(result.checks and all(c.status == CheckStatus.PASSED and
            not (c.details or {}).get("analysis_incomplete") for c in result.checks), "check not passed")


def controls(root):
    # _write_gguf_v3_header, _write_minimal_gguf and test_gguf_truncated_metadata_returns_exit2
    valid = root / "minimal.gguf"
    valid.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, 0))
    positive(observe("minimal", GgufScanner(), valid))
    short = root / "truncated_metadata.gguf"
    short.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, 5))
    result = observe("short", GgufScanner(), short)
    require(not result.success and not result.has_errors and
            any(i.severity == IssueSeverity.INFO for i in result.issues) and
            GGUF_PARSE_INCONCLUSIVE_REASON in result.metadata["scan_outcome_reasons"],
            "truncation was not refused")
    # Use only innocuous vocabulary from test_near_matches_and_unrelated_metadata...
    pieces = ["<unk>", "▁immunohistochemistry", ".translatesAutoresizingMaskIntoConstraints"]
    target = root / "tokenizer.json"
    target.write_text(json.dumps({"model": {"type": "Unigram",
                                           "vocab": [[p, -1.0] for p in pieces]}}))
    result = observe("unigram", TokenizerPrivacyScanner(), target)
    positive(result)
    check, = [c for c in result.checks if c.name == "Tokenizer Privacy"]
    require(check.details["entries_examined"] == len(pieces), "unigram coverage")
    # test_unreadable_reference_keeps_existing_indicators_without_partial_score
    sample = root / "sample.vocab"
    sample.write_text("alpha\t-1\n")
    missing = root / "absent.vocab"
    scanner = TokenizerPrivacyScanner({"tokenizer_audit": (sample, missing)})
    result = observe("missing_reference", scanner, sample)
    audit, = [c for c in result.checks if c.name == TOKENIZER_AUDIT_CHECK]
    require(not result.success and result.metadata["analysis_incomplete"] and
            audit.status == CheckStatus.FAILED and "score" not in audit.details and
            audit.details["scan_outcome_reason"] == "tokenizer_audit_incomplete", "partial audit")


def inspect(kind):
    if kind == "gguf":
        path, scanner = Path("/input/model.gguf"), GgufScanner()
        size = 428970080
        sha = "da2572f16c06133561ce56accaa822216f2391ef4d37fba427801cd6736417d4"
    elif kind == "tokenizer":
        path, scanner = Path("/input/tokenizer.json"), TokenizerPrivacyScanner()
        size = 711661
        sha = "da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0"
    else:
        raise ValueError("mode")

    def identity():
        require(path.is_file() and not path.is_symlink() and path.stat().st_size == size, "size")
        with path.open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == sha, "input digest")

    identity()
    try:
        result = observe(kind, scanner, path)
    finally:
        identity()
    positive(result)
    if kind == "gguf":
        m = result.metadata
        require((m["version"], m["n_kv"], m["n_tensors"], m["tensor_count_reported"]) ==
                (3, 34, 311, 311) and not m.get("tensor_metadata_truncated"), "descriptor count")
        require(any(c.name == "File Integrity Hash" and (c.details or {}).get("sha256") == sha
                    for c in result.checks), "native file identity")
        # In this version bytes_scanned records a parser cursor, not tensor coverage.
        require(0 < result.bytes_scanned <= size, "parser position")
    else:
        check, = [c for c in result.checks if c.name == "Tokenizer Privacy"]
        require(result.bytes_scanned == size and check.details["entries_examined"] == 30527,
                "WordPiece vocabulary and added tokens")


if __name__ == "__main__":
    require(version("modelaudit") == "0.3.3", "scanner version")
    if sys.argv[1] == "controls":
        controls(Path("/tmp"))
    else:
        inspect(sys.argv[1])
