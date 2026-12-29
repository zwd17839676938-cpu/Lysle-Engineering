#!/usr/bin/env python3
"""Verify a quiesced native Gitea database, Git tree and attachment restore."""

import base64
import configparser
from contextlib import closing, contextmanager
import getpass
import hashlib
import io
import json
import os
from pathlib import Path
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


DATABASE = "gitea.db"
ROOTS = {DATABASE, "gitea-repositories", "attachments"}
REPO = "/api/v1/repos/fixture/tasks"
PORT = 3002
FIXTURE = runpy.run_path(str(Path(__file__).with_name("r98-gitea-online-restic-recovery.py")))
request = FIXTURE["request"]
digest = FIXTURE["digest"]


@contextmanager
def service(gitea, template, state):
    state.mkdir(exist_ok=True)
    data = state / "data"
    data.mkdir(exist_ok=True)
    config = state / "app.ini"
    if not config.exists():
        settings = configparser.ConfigParser(interpolation=None)
        settings.optionxform = str
        settings.read_string("[DEFAULT]\n" + template.read_text())
        settings["DEFAULT"]["RUN_USER"] = getpass.getuser()
        settings["server"].update(APP_DATA_PATH=str(data), OFFLINE_MODE="true")
        settings["database"].update(PATH=str(data / DATABASE), SQLITE_JOURNAL_MODE="WAL")
        settings["repository"] = {"ROOT": str(data / "gitea-repositories")}
        settings["attachment"] = {"STORAGE_TYPE": "local", "PATH": str(data / "attachments"),
                                  "ALLOWED_TYPES": "text/plain"}
        settings["log"] = {"ROOT_PATH": str(state / "log")}
        settings["cron"] = {"ENABLED": "false"}
        raw = io.StringIO()
        settings.write(raw)
        config.write_text(raw.getvalue().removeprefix("[DEFAULT]\n"))
    command = [str(gitea), "--work-path", str(state), "--custom-path", str(state / "custom"), "--config", str(config)]
    with (state / "service.log").open("ab") as log:
        native = subprocess.Popen([*command, "web"], stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                assert native.poll() is None, ("Gitea exited before health check", native.returncode)
                try:
                    assert request(PORT, "/api/healthz", 200)["status"] == "pass"
                    break
                except (urllib.error.URLError, TimeoutError):
                    time.sleep(0.25)
            else:
                raise TimeoutError("Gitea health check")
            yield command, native
        finally:
            if native.poll() is None:
                native.terminate()
                try:
                    native.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    native.kill()
                    native.wait(timeout=5)
        assert native.returncode == 0, ("Gitea graceful stop", native.returncode)


def upload(issue, token, filename, content):
    boundary = secrets.token_hex(16)
    part = (f'--{boundary}\r\nContent-Disposition: form-data; name="attachment"; '
            f'filename="{filename}"\r\nContent-Type: text/plain\r\n\r\n').encode()
    payload = part + content + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{REPO}/issues/{issue}/assets", data=payload, headers={
        "Authorization": f"token {token}", "Content-Type": f"multipart/form-data; boundary={boundary}",
    })
    with urllib.request.urlopen(req, timeout=5) as response:
        assert response.status == 201
        asset = json.load(response)
    assert str(uuid.UUID(asset["uuid"])) == asset["uuid"]
    assert asset["name"] == filename and asset["size"] == len(content)
    assert asset["digest"] == "sha256:" + hashlib.sha256(content).hexdigest()
    return {field: asset[field] for field in ("id", "uuid", "name", "size", "digest")}


