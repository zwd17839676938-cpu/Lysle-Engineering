"""Replay R98 D06 test evidence only. Supply the retained 17472617348 ZIP,
the new ZIP, its independent GitHub SHA256 and the tested Git commit.
For the ordered tests append --ordered. No service or archived executable
is started. See the corresponding origins.
"""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
from zipfile import ZipFile


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def material(path, expected):
    # Same digest, member uniqueness and CRC checks as D04 private staging.
    path = Path(path)
    assert path.stat().st_size <= 5_000_000
    with path.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == expected
        with ZipFile(f) as z:
            assert len(set(z.namelist())) == len(z.namelist())
            assert sum(i.file_size for i in z.infolist()) <= 32_000_000
            assert z.testzip() is None
            files = {p: z.read(p) for p in z.namelist()}
    index = inventory(files.pop("SHA256SUMS"))
    assert index == {p: sha(b) for p, b in files.items()}
    return files


def inventory(raw):
    out = {}
    for line in raw.decode().splitlines():
        digest, name = line.split("  ", 1)
        name = name.removeprefix("./")
        assert re.fullmatch("[a-f0-9]{64}", digest) and name not in out
        assert ".." not in PurePosixPath(name).parts
        out[name] = digest
    return out


def original(path):
    name = "scripts/r98-d06-live/" + path
    return subprocess.check_output(["git", "show", commit + ":" + name], cwd=repo)


def control_hash(name):
    if ordered:
        return generated[name]
    return sha(original(name))


def verify_signature(payload, signature, good=True):
    with tempfile.TemporaryDirectory() as d:
        for name, blob in {"key": files["fixture-public.pem"], "input": payload, "sig": signature}.items():
            Path(d, name).write_bytes(blob)
        result = subprocess.run(
            ["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", "key",
             "-rawin", "-in", "input", "-sigfile", "sig"], cwd=d,
            timeout=10, capture_output=True
        )
        if good:
            assert result.returncode == 0 and result.stdout.strip() == b"Signature Verified Successfully"
        else:
            assert result.returncode == 1 and result.stdout.strip() == b"Signature Verification Failure"


def check_manifest():
    manifest = files["fixture-files.sha256"]
    verify_signature(manifest, files["fixture-manifest.sig"])
    old = inventory(earlier["fixture-files.sha256"])
    assert len(old) == 85 and old["test.cjs"] == sha(earlier["adapter.cjs"])
    assert earlier["adapter.cjs"] == files["earlier.cjs"]
    old["test.cjs"] = sha(original("test.cjs"))
    assert files["test.cjs"] == original("test.cjs")
    base = "/run/r98-d06-native-gate/"
    full = {"/opt/r98-d05-systemd/component/" + p: h for p, h in old.items()}
    full.update({
        "/usr/local/bin/node": inventory(earlier["node-binary.sha256"])["/usr/local/bin/node"],
        base + "opa": "eb9f15fa31dcef64b0becae753dbd3e27ec6fe7641748614d4ea7903af50bd1c",
        base + "check.sh": control_hash("check.sh"),
        base + "condition.sh": sha(earlier["condition.sh"]),
        base + "policy.rego": sha(earlier["fixture-policy.rego"]),
    })
    assert sha(files["check.sh"]) == control_hash("check.sh")
    for f in ("condition.sh", "fixture-policy.rego", "fixture-graph.json"):
        assert files[f] == earlier[f]
    for f in unit_files:
        name = "r98-d06-" + f
        assert sha(files["units/" + name]) == control_hash(name)
        full["/run/systemd/system/" + name] = control_hash(name)
    assert inventory(manifest) == full
    assert json.loads(files["data.json"]) == {"fixture": {"expected_digest": sha(manifest)}}
    expected = json.loads(earlier["positive.json"])
    expected.update(payload=manifest.decode(), approved_digest=sha(manifest))
    states = dict(allow={}, revoked={"revoked": True}, **{
        "no-official": {"official_scan": False}, "invalid-signature": {},
        "engine-error": {}, "wrong-digest": {"payload": "different-test-input"}
    })
    for state, diff in states.items():
        request = "states/" + state + "/request."
        payload = files[request + "json"]
        verify_signature(payload, files[request + "sig"], state != "invalid-signature")
        if state == "engine-error":
            assert payload == b"{\n"
        else:
            assert json.loads(payload) == {**expected, **diff}
    protected = {base + p: sha(b) for p, b in files.items() if p.startswith("states/") or p in
                 ("fixture-files.sha256", "fixture-public.pem", "fixture-manifest.sig", "data.json")}
    assert inventory(files["protected.sha256"]) == protected
    return len(full)


