"""R98 read only the embedded Sigstore envelopes from the GitHub API. No blob storage access."""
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


def inline(item):
    data = item.get("bundle")
    require(isinstance(data, dict) and set(data) == {"mediaType", "verificationMaterial", "dsseEnvelope"},
            "embedded DSSE bundle required")
    require(data["mediaType"] == "application/vnd.dev.sigstore.bundle.v0.3+json", "bundle version")
    raw = json.dumps(data, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    require(0 < len(raw) <= 2000000, "bundle size")
    return raw


def main(root):
    require(root.is_dir() and not root.is_symlink() and not list(root.iterdir()), "empty output directory")
    lock = Path(__file__).resolve().parents[1] / "manifests/r98-d04-public-bundle-subjects.tsv"
    rows = table(lock, "a7cd2a985d8a3bc4b46d217e5000de7cb8dcbe9227771ab5d022d2f727d4ef87")
    require(len(rows) == 4, "fixed subject list")
    for repo, name, _, sha in rows:
        require(repo in {"pydantic/pydantic", "promptfoo/modelaudit"}, "repository")
        require(re.fullmatch("[a-f0-9]{64}", sha) and Path(name).name == name, "digest or filename")
        path = "repos/" + repo + "/attestations/sha256:" + sha + "?per_page=100"
        cmd = ["gh", "api", "--hostname", "github.com", "-X", "GET",
               "-H", "X-GitHub-Api-Version: 2022-11-28", path]
        res = subprocess.run(cmd, capture_output=True, timeout=24)
        require(res.returncode == 0, "public GitHub metadata lookup failed")
        bundles = json.loads(res.stdout)["attestations"]
        print(json.dumps(dict(repo=repo, file=name, sha256=sha, entries=len(bundles))), flush=True)
        require(0 < len(bundles) < 5, "unexpected inventory")
        for i, item in enumerate(bundles):
            data = inline(item)
            out = root / (name + "." + str(i) + ".sigstore.json")
            with out.open("xb") as handle:
                handle.write(data)
            print(json.dumps(dict(name=out.name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())),
                  flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("python3 -IB SCRIPT NEW_EMPTY_DIRECTORY")
    main(Path(sys.argv[1]))
