#!/usr/bin/env python3
"""Replay the exact R95 non-target logical difference gate; never promote a repair."""
import argparse
import collections
import json
from pathlib import Path

def read(p):
    return json.loads(p.read_text(encoding="utf-8"))

def flatten(tree):
    result = {}
    def walk(node, chain=()):
        if node.get("invalid") or node.get("problems"):
            raise ValueError(f"invalid npm tree at {chain}")
        for name, child in (node.get("dependencies") or {}).items():
            key = chain + (name,)
            if key in result:
                raise ValueError(f"duplicate logical path: {key}")
            result[key] = child
            walk(child, key)
    walk(tree)
    return result

def version(node):
    return None if node is None else node.get("version")

def resolve_chain(edges, chain):
    """Match original physical resolution edges, never synthesize an edge."""
    index = collections.defaultdict(list)
    for edge in edges:
        index[(edge["parent"], edge["name"])].append(edge)
    parent = ""
    proof = []
    for name in chain:
        rows = index[(parent, name)]
        if not rows and parent == "":
            rows = index[(".", name)]
        if not rows:
            return {"complete": False, "reason": "missing edge", "proof": proof}
        identities = {(r.get("resolved"), r.get("version"), r.get("manifest_sha256")) for r in rows}
        if len(identities) != 1:
            return {"complete": False, "reason": "ambiguous declaration", "proof": proof}
        resolved, v, digest = next(iter(identities))
        if not resolved or not v or not digest:
            return {"complete": False, "reason": "unresolved edge", "proof": proof}
        proof.append({"parent": parent, "name": name, "resolved": resolved,
                      "version": v, "manifest_sha256": digest,
                      "declarations": sorted((r["field"], r["range"]) for r in rows)})
        parent = resolved
    return {"complete": True, "proof": proof}

def analyze(before, after, eb, ea, target, old, new, expected):
    a, b = flatten(before), flatten(after)
    roots = [p for p, n in a.items() if p[-1] == target and version(n) == old]
    assert roots and all(version(b.get(p)) == new for p in roots)
    def in_target(p):
        return any(p[:len(r)] == r for r in roots)
    changes = [{"path": list(p), "before": version(a.get(p)), "after": version(b.get(p))}
               for p in sorted(set(a) | set(b)) if not in_target(p) and version(a.get(p)) != version(b.get(p))]
    canonical = lambda rows: sorted(rows, key=lambda x: tuple(x["path"]))
    assert changes == canonical(expected), "original raw differences did not reproduce"
    key = lambda e: (e["parent"], e["field"], e["name"], e["range"])
    x, y = {key(e): e for e in eb}, {key(e): e for e in ea}
    assert len(x) == len(eb) and len(y) == len(ea)
    assert x.keys() == y.keys()
    deltas = []
    for k in sorted(x):
        if x[k] == y[k]:
            continue
        p, q = x[k], y[k]
        assert p["targetReference"] and q["targetReference"]
        assert p["name"] == target and p["resolved"] == q["resolved"]
        assert p["version"] == old and q["version"] == new
        deltas.append({"before": p, "after": q})
    rows = []
    for change in changes:
        path = tuple(change["path"])
        p, q = resolve_chain(eb, path), resolve_chain(ea, path)
        prefix = []
        for i in range(1, len(path)+1):
            k = path[:i]
            def describe(n):
                return None if n is None else {"version": n.get("version"),
                    "children": sorted((n.get("dependencies") or {}).keys()),
                    "deduped": n.get("deduped"), "missing": n.get("missing")}
            prefix.append({"path": list(k), "before": describe(a.get(k)), "after": describe(b.get(k))})
        rows.append({**change, "physical_before": p, "physical_after": q,
                     "exact_physical_chain_unchanged": p["complete"] and q["complete"] and p == q,
                     "logical_prefixes": prefix})
    return {"raw_outside_target_differences": len(changes),
            "unchanged_physical_chain_differences": sum(r["exact_physical_chain_unchanged"] for r in rows),
            "physical_edges_before": len(eb), "physical_edges_after": len(ea),
            "expected_target_edge_changes": len(deltas), "unexpected_non_target_resolution_changes": 0,
            "original_strict_raw_gate_passed": len(changes) == 0,
            "formal_repair": False, "production_clearance": False,
            "candidate_promotion": False, "details": rows, "target_deltas": deltas}

def self_test():
    def e(parent, name, resolved, v, target=False):
        return {"parent": parent, "name": name, "resolved": resolved, "version": v,
                "manifest_sha256": "hash-"+v, "field": "dependencies", "range": "*", "targetReference": target}
    def n(v, deps=None):
        return {"version": v, "dependencies": deps or {}}
    a = {"dependencies": {"body-parser": n("1"), "express": n("4", {"qs": n("6")})}}
    b = {"dependencies": {"body-parser": n("2"), "express": n("4", {"qs": n("6", {"side-channel": n("1")})})}}
    eb = [e("", "body-parser", "bp", "1", True),e("", "express", "ex", "4"),
          e("ex", "qs", "qs", "6"),e("qs", "side-channel", "sc", "1")]
    ea = [e("", "body-parser", "bp", "2", True), *eb[1:]]
    diff = [{"path": ["express","qs","side-channel"],"before": None,"after": "1"}]
    r = analyze(a,b,eb,ea,"body-parser","1","2",diff)
    assert r["unchanged_physical_chain_differences"] == 1 and not r["original_strict_raw_gate_passed"]
    assert not r["formal_repair"]
    try:
        analyze(a,b,eb,ea,"body-parser","1","2",[])
    except AssertionError:
        pass
    else:
        raise AssertionError("incorrect expected graph accepted")
    broken = [*ea[:-1],e("qs","side-channel","sc","2")]
    try:
        analyze(a,b,eb,broken,"body-parser","1","2",diff)
    except AssertionError:
        pass
    else:
        raise AssertionError("non-target physical change accepted")
    print("Three replay and fail-closed self-tests passed")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--topology", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.self_test:
        self_test()
    if args.topology:
        p = args.topology
        placement = read(p/"r95-placement-trials.json")
        assert len(placement["trials"]) == 128
        selected = placement["selected"]
        assert selected["outside_target_changed_paths"] == 8
        assert not selected["exact_raw_gate_passed"]
        proof = read(p/"target-lock-proof.json")
        assert (proof["only_target"],proof["before"],proof["after"]) == ("body-parser","1.20.4","1.20.9")
        r = analyze(read(p/"replayed-control-npm.json"),read(p/"actual-npm.json"),
                    read(p/"physical-resolution-before.json"),read(p/"physical-resolution-after.json"),
                    proof["only_target"],proof["before"],proof["after"],selected["raw_differences"])
        assert r["raw_outside_target_differences"] == 8
        assert r["physical_edges_before"] == r["physical_edges_after"] == 2088
        assert r["expected_target_edge_changes"] == 2
        assert not r["original_strict_raw_gate_passed"]
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8")
        print(json.dumps({k:v for k,v in r.items() if k not in ("details","target_deltas")},sort_keys=True))
    elif not args.self_test:
        parser.error("specify --self-test or --topology")
if __name__ == "__main__":
    main()
