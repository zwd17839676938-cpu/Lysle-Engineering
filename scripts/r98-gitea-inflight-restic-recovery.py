#!/usr/bin/env python3
"""Exercise native NGINX request draining before a Gitea/Restic backup in an isolated lab."""

import base64
from contextlib import closing, contextmanager
import hashlib
import http.client
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import select
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid


FENCE = runpy.run_path(str(Path(__file__).with_name("r98-gitea-online-fenced-recovery.py")))
FIXTURE = FENCE["FIXTURE"]
SQLITE = FENCE["SQLITE"]
PORT, REPO = FENCE["PORT"], FENCE["REPO"]
request, digest = FENCE["request"], FENCE["digest"]
GATE = 18081
NGINX_SHA256 = "6fa7bcff852a5498e63940784fb42f1419e7a54ac4272ea470bec9c46f2fb254"
READ_ONLY = "limit_except GET { deny all; }\n"
WRITABLE = "# Synthetic fixture writes enabled\n"
PARTIAL = b"fixture attachment fragment\n" * 1536


def workers(master):
    assert master.poll() is None
    children = Path(f"/proc/{master.pid}/task/{master.pid}/children")
    return {int(pid) for pid in children.read_text().split()}


def wait_listener(master, reader, previous=None):
    for _ in range(200):
        new = workers(master) - {previous}
        if new:
            pid, = new
            with closing(http.client.HTTPConnection("127.0.0.1", GATE, timeout=3)) as client:
                try:
                    client.request("GET", REPO + "/issues", headers={"Authorization": f"token {reader}"})
                    reply = client.getresponse()
                except (ConnectionError, http.client.RemoteDisconnected):
                    continue
                assert reply.status == 200 and isinstance(json.load(reply), list)
                if int(reply.getheader("X-Fixture-Worker")) == pid:
                    return pid
        time.sleep(0.025)
    raise TimeoutError("new NGINX worker did not serve a Gitea read")


def wait_retirement(descriptor, master, current, timeout_ms):
    # Linux pidfd pins the original worker, including across PID reuse.
    poll = select.poll()
    poll.register(descriptor, select.POLLIN)
    if not poll.poll(timeout_ms):
        raise TimeoutError("NGINX worker still servicing earlier requests")
    for _ in range(100):
        if workers(master) == {current}:
            return
        time.sleep(0.02)
    raise AssertionError("unexpected NGINX worker set")


@contextmanager
def gateway(nginx, config, home, reader, out):
    home.mkdir()
    shutil.copyfile(config, home / "nginx.conf")
    command = [str(nginx), "-e", "stderr", "-p", str(home) + "/", "-c", "nginx.conf"]

    def configure(content):
        gate = home / "gate.inc"
        next_file = gate.with_suffix(".next")
        next_file.write_text(content)
        next_file.replace(gate)
        subprocess.run([*command, "-t"], check=True, timeout=5)

    configure(WRITABLE)
    with (home / "native.log").open("wb") as native_log:
        master = subprocess.Popen(command, stdout=native_log, stderr=subprocess.STDOUT)
        try:
            initial = wait_listener(master, reader)
            assert (home / "gateway.pid").read_text().strip() == str(master.pid)

            def reload(previous, gate):
                assert workers(master) == {previous}
                configure(gate)
                master.send_signal(signal.SIGHUP)
                new = wait_listener(master, reader, previous)
                assert (home / "gateway.pid").read_text().strip() == str(master.pid)
                return new

            yield master, initial, reload
        finally:
            if master.poll() is None:
                master.send_signal(signal.SIGQUIT)
                try:
                    master.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    master.terminate()
                    master.wait(timeout=5)
            requests = home / "requests.log"
            if requests.exists():
                shutil.copyfile(requests, out / "gateway-requests.log")
        assert master.returncode == 0


def multipart(number):
    boundary = secrets.token_hex(16)
    mime = f"multipart/form-data; boundary={boundary}"
    name = f"attachment-{number}.txt"
    header = (f'--{boundary}\r\nContent-Disposition: form-data; name="attachment"; '
              f'filename="{name}"\r\nContent-Type: text/plain\r\n\r\n').encode()
    body = PARTIAL + f"completed attachment {number}\n".encode()
    return mime, name, body, header + body + f"\r\n--{boundary}--\r\n".encode()


