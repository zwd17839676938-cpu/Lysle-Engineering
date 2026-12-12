#!/usr/bin/env python3
"""Save exact existing Actions archives into an Owner-chosen private local directory.
Requires authenticated gh CLI. Never reads or stores credentials, changes repository
settings, retries denied endpoints, uploads artifacts or overwrites local files.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import zipfile

REPO = "zwd17839676938-cpu/Lysle-Engineering"
MANIFEST = pathlib.Path(__file__).resolve().parents[1] / "manifests/r55-owner-original-artifacts.json"

def verify(path, item):
    if path.stat().st_size != item["bytes"]:
        raise RuntimeError("archive size mismatch")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != item["sha256"]:
            raise RuntimeError("original Actions ZIP SHA256 mismatch")
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            raise RuntimeError("archive CRC check failed")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=pathlib.Path, help="existing private local directory controlled by Owner")
    parser.add_argument("--manifest-only", action="store_true", help="validate manifest and show required local space; no download")
    args = parser.parse_args()
    data = json.loads(MANIFEST.read_text())
    assert data["repository"] == REPO
    items = data["assets"]
    assert len(items) == 5 and len({x["id"] for x in items}) == 5
    for item in items:
        assert isinstance(item["id"], int) and item["id"] > 0
        assert item["bytes"] > 0 and re.fullmatch(r"[a-f0-9]{64}", item["sha256"])
        assert re.fullmatch(r"[A-Za-z0-9-]+", item["name"])
    total = sum(x["bytes"] for x in items)
    print("Five original ZIPs, total bytes:", total)
    if args.manifest_only:
        return
    root = args.destination.expanduser().resolve(strict=True)
    if not root.is_dir():
        raise RuntimeError("destination must be an existing private local directory")
    if os.name == "posix" and root.stat().st_mode & 0o077:
        raise RuntimeError("destination must not be accessible to group or other users")
    if shutil.which("gh") is None:
        raise RuntimeError("authenticated GitHub CLI required")
    if shutil.disk_usage(root).free < total:
        raise RuntimeError("insufficient free space for exact original archives")
    for item in items:
        target = root / (str(item["id"]) + "-" + item["name"] + ".zip")
        if target.is_symlink():
            raise RuntimeError("refusing symlink target")
        if target.exists():
            verify(target, item)
            print("Already present and independently verified:", target.name)
            continue
        fd, tmpname = tempfile.mkstemp(prefix=".lysle-r55-", dir=root)
        tmp = pathlib.Path(tmpname)
        try:
            with os.fdopen(fd, "wb") as out:
                # Official documented Actions download endpoint, using existing
                # authenticated gh account authorization. No alternate endpoint
                # or repeated denied request.
                subprocess.run(["gh", "api", "--method", "GET",
                    f"repos/{REPO}/actions/artifacts/{item['id']}/zip"],
                    stdout=out, check=True)
            verify(tmp, item)
            # Atomic publication of the verified local copy; fail if it exists.
            os.link(tmp, target)
            print("Verified local copy:", target.name)
        finally:
            tmp.unlink(missing_ok=True)
    print("All five original ZIP digests and CRCs verified locally.")

if __name__ == "__main__":
    main()