def journal(unit):
    for line in files["journal/r98-d06-" + unit + ".jsonl"].splitlines():
        record = json.loads(line)
        record["t"] = int(record["t"])
        if record["unit"] == "init.scope":
            continue
        assert record["unit"] == "r98-d06-" + unit
        yield record


def single(rows):
    item, = rows
    return item


def text(name):
    return files[name].decode().strip()


ordered = sys.argv[5:] == ["--ordered"]
if not __debug__ or not (len(sys.argv) == 5 or ordered):
    raise SystemExit("usage: python3 -IB r98-d06-live-readback.py ORIGINAL NEW SHA256 COMMIT [--ordered]")
repo = Path(__file__).resolve().parents[1]
first, second, digest, commit = sys.argv[1:5]
assert re.fullmatch("[a-f0-9]{40}", commit)
earlier = material(first, "527de40dd024a0befa0eccf5212b476ad9e22c021c71941d25692af43f8dbff3")
files = material(second, digest)
assert text("commit.txt") == commit
unit_files = ["review.path", "review.timer", "worker.service", "review@.service", "stop@.service"]
if ordered:
    source = subprocess.check_output(
        ["git", "show", commit + ":manifests/r98-d06-ordered-origins.json"], cwd=repo)
    pins = json.loads(source)["generated"]
    generated = {p["file"]: p["sha256"] for p in pins}
    unit_files += ["publish.service", "nested.service", "withdraw.service"]
    assert len(generated) == len(pins) == 10 and generated["test.cjs"] == sha(original("test.cjs"))
manifest_files = check_manifest()
workers = list(journal("worker.service"))
reviews = []
stops = []
for name in ("entry", "path", "timer"):
    reviews.extend(journal("review@" + name + ".service"))
    stops.extend(journal("stop@" + name + ".service"))
reviews.sort(key=lambda r: r["t"])
markers = [x for x in reviews if x["msg"].startswith("review-start ")]
term = [x for x in workers if x["msg"].startswith("termination ")]
events = [x for x in workers if x["msg"].startswith('{"pid":')]
sessions = 6 if ordered else 8
assert len(term) == len({x["invocation"] for x in term}) == sessions
assert {x["invocation"] for x in term} == {x["invocation"] for x in events}
assert len({x["uid"] for x in workers}) == len({x["uid"] for x in reviews}) == 1
assert workers[0]["uid"] != reviews[0]["uid"]
assert all(int(r["uid"]) not in (0, 65534) for r in workers + reviews + stops)
assert len({x["invocation"] for x in markers}) == len(markers)
assert all(x["uid"] == reviews[0]["uid"] for x in stops)

def review(marker, source, state, expected):
    rid = marker["invocation"]
    service = "r98-d06-review@" + source + ".service"
    trigger = "manual" if source == "entry" else "r98-d06-review." + source
    assert marker["unit"] == service
    assert marker["msg"] == f"review-start {rid} {trigger} {state} {marker['uid']}"
    stream = [r for r in reviews if r["invocation"] == rid]
    messages = [r["msg"] for r in stream]
    assert all(r["unit"] == service for r in stream)
    if state == "invalid-signature":
        assert not any(s.startswith("gate-decision=") for s in messages)
        assert "request-verified" not in messages
    else:
        assert messages.count("Signature Verified Successfully") == 2
        assert messages.count("fixture-verified") == messages.count("request-verified") == 1
        assert [s for s in messages if s.startswith("gate-decision=")] == [expected]
    decision = single(r["t"] for r in stream if r["msg"] == expected)
    handlers = [r for r in stops if rid in r["msg"]]
    if state == "allow":
        assert not handlers
    else:
        handler = single(handlers)
        assert handler["unit"] == f"r98-d06-stop@{source}.service"
        assert handler["msg"] == f"stop-after {service} {rid} exit-code 1"
        assert handler["t"] > decision
    return decision