def assert_download(asset, token, expected=200):
    address = f"http://127.0.0.1:{PORT}/attachments/{asset['uuid']}"
    req = urllib.request.Request(address, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            assert response.geturl() == address and response.status == expected
            data = response.read(asset["size"] + 1)
            assert len(data) == asset["size"]
            assert "sha256:" + hashlib.sha256(data).hexdigest() == asset["digest"]
    except urllib.error.HTTPError as error:
        code = error.code
        error.close()
        assert code == expected, ("attachment download", code, expected)


def create_record(token, step):
    title = f"Quiesced backup generation {step}"
    issue = FIXTURE["write_issue"](PORT, token, title)
    attachment = upload(issue[0], token, f"attachment-{step}.txt", f"fixture attachment {step}\n".encode())
    filename = f"tracked-{step}.txt"
    content = f"fixture Git object {step}\n".encode()
    path = REPO + "/contents/" + filename
    result = request(PORT, path, 201, token, {
        "message": title, "content": base64.b64encode(content).decode(),
    })
    return {"issue": issue, "attachment": attachment, "file": filename, "commit": result["commit"]["sha"],
            "blob": result["content"]["sha"], "git_content_sha256": hashlib.sha256(content).hexdigest()}


def verify_records(token, records):
    assert FIXTURE["read_issues"](PORT, token) == [record["issue"] for record in records]
    for record in records:
        path = f"{REPO}/issues/{record['issue'][0]}/assets"
        assets = request(PORT, path, 200, token)
        attachment = record["attachment"]
        assert len(assets) == 1 and all(assets[0][field] == value for field, value in attachment.items())
        route = f"{REPO}/contents/{record['file']}?ref={record['commit']}"
        content = request(PORT, route, 200, token)
        assert content["sha"] == record["blob"] and content["encoding"] == "base64"
        assert hashlib.sha256(base64.b64decode(content["content"])).hexdigest() == record["git_content_sha256"]
        assert_download(attachment, token)


def inventory(root):
    assert {path.name for path in root.iterdir()} == ROOTS
    files = {}
    for path in sorted(root.rglob("*")):
        assert not path.is_symlink() and (path.is_dir() or path.is_file())
        if path.is_file():
            files[path.relative_to(root).as_posix()] = digest(path)
    assert {"gitea.db", "gitea-repositories/fixture/tasks.git/HEAD"} <= files.keys()
    return files


def verify_tree(root, records, out):
    db_path = root / DATABASE
    with closing(sqlite3.connect(db_path.as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
    git = ["git", "-C", str(root / "gitea-repositories/fixture/tasks.git")]
    fsck = subprocess.run([*git, "fsck", "--full", "--strict"], capture_output=True, timeout=30)
    out.write_bytes(fsck.stdout + fsck.stderr)
    out.with_suffix(".exit").write_text(f"{fsck.returncode}\n")
    assert fsck.returncode == 0, ("restored bare Git fsck", fsck.returncode)
    assert subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip() == records[-1]["commit"]
    for record in records:
        asset = record["attachment"]
        key = asset["uuid"]
        file = root / "attachments" / key[0] / key[1] / key
        assert "sha256:" + digest(file) == asset["digest"]
        blob = subprocess.check_output([*git, "cat-file", "blob", record["blob"]], timeout=15)
        assert hashlib.sha256(blob).hexdigest() == record["git_content_sha256"]
    if len(records) == 2:
        subprocess.run([*git, "merge-base", "--is-ancestor", records[0]["commit"], records[1]["commit"]],
                       check=True, timeout=15)


def exercise(gitea, restic, template, out, work):
    os.environ.update(HOME=str(work), TMPDIR=str(work))
    restic_pass = work / "restic.pass"
    restic_pass.write_text(secrets.token_hex(32) + "\n")
    native = [str(restic), "--no-cache", "--repo", str(work / "restic"), "--password-file", str(restic_pass)]

    def run(label, *args, cwd=None):
        run = subprocess.run([*native, *args], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, timeout=75)
        (out / f"{label}.stdout").write_bytes(run.stdout)
        (out / f"{label}.stderr").write_bytes(run.stderr)
        (out / f"{label}.exit").write_text(f"{run.returncode}\n")
        run.check_returncode()
        return run.stdout

    live = work / "live"
    fixture_password = secrets.token_hex(24)
    run("restic-init", "init")
    records = []
    sealed = []
    for gen in (1, 2):
        with service(gitea, template, live) as (command, child):
            if gen == 1:
                user = subprocess.run([*command, "admin", "user", "create", "--username", "fixture",
                                       "--email", "fixture@example.invalid", "--password", fixture_password,
                                       "--must-change-password=false"], capture_output=True, timeout=25)
                assert user.returncode == 0, ("fixture user", user.returncode)
                tokens = [
                    subprocess.check_output([*command, "admin", "user", "generate-access-token",
                                             "--username", "fixture", "--token-name", f"fixture-{access}",
                                             "--scopes", f"{access}:repository,{access}:issue,{access}:user", "--raw"],
                                            stderr=subprocess.DEVNULL, text=True, timeout=25).strip()
                    for access in ("write", "read")
                ]
                write_token, read_token = tokens
                assert request(PORT, "/api/v1/user/repos", 201, write_token,
                               {"name": "tasks", "private": True, "auto_init": True})["private"]
            records.append(create_record(write_token, gen))
            verify_records(read_token, records)
        assert child.returncode == 0
        bundle = work / f"freeze-{gen}"
        FIXTURE["freeze"](live / "data" / DATABASE, bundle / DATABASE)
        for directory in ("gitea-repositories", "attachments"):
            shutil.copytree(live / "data" / directory, bundle / directory, symlinks=True)
        files = inventory(bundle)
        (out / f"generation-{gen}.json").write_text(json.dumps({"records": records, "files": files}, indent=2) + "\n")
        log = run(f"backup-{gen}", "backup", "--json", "--tag", f"generation-{gen}", ".", cwd=bundle)
        events = [json.loads(line) for line in log.splitlines()]
        summary = [row for row in events if row["message_type"] == "summary"]
        assert len(summary) == 1
        sealed.append((summary[0]["snapshot_id"], files))

    snapshots = json.loads(run("snapshots", "snapshots", "--json"))
    assert len(snapshots) == 2
    assert [row["id"] for row in sorted(snapshots, key=lambda row: row["tags"])] == [row[0] for row in sealed]
    run("repository-check", "check", "--read-data")
    restored = []
    for gen, (snapshot, expected) in enumerate(sealed, start=1):
        state = work / f"restored-{gen}"
        data = state / "data"
        run(f"restore-{gen}", "restore", snapshot, "--target", str(data), "--verify")
        assert inventory(data) == expected
        verify_tree(data, records[:gen], out / f"restore-{gen}-git-fsck.log")
        # Preserve the digest-verified generation for the separate mixed-copy test.
        runtime = work / f"runtime-{gen}"
        shutil.copytree(state, runtime)
        with service(gitea, template, runtime):
            verify_records(read_token, records[:gen])
            if gen == 1:
                later = records[1]
                request(PORT, f"{REPO}/issues/{later['issue'][0]}", 404, read_token)
                request(PORT, f"{REPO}/contents/{later['file']}", 404, read_token)
                assert_download(later["attachment"], read_token, expected=404)
        restored.append(state)

    mixed = work / "mixed"
    mixed.mkdir()
    mixed_data = mixed / "data"
    mixed_data.mkdir()
    for root in ("gitea-repositories", DATABASE):
        source = restored[1] / "data" / root
        if source.is_dir():
            shutil.copytree(source, mixed_data / root)
        else:
            shutil.copyfile(source, mixed_data / root)
    shutil.copytree(restored[0] / "data/attachments", mixed_data / "attachments")
    assert inventory(mixed_data) != sealed[1][1]
    with service(gitea, template, mixed):
        issue = records[1]["issue"][0]
        asset = records[1]["attachment"]
        meta = request(PORT, f"{REPO}/issues/{issue}/assets/{asset['id']}", 200, read_token)
        assert meta["digest"] == asset["digest"]
        assert_download(records[0]["attachment"], read_token)
        assert_download(asset, read_token, expected=500)
    assert all(inventory(state / "data") == expected for state, (_, expected) in zip(restored, sealed, strict=True))

    result = {
        "sqlite_version": sqlite3.sqlite_version,
        "graceful_source_stops_before_capture": 2,
        "snapshot_ids": [row[0] for row in sealed],
        "restored_file_counts": [len(row[1]) for row in sealed],
        "restored_issue_counts": [1, 2],
        "restored_roots": sorted(ROOTS),
        "restore_verified_bytes": True,
        "native_sqlite_integrity_and_foreign_keys": True,
        "native_git_fsck_and_commit_ancestry": True,
        "native_api_git_content_and_attachment_bytes": True,
        "old_generation_missing_later_data_http": 404,
        "mixed_generation_metadata_http": 200,
        "mixed_generation_missing_blob_http": 500,
        "mixed_generation_prior_blob_http": 200,
        "full_gitea_instance_recovery_verified": False,
        "live_cross_store_atomic_backup_verified": False,
        "formal_acceptance": False,
    }
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    gitea, restic, template, out = [Path(arg).resolve() for arg in sys.argv[1:]]
    assert (digest(gitea), digest(restic)) == (FIXTURE["GITEA_SHA256"], FIXTURE["RESTIC_SHA256"])
    assert os.geteuid() and not os.getgroups()
    status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    assert status["NoNewPrivs"].strip() == "1"
    assert all(int(status[key].strip(), 16) == 0 for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"))
    assert [row["ifname"] for row in json.loads(subprocess.check_output(["ip", "-json", "link", "show"]))] == ["lo"]
    assert not json.loads(subprocess.check_output(["ip", "-json", "route", "show", "default"]))
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="r98-gitea-coherent-") as work:
        exercise(gitea, restic, template, out, Path(work))
