#!/usr/bin/env python3
"""Exercise online SQLite backup and Restic interruption through the native Gitea issue API."""

import configparser
from contextlib import closing, contextmanager
import getpass
import hashlib
import io
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request


DATABASE = "gitea.db"
ISSUES = "/api/v1/repos/fixture/tasks/issues"
GITEA_SHA256 = "599f99d04349f94157337a89c3266d50caba905016114e4c9c98c2deec1e14ba"
RESTIC_SHA256 = "2fabe197423e8edeb663f2ad7e990025e4300ed07c0db2bb44bc34e861adc78b"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def request(port, path, status, token=None, body=None):
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"token {token}"
    if body is not None:
        headers["Content-Type"] = "application/json"
    payload = json.dumps(body).encode() if body is not None else None
    address = f"http://127.0.0.1:{port}{path}"
    req = urllib.request.Request(address, data=payload, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            assert response.status == status, (path, response.status, status)
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == status:
            error.close()
            return None
        raise AssertionError((path, error.code, status)) from None


def write_issue(port, token, title):
    issue = request(port, ISSUES, 201, token, {"title": title})
    assert issue["title"] == title and issue["state"] == "open"
    return [issue["number"], title]


def read_issues(port, token):
    rows = request(port, ISSUES + "?state=all&limit=10", 200, token)
    return sorted([row["number"], row["title"]] for row in rows)


@contextmanager
def gitea_service(binary, template, state, port, recovered_database=None, fixture_repositories=None):
    state.mkdir()
    data = state / "data"
    data.mkdir()
    if recovered_database is not None:
        shutil.copyfile(recovered_database, data / DATABASE)
        shutil.copytree(fixture_repositories, data / "gitea-repositories")

    settings = configparser.ConfigParser(interpolation=None)
    settings.optionxform = str
    settings.read_string("[DEFAULT]\n" + template.read_text())
    settings["DEFAULT"]["RUN_USER"] = getpass.getuser()
    settings["server"].update(
        HTTP_PORT=str(port), ROOT_URL=f"http://127.0.0.1:{port}/",
        APP_DATA_PATH=str(data), OFFLINE_MODE="true",
    )
    settings["database"].update(PATH=str(data / DATABASE), SQLITE_JOURNAL_MODE="WAL")
    settings["repository"] = {"ROOT": str(data / "gitea-repositories")}
    settings["log"] = {"ROOT_PATH": str(state / "log")}
    settings["cron"] = {"ENABLED": "false"}
    config = state / "app.ini"
    output = io.StringIO()
    settings.write(output)
    config.write_text(output.getvalue().removeprefix("[DEFAULT]\n"))
    command = [str(binary), "--work-path", str(state), "--custom-path", str(state / "custom"), "--config", str(config)]
    with (state / "service.log").open("wb") as log:
        running = subprocess.Popen([*command, "web"], stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                assert running.poll() is None, ("Gitea exited before health check", running.returncode)
                try:
                    assert request(port, "/api/healthz", 200)["status"] == "pass"
                    break
                except (urllib.error.URLError, TimeoutError):
                    time.sleep(0.25)
            else:
                raise TimeoutError("Gitea health check")
            yield command, running, data / DATABASE
        finally:
            if running.poll() is None:
                running.terminate()
                try:
                    running.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    running.kill()
                    running.wait(timeout=5)


def freeze(database, destination, during_copy=None):
    destination.parent.mkdir()
    progress = []

    def observe(status, remaining, total):
        progress.append([status, remaining, total])
        if len(progress) == 1 and during_copy is not None:
            assert status == sqlite3.SQLITE_OK and 0 < remaining < total
            during_copy()

    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=5)) as live:
        assert live.execute("PRAGMA journal_mode").fetchone() == ("wal",)
        with closing(sqlite3.connect(destination, timeout=5)) as frozen:
            live.backup(frozen, pages=8, progress=observe)
            assert frozen.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",)
    assert progress[-1][0:2] == [sqlite3.SQLITE_DONE, 0]
    return progress


