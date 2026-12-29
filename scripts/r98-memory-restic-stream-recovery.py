#!/usr/bin/env python3
"""Verify the native Restic stream backup lifecycle on synthetic SQLite pairs."""

import contextlib
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time


DATABASES = ("operational.sqlite", "governance.sqlite")
ARCHIVE = "memory-pair.tar"
BINARY_SHA256 = "2fabe197423e8edeb663f2ad7e990025e4300ed07c0db2bb44bc34e861adc78b"
PREFIX_BYTES = 131072


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def produce(archive, marker, mode):
    # Keep stdout open after writing a bounded prefix. The test controller
    # can interrupt the real Restic process without altering repository data.
    with archive.open("rb") as source:
        prefix = source.read(PREFIX_BYTES)
        assert len(prefix) == PREFIX_BYTES and source.read(1)
    sys.stdout.buffer.write(prefix)
    sys.stdout.buffer.flush()
    pending = marker.with_suffix(".pending")
    pending.write_text(f"{len(prefix)}\n")
    pending.replace(marker)
    if mode == "fail":
        print("synthetic application export aborted", file=sys.stderr)
        return 23
    assert mode == "wait"
    time.sleep(120)
    return 24


def open_db(path, mode):
    return contextlib.closing(sqlite3.connect(path.as_uri() + "?mode=" + mode, uri=True))


def write_pair(path, generation):
    marker = f"generation{generation}"
    with open_db(path / DATABASES[0], "rw") as db:
        db.execute(
            """INSERT INTO memory_version
               (record_id,version,layer,category,source_kind,source_ref,trust,state,body)
               VALUES ('stream',?,'M3','project','internal_execution','synthetic',
                       'verified_source','active',?)""",
            (generation, marker),
        )
        db.commit()
    with open_db(path / DATABASES[1], "rw") as db:
        db.execute(
            """INSERT INTO governance_version
               (record_id,version,category,approval_ref,source_ref,state,body)
               VALUES ('stream',?,'project','fixture-approval','synthetic','active',?)""",
            (generation, marker),
        )
        db.commit()


def build_fixture(base, schemas):
    first = base / "generation1"
    first.mkdir(mode=0o700)
    for db_file, schema in zip(
        DATABASES, ("r98-operational-memory.sql", "r98-governance-memory.sql"), strict=True
    ):
        with contextlib.closing(sqlite3.connect(first / db_file)) as db:
            db.executescript((schemas / schema).read_text())
    with open_db(first / DATABASES[0], "rw") as db:
        # Legitimate append-only synthetic records make the archive longer
        # than the test prefix. The application schemas remain unchanged.
        db.executemany(
            """INSERT INTO memory_version
               (record_id,version,layer,category,source_kind,source_ref,trust,state,body)
               VALUES (?,1,'M3','project','internal_execution','synthetic',
                       'verified_source','active',?)""",
            [(f"sample-{n}", "synthetic history item " * 2048) for n in range(10)],
        )
        db.commit()
    write_pair(first, 1)
    second = base / "generation2"
    shutil.copytree(first, second)
    write_pair(second, 2)
    return first, second


def seal_pair(directory, target):
    with tarfile.open(target, "w", format=tarfile.USTAR_FORMAT) as archive:
        for name in DATABASES:
            source = directory / name
            member = archive.gettarinfo(str(source), arcname=name)
            member.uid = member.gid = member.mtime = 0
            member.uname = member.gname = ""
            with source.open("rb") as stream:
                archive.addfile(member, stream)


def prove_restored(directory, expected, generation):
    marker = f"generation{generation}"
    with tarfile.open(directory / ARCHIVE, "r:") as archive:
        members = archive.getmembers()
        assert [member.name for member in members] == list(DATABASES)
        for member in members:
            original = expected / member.name
            assert member.isfile() and member.size == original.stat().st_size
            content = archive.extractfile(member).read()
            assert hashlib.sha256(content).hexdigest() == sha256(original)
            (directory / member.name).write_bytes(content)
    with open_db(directory / DATABASES[0], "ro") as a, open_db(directory / DATABASES[1], "ro") as b:
        assert all(db.execute("PRAGMA integrity_check").fetchone() == ("ok",) for db in (a, b))
        assert a.execute("SELECT version,body FROM memory_current WHERE record_id='stream'").fetchall() == [
            (generation, marker)
        ]
        assert b.execute("SELECT version,body FROM governance_current WHERE record_id='stream'").fetchall() == [
            (generation, marker)
        ]
        assert a.execute(
            """SELECT m.version FROM memory_fts JOIN memory_current m
               ON m.version_rowid=memory_fts.rowid
               WHERE memory_fts MATCH ? AND m.record_id='stream'""",
            (marker,),
        ).fetchall() == [(generation,)]