def start_post(client, writer, number, payload, mime, leave=0):
    headers = {"Authorization": f"token {writer}", "Content-Type": mime, "Content-Length": str(len(payload))}
    path = f"{REPO}/issues/{number}/assets"
    client.request("POST", path, body=payload[:len(payload) - leave], headers=headers)


def received_prefixes(server_pid):
    # Observe both live upstream sockets, not just bytes accepted at the gateway.
    for _ in range(150):
        rows = subprocess.check_output(["ss", "-HtnpiO", "state", "established", f"( sport = :{PORT} )"],
                                       text=True, timeout=3).splitlines()
        counts = []
        for row in rows:
            if f"pid={server_pid}," in row and row.split()[0] == "0":
                match = re.search(r"\bbytes_received:(\d+)", row)
                if match and int(match[1]) >= len(PARTIAL):
                    counts.append(int(match[1]))
        if len(counts) == 2:
            return sorted(counts)
        time.sleep(0.02)
    raise AssertionError("two partial bodies were not consumed on Gitea sockets")


def reject_writes(writer, reader, current):
    assert len(SQLITE["read_issues"](GATE, reader)) == 2
    request(GATE, REPO + "/issues", 403, writer, {"title": "Blocked late issue"})
    request(GATE, REPO + "/contents/tracked-3.txt", 403, writer, {
        "message": "Blocked late Git write", "content": base64.b64encode(b"blocked\n").decode(),
    })
    mime, _, _, payload = multipart(3)
    with closing(http.client.HTTPConnection("127.0.0.1", GATE, timeout=5)) as client:
        start_post(client, writer, 2, payload, mime)
        response = client.getresponse()
        assert response.status == 403 and int(response.getheader("X-Fixture-Worker")) == current
        response.read()
    request(GATE, "/attachments/fixture", 403, reader)


def prepare_record(writer, step):
    title = f"Quiesced backup generation {step}"
    issue = SQLITE["write_issue"](GATE, writer, title)
    assert issue[0] == step
    filename = f"tracked-{step}.txt"
    content = f"fixture Git object {step}\n".encode()
    result = request(GATE, REPO + "/contents/" + filename, 201, writer, {
        "message": title, "content": base64.b64encode(content).decode(),
    })
    return {"issue": issue, "file": filename, "commit": result["commit"]["sha"],
            "blob": result["content"]["sha"], "git_content_sha256": hashlib.sha256(content).hexdigest()}


def finish_post(client, tail, worker, name, body):
    if tail:
        client.send(tail)
    response = client.getresponse()
    assert response.status == 201 and int(response.getheader("X-Fixture-Worker")) == worker
    asset = json.load(response)
    assert str(uuid.UUID(asset["uuid"])) == asset["uuid"]
    assert asset["name"] == name and asset["size"] == len(body)
    assert asset["digest"] == "sha256:" + hashlib.sha256(body).hexdigest()
    return {field: asset[field] for field in ("id", "uuid", "name", "size", "digest")}


def capture_after_drain(descriptor, master, current, timeout_ms, data, staging, records, writer, reader):
    wait_retirement(descriptor, master, current, timeout_ms)
    FIXTURE["verify_records"](reader, records)
    expected = {record["attachment"]["uuid"] for record in records}
    files = [p for p in (data / "attachments").rglob("*") if p.is_file()]
    assert len(files) == len(expected) and {p.name for p in files} == expected
    return FENCE["capture"](data, staging, records, writer, reader)


