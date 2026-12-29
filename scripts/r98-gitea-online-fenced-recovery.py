#!/usr/bin/env python3
"""Verify an online Restic recovery point using native Gitea archive and SQLite controls."""

import base64
from contextlib import closing, contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request


FIXTURE = runpy.run_path(str(Path(__file__).with_name("r98-gitea-coherent-restic-recovery.py")))
SQLITE = FIXTURE["FIXTURE"]
REPO = FIXTURE["REPO"]
PORT = FIXTURE["PORT"]
DATABASE = FIXTURE["DATABASE"]
DATA_STORES = ("gitea-repositories", "attachments")
request = FIXTURE["request"]
digest = FIXTURE["digest"]


class CaptureInterrupted(Exception):
    """Deliberate failure after the first native SQLite backup step."""


def set_archive(token, archived):
    payload = json.dumps({"archived": archived}).encode()
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{REPO}", data=payload, method="PATCH", headers={
        "Authorization": f"token {token}", "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=5) as response:
        assert response.status == 200 and json.load(response)["archived"] is archived


@contextmanager
def archived_repository(token):
    set_archive(token, True)
    try:
        yield
    finally:
        set_archive(token, False)


def read_probes(token, records):
    # Raw attachment downloads update a counter in SQLite. Verify the metadata
    # here, and read the payload outside the writer-lock interval.
    assert request(PORT, "/api/healthz", 200)["status"] == "pass"
    assert request(PORT, REPO, 200, token)["archived"] is True
    assert SQLITE["read_issues"](PORT, token) == [row["issue"] for row in records]
    latest = records[-1]
    route = f"{REPO}/contents/{latest['file']}?ref={latest['commit']}"
    git_file = request(PORT, route, 200, token)
    assert git_file["sha"] == latest["blob"]
    assert hashlib.sha256(base64.b64decode(git_file["content"])).hexdigest() == latest["git_content_sha256"]
    route = f"{REPO}/issues/{latest['issue'][0]}/assets"
    assets = request(PORT, route, 200, token)
    assert len(assets) == 1 and assets[0]["digest"] == latest["attachment"]["digest"]


def require_archived_denials(token, issue):
    request(PORT, REPO + "/issues", 423, token, {"title": "Quiesced backup generation 3"})
    request(PORT, REPO + "/contents/tracked-3.txt", 423, token, {
        "message": "Quiesced backup generation 3",
        "content": base64.b64encode(b"fixture Git object 3\n").decode(),
    })
    try:
        FIXTURE["upload"](issue, token, "attachment-3.txt", b"fixture attachment 3\n")
    except urllib.error.HTTPError as error:
        code = error.code
        error.close()
        assert code == 423, ("archived issue attachment", code)
    else:
        raise AssertionError("archived issue accepted a new attachment")


def require_sqlite_writer_busy(database):
    with closing(sqlite3.connect(database, timeout=0)) as contender:
        try:
            contender.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as error:
            assert error.sqlite_errorcode == sqlite3.SQLITE_BUSY
        else:
            contender.rollback()
            raise AssertionError("a second SQLite connection obtained the write lock")


def file_hashes(data):
    return {
        path.relative_to(data).as_posix(): digest(path)
        for root in DATA_STORES for path in (data / root).rglob("*") if path.is_file()
    }


def capture(data, staging, records, writer, reader, interrupt=False):
    database = data / DATABASE
    before = file_hashes(data)
    observed = []
    with archived_repository(writer):
        # Warm the preexisting token through Gitea just before BEGIN IMMEDIATE.
        # Its native token touch is rate limited to one update per minute.
        read_probes(reader, records)
        require_archived_denials(writer, records[-1]["issue"][0])
        started = time.monotonic()
        with closing(sqlite3.connect(database, timeout=5)) as fence:
            timestamps = fence.execute(
                "SELECT created_unix, updated_unix FROM access_token WHERE name IN (?, ?)",
                ("fixture-write", "fixture-read"),
            ).fetchall()
            now = time.time()
            assert len(timestamps) == 2 and all(created < updated and now - updated < 30
                                                for created, updated in timestamps)
            fence.execute("BEGIN IMMEDIATE")
            try:
                def while_copy_open():
                    require_sqlite_writer_busy(database)
                    read_probes(reader, records)
                    require_archived_denials(writer, records[-1]["issue"][0])
                    observed.append("sqlite-backup-progress")
                    if interrupt:
                        raise CaptureInterrupted

                progress = SQLITE["freeze"](database, staging / DATABASE, while_copy_open)
                for directory in DATA_STORES:
                    shutil.copytree(data / directory, staging / directory, symlinks=True)
                staged = FIXTURE["inventory"](staging)
                assert file_hashes(data) == before == {path: h for path, h in staged.items() if path != DATABASE}
                assert observed == ["sqlite-backup-progress"] and time.monotonic() - started < 30
            finally:
                fence.rollback()
    return staged, progress


