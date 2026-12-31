"""D07 native SQLite fixture. No production data, model loading or authorization.
Adapted from the D07 migration fixture, upstream SQLite wal-10 tests, the
sqlite-vec partition-key examples and the R98 interrupted Restic test.
See manifests/r98-d07-same-width-origins.json for revisions and scope.
"""
import hashlib
import json
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys


ROOT = Path(sys.argv[1])
WORK = ROOT / "work"
DB = WORK / "memory.sqlite"
EXT = ROOT / "component" / "vec0.so"
RAW = ("SELECT version_rowid,record_id,version,project_ref,source_ref,trust,body "
       "FROM memory_current ORDER BY record_id")
TABLES = {"old-4": "old_vec", "new-4": "new_vec"}
OLD = {"alpha text": [1, 0, 0, 0], "beta text": [0, 1, 0, 0], "other text": [1, 0, 0, 0]}
NEW = {"alpha text": [0, 1, 0, 0], "beta text": [1, 0, 0, 0], "other text": [1, 0, 0, 0]}


def connect(path):
    with EXT.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == (
            "e3047f71f34151cfbe8c643c5228854137c75cbff4129c5b025e1446591058a2")
    db = sqlite3.connect(path, timeout=0, isolation_level=None)
    db.enable_load_extension(True)
    try:
        db.load_extension(str(EXT))
    finally:
        db.enable_load_extension(False)
    assert db.execute("SELECT vec_version()").fetchone() == ("v0.1.9",)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA synchronous=FULL")
    assert db.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
    return db


def generation(db):
    return db.execute("SELECT generation FROM fixture_active WHERE slot=1").fetchone()[0]


def insert_rows(db, key, vectors):
    rows = db.execute(RAW).fetchall()
    for rowid, _, _, project, _, _, body in rows:
        db.execute("INSERT INTO " + TABLES[key] +
                   "(rowid,embedding,project_id,space_id) VALUES(?,vec_f32(?),?,?)",
                   (rowid, json.dumps(vectors[body]), int(project), key))
    return rows


def hits(db, project, space):
    # Deliberately keep the request's space separate from the active table.
    # With the same width, a dimension check alone cannot distinguish these fixtures.
    assert db.in_transaction
    table = TABLES[generation(db)]
    return [r[0] for r in db.execute(
        "SELECT m.record_id FROM " + table +
        " v JOIN memory_current m ON m.version_rowid=v.rowid "
        "WHERE v.embedding MATCH ? AND v.k=? AND v.project_id=? AND v.space_id=? "
        "ORDER BY v.distance", ("[1,0,0,0]", 3, project, space))]


def verify(db, active, source):
    assert db.in_transaction, "read key and rows in one snapshot"
    other = "new-4" if active == "old-4" else "old-4"
    assert generation(db) == active
    assert db.execute(RAW).fetchall() == source
    assert hits(db, 1, active) == (["a", "b"] if active == "old-4" else ["b", "a"])
    assert hits(db, 2, active) == ["c"]
    assert hits(db, 3, active) == []
    assert hits(db, 1, other) == hits(db, 2, other) == hits(db, 1, "unknown") == []
    assert db.execute("SELECT m.record_id FROM memory_fts JOIN memory_current m "
                      "ON m.version_rowid=memory_fts.rowid WHERE memory_fts MATCH ?",
                      ("alpha",)).fetchall() == [("a",)]
    return [active, hits(db, 1, active), hits(db, 2, active)]


def snapshot(db, key, source):
    db.execute("BEGIN")
    result = verify(db, key, source)
    db.execute("COMMIT")
    return result


def stage(writer):
    writer.execute("BEGIN IMMEDIATE")
    assert generation(writer) == "old-4"
    assert len(insert_rows(writer, "new-4", NEW)) == 3
    assert writer.execute("UPDATE fixture_active SET generation='new-4' WHERE slot=1").rowcount == 1
    assert hits(writer, 1, "new-4") == ["b", "a"]


def busy(db, sql, wanted):
    try:
        db.execute(sql)
    except sqlite3.OperationalError as exc:
        assert exc.sqlite_errorcode == wanted, (exc.sqlite_errorcode, wanted)
        return exc.sqlite_errorname
    raise AssertionError("unexpected write")


def copy_and_reopen(db, name):
    dest = WORK / name
    assert not dest.exists()
    other = sqlite3.connect(dest)
    try:
        db.backup(other, pages=8)
    finally:
        other.close()
    restored = connect(dest)
    assert restored.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
    assert restored.execute("PRAGMA foreign_key_check").fetchall() == []
    return restored