def drain_and_capture(nginx, config, live, child, staging, writer, reader, records, run, out):
    data = live / "data"
    with gateway(nginx, config, live / "gateway", reader, out) as (master, old, reload):
        second = prepare_record(writer, 2)
        records.append(second)
        descriptor = os.pidfd_open(old)
        try:
            with (closing(http.client.HTTPConnection("127.0.0.1", GATE, timeout=10)) as aborted,
                  closing(http.client.HTTPConnection("127.0.0.1", GATE, timeout=10)) as pending):
                mime, _, _, discarded = multipart(1)
                start_post(aborted, writer, 1, discarded, mime, leave=len(discarded.split(PARTIAL)[1]))
                mime, name, body, payload = multipart(2)
                tail = payload.split(PARTIAL)[1]
                start_post(pending, writer, 2, payload, mime, leave=len(tail))
                consumed = received_prefixes(child.pid)
                current = reload(old, READ_ONLY)
                # New workers are started before old listeners have closed.
                # Wait until the original worker is draining active sockets.
                for _ in range(150):
                    if b"worker process is shutting down" in Path(f"/proc/{old}/cmdline").read_bytes():
                        break
                    time.sleep(0.02)
                else:
                    raise TimeoutError("old listener still active")
                reject_writes(writer, reader, current)
                assert received_prefixes(child.pid) == consumed
                assert request(GATE, f"{REPO}/issues/2/assets", 200, reader) == []
                try:
                    capture_after_drain(descriptor, master, current, 200, data, staging, records, writer, reader)
                except TimeoutError:
                    assert workers(master) == {old, current}
                    assert not staging.exists() and not request(PORT, REPO, 200, reader)["archived"]
                    assert not json.loads(run("snapshots-before-drain", "snapshots", "--json"))
                else:
                    raise AssertionError("backup proceeded with active uploads")
                aborted.close()
                second["attachment"] = finish_post(pending, tail, old, name, body)
            files, progress = capture_after_drain(descriptor, master, current, 7000,
                                                  data, staging, records, writer, reader)
        finally:
            os.close(descriptor)
        assert request(PORT, REPO, 200, reader)["archived"] is False
        reject_writes(writer, reader, current)
        descriptor = os.pidfd_open(current)
        try:
            resumed = reload(current, WRITABLE)
            wait_retirement(descriptor, master, resumed, 7000)
        finally:
            os.close(descriptor)
        later = prepare_record(writer, 3)
        mime, name, body, payload = multipart(3)
        with closing(http.client.HTTPConnection("127.0.0.1", GATE, timeout=5)) as client:
            start_post(client, writer, 3, payload, mime)
            later["attachment"] = finish_post(client, b"", resumed, name, body)
    log = (out / "gateway-requests.log").read_text().splitlines()
    posts = [line.split() for line in log if line.split()[1] == "POST"]
    interrupted, = [int(status) for worker, _, path, status, _ in posts
                    if int(worker) == old and path == f"{REPO}/issues/1/assets"]
    assert interrupted in (400, 499), ("partial upload", interrupted)
    assert log.count(f"{old} POST {REPO}/issues/2/assets 201 201") == 1
    for path in ("/issues", "/issues/2/assets", "/contents/tracked-3.txt"):
        assert log.count(f"{current} POST {REPO}{path} 403 -") == 2
    for path in ("/issues", "/contents/tracked-3.txt", "/issues/3/assets"):
        assert log.count(f"{resumed} POST {REPO}{path} 201 201") == 1
    audit = {"worker_sequence": [old, current, resumed], "partial_body_bytes_per_client": len(PARTIAL),
             "gitea_socket_bytes_received": consumed, "drain_timeout_ms": 200,
             "snapshots_before_retirement": 0, "staging_absent_before_retirement": True,
             "interrupted_upload_status": interrupted, "completed_upload_status": 201,
             "gateway_denials_without_upstream": 6, "retired_before_sqlite_capture": True}
    return files, progress, later, audit