def ordered_observations():
    opened = [x for x in reviews if x["msg"].startswith("opening ")]
    moves = sorted((r for name in ("publish", "nested", "withdraw")
                    for r in journal(name + ".service")), key=lambda r: r["t"])
    ready = [r for r in moves if r["msg"] == "publication-ready " + r["invocation"]]
    assert len({r["invocation"] for r in moves}) == len(ready) == 6
    assert len(opened) == len({r["invocation"] for r in opened}) == 17
    assert len(markers) == 15 and len(stops) == 10
    assert len({r["invocation"] for r in stops}) == 10
    assert all(r["uid"] == "0" for r in moves)
    steps = iter(opened)
    publications = iter(ready)

    def inspect(source, state):
        opened_at = next(steps)
        rid = opened_at["invocation"]
        trigger = "manual" if source == "entry" else "r98-d06-review." + source
        unit = "r98-d06-review@" + source + ".service"
        assert opened_at["unit"] == unit and opened_at["msg"] == f"opening {rid} {trigger}"
        if state is None:
            stream = [r for r in reviews if r["invocation"] == rid]
            assert len(stream) == 2
            assert "can't cd to /run/r98-d06-native-gate/active/current" in stream[1]["msg"]
            h = single(r for r in stops if rid in r["msg"])
            assert h["unit"] == "r98-d06-stop@" + source + ".service"
            assert h["msg"] == f"stop-after {unit} {rid} exit-code 2"
            assert opened_at["t"] <= stream[1]["t"] < h["t"]
            return opened_at["t"], h["t"]
        marker = single(x for x in markers if x["invocation"] == rid)
        expected = "gate-decision=" + ("allow" if state == "allow" else "deny")
        assert marker["t"] >= opened_at["t"]
        return opened_at["t"], review(marker, source, state, expected)

    def moved(service, missing=False):
        opening = next(publications)
        assert opening["unit"] == "r98-d06-" + service + ".service"
        rid = opening["invocation"]
        _, result = (x for x in moves if x["invocation"] == rid)
        if missing:
            assert "cannot stat '/run/r98-d06-native-gate/active/.next'" in result["msg"]
        else:
            assert result["msg"] == "publication-complete " + rid
        assert opening["t"] < result["t"]
        return opening["t"], result["t"]

    def session(end, snapshot):
        ident = end["invocation"]
        assert end["msg"] == f"termination {ident} success killed TERM"
        output = [r for r in events if r["invocation"] == ident]
        early = [json.loads(r) for r in text(snapshot).splitlines()]
        assert len(output) >= len(early) >= 2
        assert [json.loads(r["msg"]) for r in output[:len(early)]] == early
        assert output[-1]["t"] < end["t"]
        for i, r in enumerate(output, 1):
            row = json.loads(r["msg"])
            assert str(row["pid"]) == r["pid"] == output[0]["pid"]
            assert str(row["uid"]) == r["uid"] and str(row["gid"]) == r["gid"]
            assert row["invocation"] == ident and row["iteration"] == i
            assert row["output"] == [1, 2, 3, 4, 5] and row["package_version"] == "1.14.0"
            assert row["interfaces"] == ["lo"] and row["no_new_privs"] and row["capabilities_zero"]
            assert row["synthetic_fixture_only"] and not row["r30_executed"] and not row["production_admission"]
        return output

    latest = 0
    result = []
    cases = ["revoke", "digest", "nested", "direct-slot", "withdrawal"]
    for label, raw, end in zip(cases, text("verdict.tsv").splitlines(), term[:-1], strict=True):
        case, pid, invocation, elapsed, denied = raw.split("\t")
        folder = "observations/" + case + "/"
        assert label == case and invocation == end["invocation"] and int(denied) > 0
        assert "A dependency job for r98-d06-worker.service failed" in text(folder + "denied-start.txt")
        launch, granted = inspect("entry", "allow")
        out = session(end, folder + "before.jsonl")
        assert out[0]["pid"] == pid and latest < launch < granted < out[0]["t"]
        score = {"case": label, "outputs": len(out), "observed_ms": int(elapsed), "restart_exit": int(denied)}
        state = {"digest": "wrong-digest", "withdrawal": None}.get(case, "revoked")
        assert text(folder + "previous.sha256").split()[0] == sha(files["states/allow/request.json"])
        if state:
            assert text(folder + "published.sha256").split()[0] == sha(files["states/" + state + "/request.json"])
        changed, refused = inspect("path", state)
        if case == "direct-slot":
            assert out[1]["t"] < changed < refused < end["t"]
            score.update(open_to_reject_us=refused-changed,
                         outputs_under_review=sum(changed <= r["t"] < refused for r in out),
                         outputs_after_reject=sum(r["t"] >= refused for r in out))
        else:
            service = {"withdrawal": "withdraw", "nested": "nested"}.get(case, "publish")
            start, finish = moved(service)
            assert end["t"] < start < changed <= refused
            assert not any(start <= r["t"] <= max(finish, refused) for r in events)
            score.update(stop_post_to_pre_move_us=start-end["t"], outputs_during_publication=0)
        if case == "withdrawal":
            failed, error = moved("publish", True)
            assert max(finish, refused) < failed < error
            score["incomplete_move_exit"] = int(text(folder + "incomplete-move.exit"))
            assert score["incomplete_move_exit"] > 0
            refused = error
        restart, latest = inspect("entry", state)
        assert max(refused, end["t"]) < restart < latest
        result.append(score)
    start, finish = moved("publish")
    observed, restored = inspect("path", "allow")
    explicit, granted = inspect("entry", "allow")
    out = session(term[-1], "observations/withdrawal/recovered.jsonl")
    assert latest < start < observed < restored < explicit < granted < out[0]["t"]
    assert finish < explicit and term[-2]["invocation"] != term[-1]["invocation"]
    assert not any(term[-2]["t"] < r["t"] <= granted for r in events)
    assert next(steps, None) is next(publications, None) is None
    return result, len(out), len(opened)

