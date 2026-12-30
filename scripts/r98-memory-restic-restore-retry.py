#!/usr/bin/env python3
"""Exercise native restore retries on two isolated copies of the R98 synthetic pair."""

import json
import os
from pathlib import Path
import runpy
import secrets
import sqlite3
import stat
import subprocess
import sys
import tempfile


if not __debug__:
    raise RuntimeError("verification requires assertions")

# Reuse the staged SQL fixture without running the earlier stream backup exercise.
fixture = runpy.run_path(str(Path(__file__).with_name("r98-memory-restic-stream-recovery.py")))
DATABASES = fixture["DATABASES"]
sha256 = fixture["sha256"]
open_db = fixture["open_db"]


def inventory(root):
    if {p.name for p in root.iterdir()} != set(DATABASES):
        raise ValueError("unexpected file set")
    result = {}
    for name in DATABASES:
        path = root / name
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("unexpected file type")
        result[name] = [sha256(path), info.st_size, info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)]
    return result


def pair(a, b):
    x = a.execute("SELECT version,body FROM memory_current WHERE record_id='stream'").fetchall()
    y = b.execute("SELECT version,body FROM governance_current WHERE record_id='stream'").fetchall()
    if len(x) != 1 or x != y:
        raise ValueError("inconsistent paired generation")
    generation, marker = x[0]
    if marker != f"generation{generation}":
        raise ValueError("invalid generation token")
    rows = a.execute(
        """SELECT m.version FROM memory_fts JOIN memory_current m
           ON m.version_rowid=memory_fts.rowid
           WHERE memory_fts MATCH ? AND m.record_id='stream'""",
        (marker,),
    ).fetchall()
    if rows != [(generation,)]:
        raise ValueError("FTS generation mismatch")
    return generation


def integrity(*databases):
    for db in databases:
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("database integrity failure")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("foreign key failure")


def verify(root, generation, expected):
    if inventory(root) != expected:
        raise ValueError("inventory mismatch")
    with open_db(root / DATABASES[0], "ro") as a, open_db(root / DATABASES[1], "ro") as b:
        integrity(a, b)
        if pair(a, b) != generation:
            raise ValueError("unexpected generation")


