-- Native SQLite M5 companion store. The independent administrator path and
-- OS directory ownership are the enforcement boundary, not the SQL label.
-- These records do not grant runtime authorization.
PRAGMA foreign_keys=ON;
BEGIN IMMEDIATE;
CREATE TABLE governance_version (
  record_id TEXT NOT NULL CHECK(length(record_id) BETWEEN 1 AND 128),
  version INTEGER NOT NULL CHECK(version>=1),
  layer TEXT NOT NULL DEFAULT 'M5' CHECK(layer='M5'),
  category TEXT NOT NULL CHECK(category IN ('owner','goal','project','task','knowledge','experience','decision','system')),
  source_kind TEXT NOT NULL DEFAULT 'owner_approved' CHECK(source_kind='owner_approved'),
  approval_ref TEXT NOT NULL CHECK(length(approval_ref)>0),
  source_ref TEXT NOT NULL CHECK(length(source_ref)>0),
  created_at INTEGER NOT NULL DEFAULT (unixepoch()),
  state TEXT NOT NULL CHECK(state IN ('active','archived','deleted')),
  body TEXT NOT NULL,
  UNIQUE(record_id,version),
  CHECK(state<>'deleted' OR body='')
) STRICT;
CREATE TRIGGER governance_contiguous BEFORE INSERT ON governance_version
WHEN NEW.version<>COALESCE((SELECT MAX(version)+1 FROM governance_version WHERE record_id=NEW.record_id),1)
BEGIN SELECT RAISE(ABORT,'noncontiguous governance version'); END;
CREATE TRIGGER governance_no_update BEFORE UPDATE ON governance_version
BEGIN SELECT RAISE(ABORT,'append approved version'); END;
CREATE TRIGGER governance_no_delete BEFORE DELETE ON governance_version
BEGIN SELECT RAISE(ABORT,'append approved tombstone'); END;
CREATE VIEW governance_current AS
SELECT g.* FROM governance_version g WHERE g.state='active' AND
g.version=(SELECT MAX(n.version) FROM governance_version n WHERE n.record_id=g.record_id);
PRAGMA user_version=1;
COMMIT;
