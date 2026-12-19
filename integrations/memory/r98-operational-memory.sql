-- R98 native SQLite candidate. Does not modify the AnythingLLM database.
-- V1.8.0 chapter 8: M1-M4 operational records; M5 has an independent store.
PRAGMA foreign_keys=ON;
BEGIN IMMEDIATE;
CREATE TABLE memory_version (
  record_id TEXT NOT NULL CHECK(length(record_id) BETWEEN 1 AND 128),
  version INTEGER NOT NULL CHECK(version>=1),
  layer TEXT NOT NULL CHECK(layer IN ('M1','M2','M3','M4')),
  category TEXT NOT NULL CHECK(category IN ('owner','goal','project','task','knowledge','experience','decision','system')),
  source_kind TEXT NOT NULL CHECK(source_kind IN ('owner_input','internal_execution','external_document','web','tool_output')),
  source_ref TEXT NOT NULL CHECK(length(source_ref)>0),
  trust TEXT NOT NULL CHECK(trust IN ('untrusted','verified_source')),
  project_ref TEXT,
  conflict_ref TEXT,
  created_at INTEGER NOT NULL DEFAULT (unixepoch()),
  expires_at INTEGER,
  state TEXT NOT NULL CHECK(state IN ('active','archived','deleted')),
  body TEXT NOT NULL,
  UNIQUE(record_id,version),
  CHECK(source_kind NOT IN ('external_document','web','tool_output') OR trust='untrusted'),
  CHECK(expires_at IS NULL OR expires_at>=created_at),
  CHECK(state<>'deleted' OR body='')
) STRICT;
CREATE INDEX memory_record_version ON memory_version(record_id,version DESC);
CREATE INDEX memory_layer_category ON memory_version(layer,category,project_ref);
CREATE VIRTUAL TABLE memory_fts USING fts5(body,content='memory_version',content_rowid='rowid');
CREATE TRIGGER memory_contiguous BEFORE INSERT ON memory_version
WHEN NEW.version<>COALESCE((SELECT MAX(version)+1 FROM memory_version WHERE record_id=NEW.record_id),1)
BEGIN SELECT RAISE(ABORT,'noncontiguous memory version'); END;
CREATE TRIGGER memory_no_update BEFORE UPDATE ON memory_version
BEGIN SELECT RAISE(ABORT,'append a new version'); END;
CREATE TRIGGER memory_no_delete BEFORE DELETE ON memory_version
BEGIN SELECT RAISE(ABORT,'append a tombstone'); END;
CREATE TRIGGER memory_index_insert AFTER INSERT ON memory_version
BEGIN INSERT INTO memory_fts(rowid,body) VALUES(NEW.rowid,NEW.body); END;
CREATE VIEW memory_latest AS
SELECT m.rowid AS version_rowid,m.* FROM memory_version m
WHERE m.version=(SELECT MAX(n.version) FROM memory_version n WHERE n.record_id=m.record_id);
CREATE VIEW memory_current AS
SELECT * FROM memory_latest WHERE state='active' AND (expires_at IS NULL OR expires_at>unixepoch());
PRAGMA user_version=1;
COMMIT;
