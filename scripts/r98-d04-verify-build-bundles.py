"""D04 private replay of the public GitHub DSSE bundles. No network or signing.

Adapt sigstore-python's CLI verification path and pypi-attestations' subject
check. The pinned public runs and their final results are observations only.
"""
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys

from sigstore import dsse
from sigstore.errors import VerificationError
from sigstore.models import Bundle
from sigstore.verify import Verifier, policy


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


def source(row):
    repo, number, path, ref, commit, run, attempt = row
    url = "https://github.com/" + repo
    signer = url + "/" + path + "@" + ref
    invocation = url + "/actions/runs/" + run + "/attempts/" + attempt
    identity = policy.AllOf([
        policy.Identity(identity=signer, issuer="https://token.actions.githubusercontent.com"),
        policy.OIDCBuildSignerURI(signer), policy.OIDCBuildSignerDigest(commit),
        policy.OIDCSourceRepositoryURI(url), policy.OIDCSourceRepositoryIdentifier(number),
        policy.OIDCSourceRepositoryRef(ref), policy.OIDCSourceRepositoryDigest(commit),
        policy.OIDCBuildConfigURI(signer), policy.OIDCBuildConfigDigest(commit),
        policy.OIDCRunInvocationURI(invocation), policy.OIDCRunnerEnvironment("github-hosted"),
        policy.OIDCSourceRepositoryVisibility("public"),
    ])
    return url, signer, invocation, identity


def verify(verifier, blob, row):
    url, signer, invocation, identity = source(row)
    kind, body = verifier.verify_dsse(bundle=Bundle.from_json(blob), policy=identity)
    require(kind == "application/vnd.in-toto+json", "statement type")
    dsse.Statement(body)  # Sigstore schema validation on the verified bytes only
    obj = json.loads(body)
    require(obj["predicateType"] == "https://slsa.dev/provenance/v1", "SLSA type")
    _, number, path, ref, commit, _, _ = row
    definition = obj["predicate"]["buildDefinition"]
    require(definition["buildType"] == "https://actions.github.io/buildtypes/workflow/v1", "build type")
    require(definition["externalParameters"]["workflow"] ==
            dict(path=path, repository=url, ref=ref), "workflow")
    gh = definition["internalParameters"]["github"]
    require(gh["repository_id"] == number and gh["runner_environment"] == "github-hosted", "runner")
    dep, = definition["resolvedDependencies"]
    require(dep == dict(uri="git+" + url + "@" + ref, digest={"gitCommit": commit}), "source commit")
    run = obj["predicate"]["runDetails"]
    require(run["builder"]["id"] == signer and run["metadata"]["invocationId"] == invocation, "build run")
    return obj["subject"]


def match(subjects, name, digest):
    selected = [s for s in subjects if s["name"] == name]
    require(len(selected) == 1, "unique subject name")
    require(selected[0]["digest"]["sha256"] == digest, "signed subject digest")


def refused(fn, exc, message):
    try:
        fn()
    except exc as err:
        require(message in str(err), "unexpected rejection: " + str(err))
        return
    raise RuntimeError("negative control accepted")


def main():
    require(version("sigstore") == "4.6.0", "verifier version")
    files = table("/pairs.tsv", "a7cd2a985d8a3bc4b46d217e5000de7cb8dcbe9227771ab5d022d2f727d4ef87")
    runs = table("/publishers.tsv", "2924f748cf1cf6695a2e1dac55d0c7977a48adceec60249c693cd4a8253530d3")
    workflows = {r[0]: r for r in runs}
    verifier = Verifier.production(offline=True)
    cache = {}
    for repo, name, size, digest in files:
        row = workflows[repo]
        path = Path("/wheels" if name.endswith(".whl") else "/sdists") / name
        checked(path, size, digest)
        inputs = list(Path("/proofs").glob(name + ".*.sigstore.json"))
        require(len(inputs) == 1 and inputs[0].name == name + ".0.sigstore.json", "exact bundle")
        bundle, = inputs
        require(bundle.is_file() and not bundle.is_symlink() and 0 < bundle.stat().st_size <= 2000000,
                "bundle size")
        blob = bundle.read_bytes()
        sha = hashlib.sha256(blob).hexdigest()
        key = (repo, sha)
        fresh = key not in cache
        if fresh:
            cache[key] = verify(verifier, blob, row)
        subjects = cache[key]
        match(subjects, name, digest)
        print(json.dumps(dict(file=name, sha256=digest, bundle=sha, run=int(row[5]), subjects=len(subjects),
                              verified=True, new_signature_check=fresh, admission=False)), flush=True)
        if fresh:
            other, = [r for r in runs if r[0] != repo]
            refused(lambda: verify(verifier, blob, other), VerificationError, "SANs do not match")
        modified = hashlib.sha256(path.read_bytes() + b"X").hexdigest()
        refused(lambda: match(subjects, name, modified), RuntimeError, "signed subject digest")
        refused(lambda: match(subjects, name + ".other", digest), RuntimeError, "unique subject name")
        refused(lambda: match(subjects + subjects, name, digest), RuntimeError, "unique subject name")
        checked(path, size, digest)
        print(json.dumps(dict(file=name, changed_digest_refused=True, missing_name_refused=True,
                              duplicate_name_refused=True, wrong_workflow_refused=fresh)), flush=True)
    require(len(files) == 4 and len(cache) == 3, "envelope inventory")
    print(json.dumps(dict(subjects=len(files), distinct_verified_envelopes=len(cache),
                          refusals=3 * len(files) + len(cache), admission=False, production=False)))


if __name__ == "__main__":
    if sys.argv[1:] != ["bundles"]:
        raise SystemExit("use the offline D04 verifier in bundles mode")
    main()