def exercise(gitea, restic, nginx, config, template, cron_names, out, work):
    os.environ.update(HOME=str(work), TMPDIR=str(work))
    cron = cron_names.read_text().splitlines()
    assert len(cron) == len(set(cron)) == 30
    assert all(re.fullmatch(r"[a-z_]+", name) for name in cron)
    app_config = work / "fixture-app.ini"
    disabled = "".join(f"\n[cron.{name}]\nENABLED = false\nRUN_AT_START = false\n" for name in cron)
    app_config.write_text(template.read_text() + disabled)
    secret_file = work / "restic.pass"
    secret_file.write_text(secrets.token_hex(32) + "\n")
    native = [str(restic), "--no-cache", "--repo", str(work / "restic"), "--password-file", str(secret_file)]

    def run(label, *args, cwd=None):
        call = subprocess.run([*native, *args], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, timeout=75)
        (out / f"{label}.stdout").write_bytes(call.stdout)
        (out / f"{label}.stderr").write_bytes(call.stderr)
        (out / f"{label}.exit").write_text(f"{call.returncode}\n")
        call.check_returncode()
        return call.stdout

    run("restic-init", "init")
    live = work / "live"
    staging = work / "sealed"
    with FIXTURE["service"](gitea, app_config, live) as (command, child):
        writer, reader = FENCE["setup"](command)
        records = [FIXTURE["create_record"](writer, 1)]
        files, progress, later, audit = drain_and_capture(
            nginx, config, live, child, staging, writer, reader, records, run, out)
        assert progress[0][0] == sqlite3.SQLITE_OK and progress[0][1] > 0
        (out / "sqlite-online-progress.json").write_text(json.dumps(progress) + "\n")
        (out / "captured-generation.json").write_text(json.dumps({"records": records, "files": files}, indent=2) + "\n")
        FIXTURE["verify_records"](reader, [*records, later])
        assert child.poll() is None
        # Native Restic packages a detached, hash-verified generation after the
        # archive has been lifted and the live application has accepted writes.
        run("backup", "backup", "--tag", "inflight-drained", ".", cwd=staging)
        assert child.poll() is None
        assert SQLITE["read_issues"](PORT, reader) == [row["issue"] for row in [*records, later]]
        assert FIXTURE["inventory"](staging) == files

    snapshots = json.loads(run("snapshots", "snapshots", "--json"))
    assert len(snapshots) == 1 and snapshots[0]["tags"] == ["inflight-drained"]
    snapshot = snapshots[0]["id"]
    run("repository-check", "check", "--read-data")
    restored = work / "recovered"
    data = restored / "data"
    run("restore", "restore", snapshot, "--target", str(data), "--verify")
    assert FIXTURE["inventory"](data) == files
    FIXTURE["verify_tree"](data, records, out / "restored-git-fsck.log")
    runtime = work / "recovery-instance"
    shutil.copytree(restored, runtime)
    with FIXTURE["service"](gitea, app_config, runtime):
        assert request(PORT, REPO, 200, reader)["archived"] is True
        FIXTURE["verify_records"](reader, records)
        request(PORT, f"{REPO}/issues/{later['issue'][0]}", 404, reader)
        request(PORT, f"{REPO}/contents/{later['file']}", 404, reader)
        FIXTURE["assert_download"](later["attachment"], reader, expected=404)
        FENCE["require_archived_denials"](writer, records[-1]["issue"][0])
        FENCE["set_archive"](writer, False)
        assert request(PORT, REPO, 200, reader)["archived"] is False
        replay = FIXTURE["create_record"](writer, 3)
        FIXTURE["verify_records"](reader, [*records, replay])
    assert FIXTURE["inventory"](data) == files

    result = {
        "sqlite_version": sqlite3.sqlite_version,
        "cron_task_entries_configured_disabled": len(cron),
        "source_process_online_throughout_capture_and_backup": True,
        "sqlite_first_backup_step": progress[0],
        "read_probes_passed_during_native_sqlite_backup": True,
        "native_sqlite_concurrent_writer_result": sqlite3.SQLITE_BUSY,
        "archived_http_mutation_denials": {"issue": 423, "git_content": 423, "attachment": 423},
        "ingress_drain": audit,
        "snapshots_after_successful_capture": 1,
        "restored_snapshot_id": snapshot,
        "restored_file_count": len(files),
        "restored_issue_numbers": [row["issue"][0] for row in records],
        "live_issue_numbers_after_release": [row["issue"][0] for row in [*records, later]],
        "late_issue_git_content_and_attachment_http": 404,
        "restored_database_git_and_attachment_match": True,
        "restored_archive_and_resume_verified": True,
        "uncoordinated_writers_verified": False,
        "global_write_freeze_verified": False,
        "formal_acceptance": False,
    }
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    gitea, restic, nginx, config, template, cron_names, out = [Path(arg).resolve() for arg in sys.argv[1:]]
    assert (digest(gitea), digest(restic)) == (SQLITE["GITEA_SHA256"], SQLITE["RESTIC_SHA256"])
    assert digest(nginx) == NGINX_SHA256 and __debug__
    assert os.geteuid() and not os.getgroups()
    status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    assert status["NoNewPrivs"].strip() == "1"
    assert all(int(status[key].strip(), 16) == 0 for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"))
    assert [row["ifname"] for row in json.loads(subprocess.check_output(["ip", "-json", "link", "show"]))] == ["lo"]
    assert not json.loads(subprocess.check_output(["ip", "-json", "route", "show", "default"]))
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="r98-gitea-inflight-") as work:
        exercise(gitea, restic, nginx, config, template, cron_names, out, Path(work))