def exercise(binary, out, schemas, base, limit):
    def save(label, value):
        (out / f"{label}.json").write_text(json.dumps(value, indent=2) + "\n")

    first, second = fixture["build_fixture"](base, schemas)
    old, new = inventory(first), inventory(second)
    verify(first, 1, old)
    verify(second, 2, new)
    op, gov = DATABASES
    assert new[gov][1] < limit < new[op][1]
    save("expected-pairs", [old, new])
    password = base / "password"
    password.write_text(secrets.token_hex(32) + "\n")
    repo = base / "repository"
    restic = [str(binary), "--no-cache", "--repo", str(repo), "--password-file", str(password)]

    def run(label, *args, cwd=base, fsize=None, expected=0):
        prefix = [] if fsize is None else ["prlimit", f"--fsize={fsize}:{fsize}", "--"]
        cmd = [*prefix, *restic, *args]
        save(label + ".command", {"cwd": str(cwd), "argv": cmd})
        result = subprocess.run(cmd, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, timeout=60)
        (out / f"{label}.stdout").write_bytes(result.stdout)
        (out / f"{label}.stderr").write_bytes(result.stderr)
        (out / f"{label}.exit").write_text(f"{result.returncode}\n")
        if result.returncode != expected:
            raise RuntimeError(f"{label} exited {result.returncode}, expected {expected}")
        return result

    def snapshots(label):
        rows = json.loads(run(label, "snapshots", "--json").stdout)
        assert len(rows) == 2 and all(len(r["tags"]) == 1 and len(r["id"]) == 64 for r in rows)
        result = {r["tags"][0]: r["id"] for r in rows}
        assert set(result) == {"generation1", "generation2"} and len(set(result.values())) == 2
        return result

    def restore(label, sid, root, *args, **kwargs):
        return run(label, "restore", sid, "--target", str(root), "-vv", "--json", *args, **kwargs)

    def actions(result, expected):
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        files = [r for r in rows if r["message_type"] == "verbose_status"]
        assert len(files) == len(expected)
        assert {r["item"]: r["action"] for r in files} == expected
        summary, = [r for r in rows if r["message_type"] == "summary"]
        assert summary.get("files_skipped", 0) == list(expected.values()).count("unchanged")
        assert summary.get("files_restored", 0) == len(expected) - summary.get("files_skipped", 0)

    run("version", "version")
    run("init", "init")
    for src in (first, second):
        run("backup-" + src.name, "backup", "--tag", src.name, "--json", ".", cwd=src)
    retained = snapshots("before")
    one, two = retained["generation1"], retained["generation2"]
    active, stage, mixed, rollback = (base / n for n in ("active", "stage", "mixed", "rollback"))
    restore("restore-active", one, active, "--verify")
    verify(active, 1, old)
    held = []
    with open_db(active / op, "ro") as a, open_db(active / gov, "ro") as b:
        a.execute("BEGIN")
        b.execute("BEGIN")

        def check_active(checkpoint):
            assert a.in_transaction and b.in_transaction and pair(a, b) == 1
            verify(active, 1, old)
            held.append(checkpoint)

        check_active("before")
        # A child-only file limit forces an actual write error. Do not retry
        # on the live pair or alter process limits for any other command.
        restore("stage-governance", two, stage, "--include", gov, "--verify")
        failed = restore("interrupted", two, stage, "--verify", fsize=limit, expected=1)
        assert b"file too large" in failed.stderr.lower() and op.encode() in failed.stderr
        partial = inventory(stage)
        save("partial", partial)
        assert partial[gov] == new[gov] and partial[op][1] == limit
        assert (stage / op).read_bytes() == (second / op).read_bytes()[:limit]
        check_active("write-failure")
        assert snapshots("after-failure") == retained
        run("check-after-failure", "check", "--read-data")

        # Restic documents that "never" leaves existing files untouched.
        # Its exit status alone is not a content or consistency check.
        skipped = restore("skip-existing", two, stage, "--overwrite", "never", "--verify")
        actions(skipped, {"/" + op: "unchanged", "/" + gov: "unchanged"})
        assert inventory(stage) == partial
        try:
            verify(stage, 2, new)
        except ValueError as exc:
            assert str(exc) == "inventory mismatch"
            save("rejected-partial", {"reason": str(exc), "observed": inventory(stage)})
        else:
            raise AssertionError("incomplete pair accepted")
        check_active("skipped")
        repair = {"/" + op: "updated", "/" + gov: "unchanged"}
        actions(restore("preview", two, stage, "--dry-run", "--overwrite", "always"), repair)
        assert inventory(stage) == partial
        actions(restore("retry", two, stage, "--overwrite", "always", "--verify"), repair)
        verify(stage, 2, new)
        save("repaired", inventory(stage))
        check_active("repaired")

        # Two successful selective restores can also leave individually
        # healthy databases from different snapshots. Reject by generation.
        restore("mixed-operational", one, mixed, "--include", op, "--verify")
        restore("mixed-governance", two, mixed, "--include", gov, "--verify")
        assert inventory(mixed) == {op: old[op], gov: new[gov]}
        with open_db(mixed / op, "ro") as x, open_db(mixed / gov, "ro") as y:
            integrity(x, y)
            try:
                pair(x, y)
            except ValueError as exc:
                assert str(exc) == "inconsistent paired generation"
                save("rejected-mixed", {"reason": str(exc), "observed": inventory(mixed)})
            else:
                raise AssertionError("mixed generations accepted")
        check_active("mixed")
        actions(restore("retry-mixed", two, mixed, "--overwrite", "always", "--verify"), repair)
        verify(mixed, 2, new)
        save("repaired-mixed", inventory(mixed))
        check_active("repaired-mixed")
        restore("rollback", one, rollback, "--verify")
        verify(rollback, 1, old)
        save("rollback-pair", inventory(rollback))
        check_active("restored-old-copy")

    assert snapshots("after") == retained
    run("check-final", "check", "--read-data")
    assert not list((repo / "locks").iterdir())
    verify(first, 1, old)
    verify(second, 2, new)
    verify(active, 1, old)
    save("active-final", inventory(active))
    save("result", {
        "restic_sha256": sha256(binary),
        "sqlite_version": sqlite3.sqlite_version,
        "synthetic_only": True,
        "write_failure_exit": failed.returncode,
        "retained_prefix_bytes": limit,
        "operational_bytes": new[op][1],
        "skip_existing_exit": skipped.returncode,
        "partial_rejected": True,
        "mixed_generation_rejected_after_integrity_checks": True,
        "same_snapshot_repaired_pairs": 2,
        "active_generation_one_read_checkpoints": held,
        "read_only_snapshots": retained,
        "generation_one_rollback_copy_verified": True,
        "repository_read_data_checks": 2,
        "in_place_active_replacement": False,
        "physical_power_loss_verified": False,
        "production_writer_fence_verified": False,
        "formal_acceptance": False,
    })


def main():
    binary, out, schemas = (Path(value).resolve() for value in sys.argv[1:4])
    limit = int(sys.argv[4])
    assert limit in (131072, 196608)
    assert os.geteuid() != 0
    assert sha256(binary) == fixture["BINARY_SHA256"]
    links = json.loads(subprocess.check_output(["ip", "-json", "link", "show"]))
    assert [link["ifname"] for link in links] == ["lo"]
    assert not json.loads(subprocess.check_output(["ip", "-json", "route", "show", "default"]))
    lines = Path("/proc/self/status").read_text().splitlines()
    fields = dict(line.split(":", 1) for line in lines if ":" in line)
    assert fields["NoNewPrivs"].strip() == "1"
    assert all(int(fields[key].strip(), 16) == 0 for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"))
    assert not os.getgroups()
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="r98-restore-retry-") as work:
        exercise(binary, out, schemas, Path(work), limit)
    return 0


if __name__ == "__main__":
    sys.exit(main())