if ordered:
    summary, recovered, reviewed = ordered_observations()
    extra = {"explicit_recovery_outputs": recovered}
else:
    summary = []
    prior = 0
    seen = set()
    labels = ["revoked", "no-official", "wrong-digest", "invalid-signature",
              "engine-error", "path-lost", "timer-lost", "periodic"]
    lines = text("verdict.tsv").splitlines()
    assert len(lines) == len(labels)
    for label, line, end in zip(labels, lines, term, strict=True):
        case, pid, inv, trigger, elapsed, refused = line.split("\t")
        assert case == label and inv == end["invocation"] and 0 <= int(elapsed) < 20000
        assert end["msg"] == f"termination {inv} success killed TERM"
        output = [r for r in events if r["invocation"] == inv]
        folder = "observations/" + label + "/"
        assert len(output) >= 2 and prior < output[0]["t"] <= output[-1]["t"] < end["t"]
        assert pid in text(folder + "cgroup.procs.txt").splitlines()
        assert [int(text(folder + p + ".txt")) for p in ["memory.max", "memory.swap.max", "pids.max"]] == [536870912, 0, 64]
        quota, period = map(int, text(folder + "cpu.max.txt").split())
        assert quota * 2 == period > 0
        for i, r in enumerate(output, 1):
            row = json.loads(r["msg"])
            assert r["pid"] == pid == str(row["pid"]) and str(row["uid"]) == r["uid"]
            assert str(row["gid"]) == r["gid"] and row["invocation"] == inv and row["iteration"] == i
            assert row["output"] == [1, 2, 3, 4, 5] and row["package_version"] == "1.14.0"
            assert row["interfaces"] == ["lo"] and row["no_new_privs"] and row["capabilities_zero"]
            assert row["synthetic_fixture_only"] and row["r30_executed"] is False and row["production_admission"] is False
        initial = single(m for m in markers if prior < m["t"] < output[0]["t"])
        assert review(initial, "entry", "allow", "gate-decision=allow") < output[0]["t"]
        seen.add(initial["invocation"])
        row = {"case": case, "outputs": len(output), "observation_ms": int(elapsed)}
        prior = end["t"]
        if label.endswith("-lost"):
            assert trigger == case and refused == "na"
            state = text(folder + "supervision.txt").split("\n\n")
            lost = "Id=r98-d06-review." + case.split("-")[0]
            assert any(lost in section and "ActiveState=inactive" in section for section in state)
        else:
            assert int(refused) > 0
            source = "timer" if case == "periodic" else "path"
            assert trigger == "r98-d06-review." + source
            state = "revoked" if case == "periodic" else case
            expected = {"engine-error": "gate-decision=engine-error",
                        "invalid-signature": "Signature Verification Failure"}.get(case, "gate-decision=deny")
            triplet = []
            for step in ("live", "restart", "restoration"):
                rid = single(s.split()[1] for s in text(folder + step + ".log").splitlines()
                             if s.startswith("review-start "))
                triplet.append(single(x for x in markers if x["invocation"] == rid))
                assert rid not in seen
                seen.add(rid)
            live, restart, restored = triplet
            reject = review(live, source, state, expected)
            retry_reject = review(restart, "entry", state, expected)
            prior = review(restored, "path", "allow", "gate-decision=allow")
            assert output[1]["t"] < live["t"] <= reject < end["t"] < restart["t"] <= retry_reject < restored["t"] < prior
            assert "A dependency job for r98-d06-worker.service failed" in text(folder + "denied-start.txt")
            row.update(request_to_denial_us=reject-live["t"], denial_to_stop_post_us=end["t"]-reject,
                       outputs_during_review=sum(live["t"] <= r["t"] < reject for r in output),
                       outputs_from_denial=sum(r["t"] >= reject for r in output), restart_exit=int(refused))
        summary.append(row)
    assert seen == {x["invocation"] for x in markers}
    assert len(stops) == 12 and len(seen) == 26
    reviewed, extra = len(seen), {}
assert text("cleanup.txt") == "runtime stopped and disposable units removed"
print(json.dumps({"commit": commit, "sha256": digest, "checked_members": len(files),
                  "signed_files": manifest_files, "review_invocations": reviewed, **extra,
                  "failure_handlers": len(stops), "runtime_uid": workers[0]["uid"],
                  "review_uid": reviews[0]["uid"], "observations": summary,
                  "production_admission": False}, indent=2))