def exercise(gitea, restic, template, producer, out, work):
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": str(work), "TMPDIR": str(work)}
    os.environ.update(env)
    password_file = work / "restic.pass"
    password_file.write_text(secrets.token_hex(32) + "\n")
    native = [str(restic), "--no-cache", "--repo", str(work / "restic"), "--password-file", str(password_file)]

    def run(label, *args, source=None):
        result = subprocess.run(
            [*native, *args], stdin=source, capture_output=True, timeout=60, env=env,
        )
        (out / f"{label}.stdout").write_bytes(result.stdout)
        (out / f"{label}.stderr").write_bytes(result.stderr)
        (out / f"{label}.exit").write_text(f"{result.returncode}\n")
        result.check_returncode()
        return result.stdout

    def snapshot_ids(label):
        return {entry["id"] for entry in json.loads(run(label, "snapshots", "--json"))}

    def restore(label, snapshot, original):
        dest = work / label
        run(label, "restore", snapshot, "--target", str(dest), "--verify")
        assert [p.name for p in dest.iterdir()] == [DATABASE]
        assert digest(dest / DATABASE) == digest(original)
        with closing(sqlite3.connect((dest / DATABASE).as_uri() + "?mode=ro", uri=True)) as db:
            assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
        return dest

    run("restic-version", "version")
    run("restic-init", "init")
    live = work / "live"
    baseline = work / "baseline" / DATABASE
    candidate = work / "candidate" / DATABASE
    port = 3002
    with gitea_service(gitea, template, live, port) as (command, service, live_db):
        create = subprocess.run(
            [*command, "admin", "user", "create", "--username", "fixture", "--email", "fixture@example.invalid",
             "--password", secrets.token_hex(24), "--must-change-password=false"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=25,
        )
        assert create.returncode == 0, ("Gitea fixture user creation", create.returncode)
        tokens = []
        for access in ("write", "read"):
            token = subprocess.check_output(
                [*command, "admin", "user", "generate-access-token", "--username", "fixture",
                 "--token-name", access, "--scopes", f"{access}:repository,{access}:issue,{access}:user", "--raw"],
                stderr=subprocess.DEVNULL, text=True, timeout=25,
            ).strip()
            assert token
            tokens.append(token)
        write_token, read_token = tokens
        assert request(port, "/api/v1/user/repos", 201, write_token,
                       {"name": "tasks", "private": True, "auto_init": True})["private"]
        first = [write_issue(port, write_token, "Before online backup")]
        freeze(live_db, baseline)
        backup = ["backup", "--stdin-filename", DATABASE]
        with baseline.open("rb") as data:
            run("baseline-backup", *backup, "--stdin", source=data)
        before = snapshot_ids("baseline-snapshots")
        assert len(before) == 1

        included = first.copy()
        progress = freeze(live_db, candidate, lambda: included.append(
            write_issue(port, write_token, "Committed while SQLite copy was in progress")))
        (out / "sqlite-online-progress.json").write_text(json.dumps(progress) + "\n")
        assert read_issues(port, read_token) == included

        marker = work / "partial"
        interrupted = [*native, *backup, "--stdin-from-command", "--",
                       sys.executable, "-IB", str(producer), "--produce", str(candidate), str(marker), "wait"]
        with (out / "interrupted.stdout").open("wb") as stdout, (out / "interrupted.stderr").open("wb") as stderr:
            process = subprocess.Popen(
                interrupted, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, start_new_session=True, env=env,
            )
            try:
                for _ in range(120):
                    assert process.poll() is None, ("Restic exited before stream marker", process.returncode)
                    if marker.is_file():
                        break
                    time.sleep(0.10)
                assert marker.read_text().strip() == "131072"
                later = write_issue(port, write_token, "Committed during the interrupted Restic stream")
                assert service.poll() is process.poll() is None
            finally:
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGKILL)
                fault_exit = process.wait(timeout=10)
                (out / "interrupted.exit").write_text(f"{fault_exit}\n")
        assert fault_exit == -signal.SIGKILL
        assert snapshot_ids("interrupted-snapshots") == before
        assert read_issues(port, read_token) == [*included, later]

        run("unlock", "unlock")
        run("check-after-interruption", "check", "--read-data")
        with candidate.open("rb") as data:
            run("retry-backup", *backup, "--stdin", source=data)
        after = snapshot_ids("retry-snapshots")
        assert len(after) == 2 and before < after
        run("check-after-retry", "check", "--read-data")
        old_image = restore("restore-baseline", next(iter(before)), baseline)
        new_image = restore("restore-retry", next(iter(after - before)), candidate)

        recovered = []
        for label, image, expected in (("old-instance", old_image, first), ("retry-instance", new_image, included)):
            with gitea_service(gitea, template, work / label, 3003, image / DATABASE,
                               live / "data/gitea-repositories"):
                rows = read_issues(3003, read_token)
                assert rows == expected
                request(3003, ISSUES + f"/{later[0]}", 404, read_token)
                recovered.append(rows)
        assert read_issues(port, read_token) == [*included, later]

    result = {
        "sqlite_version": sqlite3.sqlite_version,
        "gitea_executable_sha256": digest(gitea),
        "restic_executable_sha256": digest(restic),
        "sqlite_first_backup_step": progress[0],
        "committed_during_sqlite_copy": included[-1],
        "committed_during_restic_stream": later,
        "restic_stream_prefix_bytes": 131072,
        "interrupted_exit": fault_exit,
        "snapshot_counts": [1, 1, 2],
        "recovered_api_issues": recovered,
        "live_api_issues": [*included, later],
        "repository_read_data_checks": 2,
        "restored_database_bytes_equal": True,
        "sqlite_integrity_and_foreign_keys_verified": True,
        "physical_power_loss_verified": False,
        "complete_gitea_instance_recovery_verified": False,
        "live_m3_m5_integration_verified": False,
        "formal_acceptance": False,
    }
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    gitea, restic, template, producer, out = [Path(arg).resolve() for arg in sys.argv[1:]]
    assert (digest(gitea), digest(restic)) == (GITEA_SHA256, RESTIC_SHA256)
    assert os.geteuid() and not os.getgroups()
    status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    assert status["NoNewPrivs"].strip() == "1"
    assert all(int(status[key].strip(), 16) == 0 for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"))
    assert [row["ifname"] for row in json.loads(subprocess.check_output(["ip", "-json", "link", "show"]))] == ["lo"]
    assert not json.loads(subprocess.check_output(["ip", "-json", "route", "show", "default"]))
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="r98-gitea-online-") as work:
        exercise(gitea, restic, template, producer, out, Path(work))