def main():
    assert not DB.exists()
    c = connect(DB)
    c.executescript((ROOT / "component" / "operational.sql").read_text())
    for record, project, body in [("a", "1", "alpha text"), ("b", "1", "beta text"),
                                  ("c", "2", "other text")]:
        c.execute("INSERT INTO memory_version(record_id,version,layer,category,source_kind,"
                  "source_ref,trust,project_ref,state,body) VALUES(?,1,'M3','knowledge',"
                  "'internal_execution',?,'verified_source',?,'active',?)",
                  (record, "fixture:" + record, project, body))
    c.executescript("""
        CREATE TABLE fixture_active(slot INTEGER PRIMARY KEY CHECK(slot=1), generation TEXT NOT NULL);
        INSERT INTO fixture_active VALUES(1,'old-4');
        CREATE VIRTUAL TABLE old_vec USING vec0(embedding float[4] distance_metric=cosine,
            project_id integer partition key, space_id text partition key);
        CREATE VIRTUAL TABLE new_vec USING vec0(embedding float[4] distance_metric=cosine,
            project_id integer partition key, space_id text partition key);
    """)
    source = insert_rows(c, "old-4", OLD)
    events = {"before": snapshot(c, "old-4", source)}

    # Only interrupt our own child. It has updated both the vectors and pointer
    # inside the same open transaction and has not committed either change.
    process = subprocess.Popen([sys.executable, "-IB", __file__, str(ROOT), "writer"],
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert process.stdout.readline().strip() == "staged"
        assert process.poll() is None
        events["during_write"] = snapshot(c, "old-4", source)
        events["other_writer"] = busy(c, "BEGIN IMMEDIATE", sqlite3.SQLITE_BUSY)
        process.kill()
        events["interrupted_writer"] = process.wait(10)
        assert process.returncode == -signal.SIGKILL
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(10)
        process.stdin.close()
        process.stdout.close()
    c.close()
    c = connect(DB)
    assert c.execute("SELECT count(*) FROM new_vec").fetchone() == (0,)
    events["reopened_after_interruption"] = snapshot(c, "old-4", source)

    # SQLite wal-10: a stale reader cannot be upgraded to a writer. Exercise
    # a real new source version on a disposable backup of this exact corpus.
    stale = copy_and_reopen(c, "changed.sqlite")
    other = connect(WORK / "changed.sqlite")
    stale.execute("BEGIN")
    verify(stale, "old-4", source)
    other.execute("INSERT INTO memory_version(record_id,version,layer,category,source_kind,"
                  "source_ref,trust,project_ref,state,body) VALUES('b',2,'M3','knowledge',"
                  "'internal_execution','fixture:b2','verified_source','1','active','revised text')")
    events["stale_publisher"] = busy(stale, "UPDATE fixture_active SET generation='new-4' "
                                   "WHERE slot=1", sqlite3.SQLITE_BUSY_SNAPSHOT)
    stale.execute("ROLLBACK")
    stale.execute("BEGIN")
    assert generation(stale) == "old-4"
    assert hits(stale, 1, "old-4") == ["a"]  # superseded row is absent
    assert stale.execute(RAW).fetchall()[1][2] == 2
    stale.execute("COMMIT")
    stale.close()
    other.close()

    reader = connect(DB)
    reader.execute("BEGIN")
    verify(reader, "old-4", source)
    stage(c)
    c.execute("COMMIT")
    events["reader_through_commit"] = verify(reader, "old-4", source)
    observer = connect(DB)
    events["new_connection_view"] = snapshot(observer, "new-4", source)
    observer.close()
    reader.execute("COMMIT")
    restored = copy_and_reopen(c, "published.sqlite")
    events["published_backup"] = snapshot(restored, "new-4", source)
    restored.close()

    reader.execute("BEGIN")
    verify(reader, "new-4", source)
    c.execute("BEGIN IMMEDIATE")
    assert c.execute("UPDATE fixture_active SET generation='old-4' WHERE slot=1").rowcount == 1
    c.execute("COMMIT")
    events["reader_through_rollback"] = verify(reader, "new-4", source)
    reader.execute("COMMIT")
    events["after_rollback"] = snapshot(reader, "old-4", source)
    reader.close()
    restored = copy_and_reopen(c, "restored.sqlite")
    events["rolled_back_backup"] = snapshot(restored, "old-4", source)
    for db in (c, restored):
        for table in TABLES.values():
            assert db.execute("SELECT count(*) FROM " + table).fetchone() == (3,)
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        db.close()
    return dict(events=events, dimension=4, source_records=3, sqlite=sqlite3.sqlite_version,
                vec="v0.1.9", synthetic=True, semantic_migration=False, admission=False)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("fixture requires active assertions")
    os.umask(0o077)
    if sys.argv[2:] == ["writer"]:
        conn = connect(DB)
        stage(conn)
        print("staged", flush=True)
        sys.stdin.read(1)
        conn.rollback()
        conn.close()
    elif len(sys.argv) == 2:
        print(json.dumps(main(), sort_keys=True))
    else:
        raise ValueError("unknown fixture")
