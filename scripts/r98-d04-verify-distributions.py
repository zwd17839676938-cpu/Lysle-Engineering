"""Private offline PEP 740 observations. Only pypi-attestations verifies signatures.

Adapted from the existing OpenBLAS attestation workflow and the D04 public wheel
inventory. A successful command on an observed identity is not an authorization.
An inventory containing missing proofs must never return a complete result.
"""
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def table(path, digest):
    content = Path(path).read_bytes()
    require(hashlib.sha256(content).hexdigest() == digest, "inventory digest")
    return [line.split("\t") for line in content.decode("ascii").splitlines()]


def checked(path, size, expected):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size == int(size), "file type or size")
    with path.open("rb") as f:
        require(hashlib.file_digest(f, "sha256").hexdigest() == expected, "file digest")


def verify(path, proof, flag, value, label):
    command = [sys.executable, "-IB", "-m", "pypi_attestations", "verify", "pypi", "--offline",
               flag, value, "--provenance-file", proof, path]
    result = subprocess.run(command, capture_output=True, timeout=30)
    print(json.dumps(dict(case=label, file=path.name, exit=result.returncode,
                          stdout=result.stdout.decode(), stderr=result.stderr.decode())), file=sys.stderr, flush=True)
    text = (result.stdout + result.stderr).decode()
    return result.returncode, text


def controls(path, proof):
    # Use the same-name disposable copy and the same wrong repository as
    # r98-model-security-d04-openblas-attestation-and-repair.yml.
    with TemporaryDirectory() as tmp:
        bad = Path(tmp) / path.name
        with bad.open("xb") as f:
            f.write(path.read_bytes())
            f.write(b"X")
        rc, text = verify(bad, proof, "--repository", "https://github.com/promptfoo/modelaudit", "changed")
        require(rc == 1 and any(k in text.lower() for k in ("digest", "hash", "sha256", "subject")),
                "changed artifact not rejected for digest")
        rc, text = verify(path, proof, "--repository", "https://github.com/numpy/numpy", "wrong_repository")
        require(rc == 1 and "provenance was signed by repository" in text, "wrong repository not rejected")
    print(json.dumps(dict(changed=1, wrong_repository=1, admission=False)))


def main(mode):
    require(mode in ("controls", "observe"), "mode")
    require(version("pypi-attestations") == "0.0.32" and version("sigstore") == "4.6.0", "verifier")
    pairs = table("/pairs.tsv", "2705586897ae4a01160191eab9f388bcabb158942d2d373600a4a0f4e6e49aab")
    origins = table("/publishers.tsv", "78a6c3a3168054cd059acf481b9a4256aaebd71aa9ea4d764f8808fb9644efca")
    require(len(pairs) == len(origins) == 83, "lock count")
    missing = failures = passed = 0
    for row, evidence in zip(pairs, origins, strict=True):
        p, v, w, wz, wh, s, sz, sh = row
        name, release, issuer, repo, wd, sd = evidence
        require((name, release) == (p, v), "version")
        if mode == "controls" and p != "modelaudit_picklescan":
            continue
        for group, f, size, sha, proof_hash in [("wheels", w, wz, wh, wd), ("sdists", s, sz, sh, sd)]:
            path = Path("/") / group / f
            proof = Path("/proofs") / (f + ".json")
            checked(path, size, sha)
            require(proof.is_file() and not proof.is_symlink() and 0 < proof.stat().st_size <= 3000000,
                    "proof file")
            raw = proof.read_bytes()
            require(hashlib.sha256(raw).hexdigest() == proof_hash, "publisher response changed")
            data = json.loads(raw)
            result = dict(project=p, version=v, group=group, issuer=issuer, authorized=False)
            if issuer == "none":
                require(data == {"message": "No provenance available for " + f}, "unexpected absence")
                missing += 1
                result.update(proof="absent", verified=False, exit=None)
            else:
                bundle, = data["attestation_bundles"]
                require(len(bundle["attestations"]) == 1 and bundle["publisher"]["kind"] == issuer,
                        "attestation inventory")
                if mode == "controls":
                    controls(path, proof)
                    checked(path, size, sha)
                    return
                if issuer == "GitHub":
                    flag, value = "--repository", "https://github.com/" + repo
                elif issuer == "Google":
                    # The service account is a statement from this exact public
                    # bundle, not an independent approval or a login credential.
                    flag, value = "--gcp-service-account", bundle["publisher"]["email"]
                else:
                    raise RuntimeError("unsupported publisher")
                rc, text = verify(path, proof, flag, value, "original")
                good = rc == 0 and ("OK: " + f) in text.splitlines()
                checked(path, size, sha)
                passed += int(good)
                failures += int(not good)
                result.update(proof="present", verified=good, exit=rc)
            print(json.dumps(result, sort_keys=True), flush=True)
    require(mode == "observe" and passed + missing + failures == 166, "inventory incomplete")
    print(json.dumps(dict(verified=passed, missing=missing, failures=failures,
                          production=False, approval=False)), flush=True)
    if failures:
        raise SystemExit(1)
    if missing:
        raise SystemExit(3)


if __name__ == "__main__":
    main(sys.argv[1])