def exercise(binary, out, schemas, base):
    first, second = build_fixture(base, schemas)
    first_tar, second_tar = base / "first.tar", base / "second.tar"
    seal_pair(first, first_tar)
    seal_pair(second, second_tar)
    password = base / "password"
    password.write_text(secrets.token_hex(32) + "\n")
    password.chmod(0o600)
    repo = base / "repository"
    restic = [str(binary), "--no-cache", "--repo", str(repo), "--password-file", str(password)]
    backup = ["backup", "--stdin-from-command", "--stdin-filename", ARCHIVE]
    command = [sys.executable, "-IB", str(Path(__file__).resolve()), "--produce", str(second_tar)]

    def run(label, *args, expected=0):
        result = subprocess.run([*restic, *args], capture_output=True, timeout=60, check=False)
        (out / f"{label}.stdout").write_bytes(result.stdout)
        (out / f"{label}.stderr").write_bytes(result.stderr)
        (out / f"{label}.exit").write_text(f"{result.returncode}\n")
        if result.returncode != expected:
            raise RuntimeError(f"{label} exited {result.returncode}, expected {expected}")
        return result.stdout

    def snapshots(label):
        rows = json.loads(run(label, "snapshots", "--json"))
        ids = {row["id"]: tuple(row["tags"]) for row in rows}
        assert len(ids) == len(rows) and all(len(snapshot) == 64 for snapshot in ids)
        return ids

    def lock_names():
        return {entry.name for entry in (repo / "locks").iterdir()}

    run("version", "version")
    run("init", "init")
    run("baseline-backup", *backup, "--tag", "retained", "--", "/bin/cat", str(first_tar))
    baseline = snapshots("before-interruptions")
    assert list(baseline.values()) == [("retained",)] and not lock_names()

    failed_marker = base / "failed-producer"
    run("producer-failure", *backup, "--tag", "failed", "--", *command, str(failed_marker), "fail", expected=1)
    assert int(failed_marker.read_text()) == PREFIX_BYTES
    assert snapshots("after-producer-failure") == baseline and not lock_names()

    waiting_marker = base / "waiting-producer"
    with (out / "interrupted-backup.stdout").open("wb") as stdout, (
        out / "interrupted-backup.stderr"
    ).open("wb") as stderr:
        process = subprocess.Popen(
            [*restic, *backup, "--tag", "interrupted", "--", *command, str(waiting_marker), "wait"],
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
            start_new_session=True,
        )
        try:
            for _ in range(300):
                if waiting_marker.exists():
                    break
                if process.poll() is not None:
                    raise RuntimeError("native backup exited before the held stream")
                time.sleep(0.1)
            assert int(waiting_marker.read_text()) == PREFIX_BYTES and process.poll() is None
            active = lock_names()
            assert len(active) == 1
            # Native unlock must not discard the lock of a running backup.
            run("unlock-while-backup-active", "unlock")
            assert lock_names() == active and process.poll() is None
            os.killpg(process.pid, signal.SIGKILL)
            stopped = process.wait(15)
            (out / "interrupted-backup.exit").write_text(f"{stopped}\n")
            assert stopped == -signal.SIGKILL and lock_names() == active
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(15)

    run("unlock-stale-backup", "unlock")
    assert not lock_names()
    assert snapshots("after-process-interruption") == baseline
    run("check-before-retry", "check", "--read-data")
    old_target = base / "restore-old"
    run("restore-retained", "restore", next(iter(baseline)), "--target", str(old_target), "--verify")
    assert sha256(old_target / ARCHIVE) == sha256(first_tar)
    prove_restored(old_target, first, 1)

    run("retry-backup", *backup, "--tag", "retry", "--", "/bin/cat", str(second_tar))
    final = snapshots("after-retry")
    assert len(final) == 2 and all(final.get(k) == v for k, v in baseline.items())
    new_id, = [k for k, tags in final.items() if tags == ("retry",)]
    new_target = base / "restore-retry"
    run("restore-retry", "restore", new_id, "--target", str(new_target), "--verify")
    assert sha256(new_target / ARCHIVE) == sha256(second_tar)
    prove_restored(new_target, second, 2)
    run("check-after-retry", "check", "--read-data")
    assert not lock_names()

    result = {
        "restic_sha256": sha256(binary),
        "sqlite_version": sqlite3.sqlite_version,
        "synthetic_only": True,
        "producer_prefix_bytes": PREFIX_BYTES,
        "producer_exit": 23,
        "restic_producer_failure_exit": 1,
        "restic_sigkill_exit": stopped,
        "active_lock_retained": True,
        "stale_lock_cleared_by_native_unlock": True,
        "snapshot_counts": [1, 1, 1, 2],
        "restored_paired_generation_versions": [1, 2],
        "restored_sqlite_bytes_equal": True,
        "native_integrity_and_fts_verified": True,
        "repository_read_data_checks": 2,
        "retained_archive_sha256": sha256(first_tar),
        "retry_archive_sha256": sha256(second_tar),
        "physical_power_loss_verified": False,
        "production_writer_fence_verified": False,
        "formal_acceptance": False,
    }
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")


def main():
    if sys.argv[1] == "--produce":
        archive, marker, mode = sys.argv[2:]
        return produce(Path(archive), Path(marker), mode)
    binary, out, schemas = map(lambda value: Path(value).resolve(), sys.argv[1:])
    assert os.geteuid() != 0
    assert sha256(binary) == BINARY_SHA256
    links = json.loads(subprocess.check_output(["ip", "-json", "link", "show"]))
    assert [link["ifname"] for link in links] == ["lo"]
    assert not json.loads(subprocess.check_output(["ip", "-json", "route", "show", "default"]))
    lines = Path("/proc/self/status").read_text().splitlines()
    fields = dict(line.split(":", 1) for line in lines if ":" in line)
    assert fields["NoNewPrivs"].strip() == "1"
    assert all(int(fields[key].strip(), 16) == 0 for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"))
    assert not os.getgroups()
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="r98-restic-stream-") as work:
        exercise(binary, out, schemas, Path(work))
    return 0


if __name__ == "__main__":
    sys.exit(main())
