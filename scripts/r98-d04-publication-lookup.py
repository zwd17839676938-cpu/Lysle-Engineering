"""R98 private observation of public GitHub publication metadata. No verification or grant.

Reuse D04 locked tables and gh's digest request. Never print headers, bundle URLs,
credentials, account data or an unrestricted response. The two controls concern
the public CLI release, not an identity for the 25 packages.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def table(path, digest):
    content = Path(path).read_bytes()
    require(hashlib.sha256(content).hexdigest() == digest, "inventory digest")
    return [line.split("\t") for line in content.decode("ascii").splitlines()]


def subjects():
    root = Path(__file__).resolve().parents[1] / "manifests"
    pairs = table(root / "r98-d04-onnx-inspection.tsv",
                  "2705586897ae4a01160191eab9f388bcabb158942d2d373600a4a0f4e6e49aab")
    origins = table(root / "r98-d04-publisher-repositories.tsv",
                    "78a6c3a3168054cd059acf481b9a4256aaebd71aa9ea4d764f8808fb9644efca")
    scopes = table(root / "r98-d04-publication-scopes.tsv",
                   "c09f7605ccfae10127d4f5aa99437fdb3ac382fc4f020f325de9f5413a3a9d55")
    require(len(pairs) == len(origins) == 83 and len(scopes) == 25, "inventory")
    absent = [row for row, proof in zip(pairs, origins, strict=True) if proof[2] == "none"]
    require([p[:2] for p in pairs] == [p[:2] for p in origins], "proof order")
    by_repo = {}
    for row, mapping in zip(absent, scopes, strict=True):
        require(row[:2] == mapping[:2], "missing subject version")
        for repo in mapping[2].split(","):
            require(re.fullmatch(r"[a-z0-9_.-]+/[a-z0-9_.-]+", repo), "repository")
            by_repo.setdefault(repo, []).extend([(row[2], row[4]), (row[5], row[7])])
    require(len(by_repo) == 25 and sum(map(len, by_repo.values())) == 52, "scope count")
    require(len({h for values in by_repo.values() for _, h in values}) == 50, "unique digests")
    return by_repo


def classify(repo, digest, rc, response):
    # gh api --include, read only status, pagination flag and an allowlist of fields.
    head, sep, raw = response.replace(b"\r\n", b"\n").partition(b"\n\n")
    if not sep or not re.match(rb"HTTP/[0-9.]+ [1-5][0-9]{2}\b", head):
        return dict(http=None, result="transport")
    code = int(head.split()[1])
    record = dict(http=code, body_bytes=len(raw), body_sha256=hashlib.sha256(raw).hexdigest())
    if code != 200 or rc:
        kind = {401: "authentication", 403: "forbidden", 404: "not_found_unresolved", 429: "limited"}
        if code == 403 and re.search(rb"(?im)^x-ratelimit-remaining:\s*0$", head):
            return dict(record, result="limited")
        return dict(record, result=kind.get(code, "query_failed"))
    try:
        data = json.loads(raw)
    except (ValueError, UnicodeError):
        return dict(record, result="malformed")
    if not isinstance(data, dict):
        return dict(record, result="malformed")
    if not digest:
        name = data.get("full_name")
        if isinstance(name, str) and name.lower() == repo and data.get("visibility") == "public":
            return dict(record, result="public", archived=data.get("archived") is True)
        return dict(record, result="repository_unconfirmed")
    rows = data.get("attestations")
    if not isinstance(rows, list) or not all(isinstance(x, dict) and (x.get("bundle_url") or
                                                                   x.get("bundle")) for x in rows):
        return dict(record, result="malformed")
    if re.search(rb'(?im)^link:.*rel="next"', head):
        return dict(record, result="more_pages", records_seen=len(rows))
    return dict(record, result="listed_unverified" if rows else "empty", records_seen=len(rows))


def observe(repo, file=None, digest=None):
    path = "repos/" + repo
    if digest:
        require(re.fullmatch("[a-f0-9]{64}", digest), "subject")
        path += "/attestations/sha256:" + digest + "?per_page=100"
    command = ["gh", "api", "--hostname", "github.com", "-i", "-X", "GET", path]
    try:
        run = subprocess.run(command, timeout=20, capture_output=True)
        item = dict(classify(repo, digest, run.returncode, run.stdout), exit=run.returncode)
    except subprocess.TimeoutExpired:
        item = dict(http=None, result="timeout", exit=None)
    print(json.dumps(dict(repo=repo, file=file, sha256=digest, **item), sort_keys=True), flush=True)
    if item["result"] in {"limited", "authentication"}:
        raise SystemExit(1)
    return item


def main():
    by_repo = subjects()
    pos = observe("cli/cli", "gh_2.108.0_linux_amd64.tar.gz",
                  "09e70fd99387e52be0194131aafbac111d3404970ccc0a936f77654bba5f691e")
    neg = observe("cli/cli", "empty-control", hashlib.sha256(b"").hexdigest())
    require(pos["result"] == "listed_unverified" and neg["result"] == "empty", "endpoint controls")
    counts = Counter()
    for repo, files in by_repo.items():
        if observe(repo)["result"] != "public":
            counts["repository_unconfirmed"] += len(files)
            continue
        for file, digest in files:
            counts[observe(repo, file, digest)["result"]] += 1
    print(json.dumps(dict(subjects=50, lookups=sum(counts.values()), outcomes=counts,
                          admission=False, signatures_verified=0, production=False), sort_keys=True))
    if set(counts) - {"listed_unverified", "empty", "not_found_unresolved"}:
        return 1
    return 3  # missing PyPI evidence remains outstanding even when an alternative is listed


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("use python3 -IB without arguments")
    raise SystemExit(main())
