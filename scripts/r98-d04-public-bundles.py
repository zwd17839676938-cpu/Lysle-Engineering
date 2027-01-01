"""Read four public release subjects using cli/cli's getAttestations and getBundle.
Only store compressed public bundles, never response headers, bearer links or shell arguments.
Decode separately using the upstream snappy C API in the isolated reader.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def table(path, digest):
    content = Path(path).read_bytes()
    require(hashlib.sha256(content).hexdigest() == digest, "inventory digest")
    return [line.split("\t") for line in content.decode("ascii").splitlines()]


def download(item):
    # See cli/cli pkg/cmd/attestation/api/client.go. Use curl without a GitHub credential.
    url = item["bundle_url"]
    require(isinstance(url, str) and re.fullmatch(r"""[!-~]+""", url)
            and not set(url).intersection('"\\{}[]'), "unsupported link")
    u = urlsplit(url)
    require(u.scheme == "https" and u.netloc == "tmaproduction.blob.core.windows.net"
            and u.path.startswith("/") and not u.fragment, "unexpected public storage origin")
    cmd = ["curl", "-q", "--proto", "=https", "--silent", "--fail", "--globoff",
           "--connect-timeout", "10", "--max-time", "25", "--max-filesize", "2000000",
           "--write-out", "%{http_code}", "--config", "-"]
    res = subprocess.run(cmd, input=('url = "' + url + '"\n').encode(), capture_output=True, timeout=30)
    raw, code = res.stdout[:-3], res.stdout[-3:]
    print(json.dumps(dict(stage="public-download", curl_exit=res.returncode,
                          http=code.decode("ascii"), bytes=len(raw))), flush=True)
    require(res.returncode == 0 and code == b"200" and 0 < len(raw) <= 2000000, "bundle download failed")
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
        cmd = ["gh", "api", "--hostname", "github.com", "-X", "GET", path]
        res = subprocess.run(cmd, capture_output=True, timeout=24)
        require(res.returncode == 0, "public GitHub metadata lookup failed")
        bundles = json.loads(res.stdout)["attestations"]
        print(json.dumps(dict(repo=repo, file=name, sha256=sha, entries=len(bundles))), flush=True)
        require(0 < len(bundles) < 5, "unexpected inventory")
        for i, item in enumerate(bundles):
            data = download(item)
            out = root / (name + "." + str(i) + ".snappy")
            with out.open("xb") as handle:
                handle.write(data)
            print(json.dumps(dict(name=out.name, bytes=len(data), sha256=hashlib.sha256(data).hexdigest())),
                  flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("python3 -IB SCRIPT NEW_EMPTY_DIRECTORY")
    main(Path(sys.argv[1]))