def setup(command):
    user = subprocess.run([*command, "admin", "user", "create", "--username", "fixture", "--email",
                           "fixture@example.invalid", "--password", secrets.token_hex(24),
                           "--must-change-password=false"], capture_output=True, timeout=25)
    assert user.returncode == 0, ("fixture user", user.returncode)
    writer, reader = [
        subprocess.check_output([*command, "admin", "user", "generate-access-token", "--username", "fixture",
                                 "--token-name", f"fixture-{scope}", "--scopes",
                                 f"{scope}:repository,{scope}:issue,{scope}:user", "--raw"],
                                stderr=subprocess.DEVNULL, text=True, timeout=25).strip()
        for scope in ("write", "read")
    ]
    assert request(PORT, "/api/v1/user/repos", 201, writer,
                   {"name": "tasks", "private": True, "auto_init": True})["private"]
    return writer, reader


def exercise(gitea, restic, template, cron_names, out, work):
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
    failed = work / "failed"
    staging = work / "sealed"
    with FIXTURE["service"](gitea, app_config, live) as (command, child):
        writer, reader = setup(command)
        records = [FIXTURE["create_record"](writer, 1)]
        FIXTURE["verify_records"](reader, records)
        try:
            capture(live / "data", failed, records, writer, reader, interrupt=True)
        except CaptureInterrupted:
            assert request(PORT, REPO, 200, reader)["archived"] is False
            assert not json.loads(run("snapshots-after-interruption", "snapshots", "--json"))
        else:
            raise AssertionError("interrupted capture unexpectedly completed")
        records.append(FIXTURE["create_record"](writer, 2))
        assert child.poll() is None

        files, progress = capture(live / "data", staging, records, writer, reader)
        assert request(PORT, REPO, 200, reader)["archived"] is False
        assert progress[0][0] == sqlite3.SQLITE_OK and progress[0][1] > 0
        (out / "sqlite-online-progress.json").write_text(json.dumps(progress) + "\n")
        (out / "captured-generation.json").write_text(json.dumps({"records": records, "files": files}, indent=2) + "\n")
        later = FIXTURE["create_record"](writer, 3)
        FIXTURE["verify_records"](reader, [*records, later])
        assert child.poll() is None
        # Native Restic packages a detached, hash-verified generation after the
        # archive has been lifted and the live application has accepted writes.
        run("backup", "backup", "--tag", "online-fenced", ".", cwd=staging)
        assert child.poll() is None
        assert SQLITE["read_issues"](PORT, reader) == [row["issue"] for row in [*records, later]]
        assert FIXTURE["inventory"](staging) == files

    snapshots = json.loads(run("snapshots", "snapshots", "--json"))
    assert len(snapshots) == 1 and snapshots[0]["tags"] == ["online-fenced"]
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
        require_archived_denials(writer, records[-1]["issue"][0])
        set_archive(writer, False)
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
        "capture_failure_released_fences": True,
        "snapshots_after_capture_failure": 0,
        "snapshots_after_successful_capture": 1,
        "restored_snapshot_id": snapshot,
        "restored_file_count": len(files),
        "restored_issue_numbers": [row["issue"][0] for row in records],
        "live_issue_numbers_after_release": [row["issue"][0] for row in [*records, later]],
        "late_issue_git_content_and_attachment_http": 404,
        "restored_database_git_and_attachment_match": True,
        "restored_archive_and_resume_verified": True,
        "inflight_or_uncoordinated_writers_verified": False,
        "global_write_freeze_verified": False,
        "formal_acceptance": False,
    }
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    gitea, restic, template, cron_names, out = [Path(arg).resolve() for arg in sys.argv[1:]]
    assert (digest(gitea), digest(restic)) == (SQLITE["GITEA_SHA256"], SQLITE["RESTIC_SHA256"])
    assert os.geteuid() and not os.getgroups()
    status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    assert status["NoNewPrivs"].strip() == "1"
    assert all(int(status[key].strip(), 16) == 0 for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"))
    assert [row["ifname"] for row in json.loads(subprocess.check_output(["ip", "-json", "link", "show"]))] == ["lo"]
    assert not json.loads(subprocess.check_output(["ip", "-json", "route", "show", "default"]))
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="r98-gitea-online-fenced-") as work:
        exercise(gitea, restic, template, cron_names, out, Path(work))
