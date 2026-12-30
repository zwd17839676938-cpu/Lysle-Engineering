#!/usr/bin/env python3
"""R98 synthetic Gitea two-repository archive preservation, interruption and restore.

Adapt the pinned Gitea TestAPIRepoEdit, TestAPIArchivedRepoMutations,
TestAPICreateIssueAttachment and TestAPICreateFile with the existing R98
SQLite backup and Restic fixtures. Only exercise the two local test repositories.
"""

import base64
from contextlib import closing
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
import uuid


FENCE = runpy.run_path(str(Path(__file__).with_name("r98-gitea-online-fenced-recovery.py")))
FIXTURE, SQLITE = FENCE["FIXTURE"], FENCE["SQLITE"]
request, digest = FENCE["request"], FENCE["digest"]
PORT, DATABASE = FENCE["PORT"], FENCE["DATABASE"]
NAMES = ("tasks", "reference")
ROOT = "/api/v1/repos/fixture/"


def repositories(reader):
    rows = {name: request(PORT, ROOT + name, 200, reader) for name in NAMES}
    for name, row in rows.items():
        assert row["full_name"] == "fixture/" + name and row["private"] is True
        assert isinstance(row["archived"], bool)
    assert rows["tasks"]["id"] != rows["reference"]["id"]
    return {name: {field: row[field] for field in ("id", "full_name", "archived")} for name, row in rows.items()}


def state(reader):
    return {name: row["archived"] for name, row in repositories(reader).items()}


def set_archive(writer, name, value):
    assert name in NAMES
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{ROOT}{name}", method="PATCH",
                                 data=json.dumps({"archived": value}).encode(),
                                 headers={"Authorization": f"token {writer}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as response:
        assert response.status == 200 and json.load(response)["archived"] is value


def attachment(writer, name, issue, label, expected):
    # Multipart and digest checks from r98-gitea-coherent-restic-recovery.py.
    filename = f"{name}-{label}.txt"
    data = f"synthetic attachment {name} {label}\n".encode()
    boundary = secrets.token_hex(16)
    part = (f'--{boundary}\r\nContent-Disposition: form-data; name="attachment"; '
            f'filename="{filename}"\r\nContent-Type: text/plain\r\n\r\n').encode()
    payload = part + data + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{ROOT}{name}/issues/{issue}/assets",
                                 data=payload, headers={"Authorization": f"token {writer}",
                                                       "Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            assert response.status == expected == 201
            asset = json.load(response)
    except urllib.error.HTTPError as error:
        code = error.code
        error.close()
        assert code == expected == 423, ("attachment", name, code, expected)
        return code
    assert str(uuid.UUID(asset["uuid"])) == asset["uuid"]
    assert asset["name"] == filename and asset["size"] == len(data)
    assert asset["digest"] == "sha256:" + hashlib.sha256(data).hexdigest()
    return {field: asset[field] for field in ("id", "uuid", "name", "size", "digest")}


def create_record(writer, name, step):
    repo = ROOT + name
    title = f"Synthetic task {name} {step}"
    issue = request(PORT, repo + "/issues", 201, writer, {"title": title})
    assert issue["number"] == step and issue["title"] == title and issue["state"] == "open"
    asset = attachment(writer, name, step, step, 201)
    filename = f"tracked-{step}.txt"
    data = f"synthetic Git content {name} {step}\n".encode()
    result = request(PORT, repo + "/contents/" + filename, 201, writer, {
        "message": title, "content": base64.b64encode(data).decode(),
    })
    return {"issue": step, "title": title, "attachment": asset, "file": filename,
            "commit": result["commit"]["sha"], "blob": result["content"]["sha"],
            "sha256": hashlib.sha256(data).hexdigest()}


def verify_records(reader, records, *, download):
    assert request(PORT, "/api/healthz", 200)["status"] == "pass"
    for name, entries in records.items():
        repo = ROOT + name
        issues = request(PORT, repo + "/issues?state=all&limit=10", 200, reader)
        assert sorted((row["number"], row["title"]) for row in issues) == [
            (entry["issue"], entry["title"]) for entry in entries]
        for entry in entries:
            asset = entry["attachment"]
            route = f"{repo}/issues/{entry['issue']}/assets"
            assets = request(PORT, route, 200, reader)
            assert len(assets) == 1 and all(assets[0][key] == value for key, value in asset.items())
            route = f"{repo}/contents/{entry['file']}?ref={entry['commit']}"
            content = request(PORT, route, 200, reader)
            assert content["sha"] == entry["blob"] and content["encoding"] == "base64"
            assert hashlib.sha256(base64.b64decode(content["content"])).hexdigest() == entry["sha256"]
            # Raw downloads update SQLite counters. Keep them outside the write lock.
            if download:
                FIXTURE["assert_download"](asset, reader)


def denied(writer, name):
    repo = ROOT + name
    # Preserve the observed responses, including which repository was tested.
    codes = {}
    for kind, path, body in (
        ("issue", "/issues", {"title": "Synthetic rejected task"}),
        ("git_content", "/contents/blocked.txt", {
            "message": "Synthetic rejected write", "content": base64.b64encode(b"uncommitted\n").decode(),
        }),
    ):
        req = urllib.request.Request(f"http://127.0.0.1:{PORT}{repo}{path}", data=json.dumps(body).encode(),
                                     headers={"Authorization": f"token {writer}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=5) as response:
                raise AssertionError((name, kind, "unexpectedly writable", response.status))
        except urllib.error.HTTPError as error:
            codes[kind] = error.code
            error.close()
            assert codes[kind] == 423, (name, kind, codes[kind])
    codes["attachment"] = attachment(writer, name, 1, "blocked", 423)
    return codes


def verify_tree(data, records, out):
    with closing(sqlite3.connect((data / DATABASE).as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    for name, entries in records.items():
        repo = data / "gitea-repositories" / "fixture" / f"{name}.git"
        git = ["git", "-C", str(repo)]
        fsck = subprocess.run([*git, "fsck", "--full", "--strict"], capture_output=True, timeout=30)
        (out / f"{name}-fsck.log").write_bytes(fsck.stdout + fsck.stderr)
        (out / f"{name}-fsck.exit").write_text(f"{fsck.returncode}\n")
        assert fsck.returncode == 0, (name, "fsck", fsck.returncode)
        assert subprocess.check_output([*git, "rev-parse", "HEAD"], text=True, timeout=15).strip() == entries[-1]["commit"]
        for entry in entries:
            asset = entry["attachment"]
            key = asset["uuid"]
            assert "sha256:" + digest(data / "attachments" / key[0] / key[1] / key) == asset["digest"]
            blob = subprocess.check_output([*git, "cat-file", "blob", entry["blob"]], timeout=15)
            assert hashlib.sha256(blob).hexdigest() == entry["sha256"]
        for earlier, later in zip(entries, entries[1:]):
            subprocess.run([*git, "merge-base", "--is-ancestor", earlier["commit"], later["commit"]],
                           check=True, timeout=15)


def exercise(gitea, restic, template, cron_names, out, work, active):
    assert active in NAMES
    archived, = [name for name in NAMES if name != active]
    original = {active: False, archived: True}
    frozen = dict.fromkeys(NAMES, True)
    phases = []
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

    def observe(label, expected):
        observed = state(reader)
        assert observed == expected, (label, observed, expected)
        responses = {name: denied(writer, name) for name in NAMES if observed[name]}
        phases.append({"phase": label, "archived": observed, "http": responses})
        with (out / "archive-states.jsonl").open("a") as log:
            log.write(json.dumps(phases[-1], sort_keys=True) + "\n")

    def capture(staging, interrupt):
        data = live / "data"
        database = data / DATABASE
        before = FENCE["file_hashes"](data)
        attempt = "interrupt" if interrupt else "retry"
        # Preserve the selected pre-capture API fields alongside the copy.
        # The frozen SQLite database alone cannot distinguish the two roles.
        initial = repositories(reader)
        assert {k: v["archived"] for k, v in initial.items()} == original
        staging.parent.mkdir()
        (staging.parent / "repositories.json").write_text(json.dumps(initial, sort_keys=True) + "\n")
        set_archive(writer, active, True)
        try:
            observe(attempt + "-frozen", frozen)
            verify_records(reader, records, download=False)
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
                        FENCE["require_sqlite_writer_busy"](database)
                        observe(attempt + "-copying", frozen)
                        verify_records(reader, records, download=False)
                        if interrupt:
                            raise FENCE["CaptureInterrupted"]

                    progress = SQLITE["freeze"](database, staging / DATABASE, while_copy_open)
                    assert phases[-1]["phase"] == attempt + "-copying"
                    for directory in FENCE["DATA_STORES"]:
                        shutil.copytree(data / directory, staging / directory, symlinks=True)
                    files = FIXTURE["inventory"](staging)
                    assert FENCE["file_hashes"](data) == before == {
                        path: h for path, h in files.items() if path != DATABASE}
                    assert time.monotonic() - started < 30
                finally:
                    fence.rollback()
        finally:
            set_archive(writer, active, False)
        return files, progress

    run("restic-init", "init")
    live = work / "live"
    staging = work / "sealed" / "data"
    with FIXTURE["service"](gitea, app_config, live) as (command, child):
        writer, reader = FENCE["setup"](command)
        assert request(PORT, "/api/v1/user/repos", 201, writer,
                       {"name": "reference", "private": True, "auto_init": True})["private"]
        assert state(reader) == dict.fromkeys(NAMES, False)
        records = {name: [create_record(writer, name, 1)] for name in NAMES}
        set_archive(writer, archived, True)
        observe("before", original)
        verify_records(reader, records, download=True)
        try:
            capture(work / "interrupted" / "data", interrupt=True)
        except FENCE["CaptureInterrupted"]:
            observe("released-after-interruption", original)
            assert json.loads(run("snapshots-after-interruption", "snapshots", "--json")) == []
        else:
            raise AssertionError("interrupted capture unexpectedly completed")
        records[active].append(create_record(writer, active, 2))
        assert child.poll() is None

        files, progress = capture(staging, interrupt=False)
        observe("released-after-retry", original)
        assert progress[0][0] == sqlite3.SQLITE_OK and progress[0][1] > 0
        (out / "sqlite-online-progress.json").write_text(json.dumps(progress) + "\n")
        (out / "captured-generation.json").write_text(json.dumps({"records": records, "files": files}, indent=2) + "\n")
        prior = staging.parent / "repositories.json"
        prior_digest = digest(prior)
        shutil.copyfile(prior, out / "repositories-before.json")
        assert {p.name for p in staging.parent.iterdir()} == {"data", "repositories.json"}
        later = create_record(writer, active, 3)
        expanded = {**records, active: [*records[active], later]}
        verify_records(reader, expanded, download=True)
        assert child.poll() is None
        run("backup", "backup", "--tag", "dual-archive", ".", cwd=staging.parent)
        assert child.poll() is None
        observe("source-after-backup", original)
        verify_records(reader, expanded, download=True)
        assert FIXTURE["inventory"](staging) == files

    snapshots = json.loads(run("snapshots", "snapshots", "--json"))
    assert len(snapshots) == 1 and snapshots[0]["tags"] == ["dual-archive"]
    snapshot = snapshots[0]["id"]
    run("repository-check", "check", "--read-data")
    restored = work / "recovered"
    data = restored / "data"
    run("restore", "restore", snapshot, "--target", str(restored), "--verify")
    recovered = restored / "repositories.json"
    assert {p.name for p in restored.iterdir()} == {"data", "repositories.json"}
    assert not recovered.is_symlink() and recovered.is_file() and digest(recovered) == prior_digest
    shutil.copyfile(recovered, out / "repositories-restored.json")
    metadata = json.loads(recovered.read_text())
    assert FIXTURE["inventory"](data) == files
    verify_tree(data, records, out)
    runtime = work / "recovery-instance"
    shutil.copytree(restored, runtime)
    with FIXTURE["service"](gitea, app_config, runtime):
        observe("restore-before-resume", frozen)
        verify_records(reader, records, download=True)
        request(PORT, f"{ROOT}{active}/issues/{later['issue']}", 404, reader)
        request(PORT, f"{ROOT}{active}/contents/{later['file']}", 404, reader)
        FIXTURE["assert_download"](later["attachment"], reader, expected=404)
        current = repositories(reader)
        assert set(metadata) == set(current) == set(NAMES)
        for name in NAMES:
            assert isinstance(metadata[name]["archived"], bool)
            assert current[name] == {**metadata[name], "archived": True}
        resume, = [name for name in NAMES if not metadata[name]["archived"]]
        assert resume == active
        set_archive(writer, resume, False)
        observe("restore-after-resume", original)
        replay = create_record(writer, active, 3)
        resumed = {**records, active: [*records[active], replay]}
        verify_records(reader, resumed, download=True)
    with FIXTURE["service"](gitea, app_config, runtime):
        observe("restore-after-restart", original)
        verify_records(reader, resumed, download=True)
    assert FIXTURE["inventory"](data) == files

    result = {
        "sqlite_version": sqlite3.sqlite_version,
        "cron_task_entries_configured_disabled": len(cron),
        "active": active,
        "pre_archived": archived,
        "phases": phases,
        "source_process_online_throughout_capture_and_backup": True,
        "sqlite_first_backup_step": progress[0],
        "read_probes_passed_during_native_sqlite_backup": True,
        "native_sqlite_concurrent_writer_result": sqlite3.SQLITE_BUSY,
        "archived_mutation_http": [code for row in phases for codes in row["http"].values() for code in codes.values()],
        "archived_mutation_probes": sum(len(codes) for row in phases for codes in row["http"].values()),
        "recovered_pre_capture_metadata_sha256": prior_digest,
        "resumed_repository": resume,
        "snapshots_after_capture_failure": 0,
        "snapshots_after_successful_capture": len(snapshots),
        "restored_snapshot_id": snapshot,
        "restored_file_count": len(files),
        "restored_issue_counts": {name: len(entries) for name, entries in records.items()},
        "resumed_issue_counts": {name: len(entries) for name, entries in resumed.items()},
        "late_issue_git_content_and_attachment_http": 404,
        "restored_database_git_and_attachment_match": True,
        "restored_archive_and_resume_verified": True,
        "restored_restart_verified": True,
        "global_write_freeze_verified": False,
        "production_clearance": False,
        "formal_acceptance": False,
    }
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    gitea, restic, template, cron_names, out = [Path(arg).resolve() for arg in sys.argv[1:6]]
    assert __debug__ and sys.flags.isolated
    assert (digest(gitea), digest(restic)) == (SQLITE["GITEA_SHA256"], SQLITE["RESTIC_SHA256"])
    assert os.geteuid() and not os.getgroups()
    status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    assert status["NoNewPrivs"].strip() == "1"
    assert all(int(status[key].strip(), 16) == 0 for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"))
    assert [row["ifname"] for row in json.loads(subprocess.check_output(["ip", "-json", "link", "show"]))] == ["lo"]
    assert not json.loads(subprocess.check_output(["ip", "-json", "route", "show", "default"]))
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="r98-gitea-dual-archive-") as work:
        exercise(gitea, restic, template, cron_names, out, Path(work), sys.argv[6])
