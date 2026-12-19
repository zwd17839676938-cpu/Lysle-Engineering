#!/usr/bin/env python3
"""Native SQLite schema and real OS identity boundary regression, synthetic records only."""
import hashlib,json,os,pathlib,shutil,sqlite3,subprocess,sys,tempfile,time
def denied(action):
    try:action()
    except (sqlite3.Error,PermissionError):return True
    raise AssertionError('unexpectedly allowed operation')
def connect(p,mode='rw'):
    return sqlite3.connect(pathlib.Path(p).as_uri()+'?mode='+mode,uri=True,isolation_level=None)
def digest(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def snapshot(src,dst):
    with connect(src,'ro') as a,sqlite3.connect(dst) as b:
        a.backup(b)
        assert b.execute('PRAGMA integrity_check').fetchone()==('ok',)
def runtime(op,gov,result):
    assert os.geteuid()==65534 and not os.getgroups()
    db=connect(op)
    def insert(r,v,layer,category,kind,trust,body,state='active',expires=None,created=None):
        db.execute('INSERT INTO memory_version(record_id,version,layer,category,source_kind,source_ref,trust,project_ref,conflict_ref,created_at,expires_at,state,body) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(r,v,layer,category,kind,'fixture:'+r,trust,'fixture-project',None,created or int(time.time()),expires,state,body))
    categories=('owner','goal','project','task','knowledge','experience','decision','system')
    for i,c in enumerate(categories):
        insert('r'+str(i),1,'M'+str(i%4+1),c,'internal_execution','verified_source','initialword '+c)
    assert db.execute('SELECT count(DISTINCT layer),count(DISTINCT category) FROM memory_current').fetchone()==(4,8)
    insert('r0',2,'M3','owner','owner_input','verified_source','updatedword')
    def hits(word):
        return db.execute('SELECT c.record_id FROM memory_fts JOIN memory_current c ON c.version_rowid=memory_fts.rowid WHERE memory_fts MATCH ? ORDER BY c.record_id',(word,)).fetchall()
    assert hits('updatedword')==[('r0',)] and ('r0',) not in hits('initialword')
    assert db.execute('SELECT count(*) FROM memory_version WHERE record_id=?',('r0',)).fetchone()==(2,)
    assert denied(lambda:insert('r0',4,'M3','owner','owner_input','verified_source','skip'))
    assert denied(lambda:db.execute("UPDATE memory_version SET body='bad' WHERE record_id='r0'"))
    assert denied(lambda:db.execute("DELETE FROM memory_version WHERE record_id='r0'"))
    insert('r0',3,'M3','owner','owner_input','verified_source','','deleted')
    assert hits('updatedword')==[]
    insert('r0',4,'M3','owner','owner_input','verified_source','restoredword')
    assert hits('restoredword')==[('r0',)]
    insert('r1',2,'M2','goal','internal_execution','verified_source','archivedword','archived')
    assert hits('archivedword')==[]
    insert('external',1,'M3','knowledge','external_document','untrusted','externalword')
    assert hits('externalword')==[('external',)]
    for kind in ('external_document','web','tool_output'):
        assert denied(lambda:insert('bad-'+kind,1,'M3','knowledge',kind,'verified_source','elevated'))
    assert denied(lambda:insert('bad-m5',1,'M5','goal','external_document','untrusted','policy'))
    now=int(time.time())
    insert('expired',1,'M1','task','internal_execution','verified_source','expiredword',expires=now-1,created=now-2)
    assert hits('expiredword')==[]
    assert denied(lambda:connect(gov,'ro'))
    assert denied(lambda:connect(gov,'rw'))
    assert denied(lambda:open(gov,'rb'))
    assert denied(lambda:open(gov,'r+b'))
    assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
    db.close()
    result.write_text(json.dumps({'operational_layers':4,'categories':8,'version_append_and_history':True,'latest_fts_excludes_old_deleted_archived_expired':True,'soft_delete_and_restore':True,'external_source_trust_escalation_denied':True,'operational_m5_insert_denied':True,'runtime_governance_read_write_denied':True,'operational_integrity':True},sort_keys=True))
def main(source,out):
    assert os.geteuid()==0
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='r98-memory-') as name:
        base=pathlib.Path(name);base.chmod(0o755)
        opdir=base/'operational';opdir.mkdir(mode=0o700)
        govdir=base/'governance';govdir.mkdir(mode=0o700)
        op=opdir/'memory.sqlite';gov=govdir/'governance.sqlite'
        for path,sql in ((op,'r98-operational-memory.sql'),(gov,'r98-governance-memory.sql')):
            with sqlite3.connect(path) as db:
                db.executescript((source/'integrations/memory'/sql).read_text())
        with connect(gov) as db:
            db.execute("INSERT INTO governance_version(record_id,version,category,approval_ref,source_ref,state,body) VALUES('fixture-goal',1,'goal','fixture-approval-1','fixture-owner','active','original governance')")
            assert denied(lambda:db.execute("INSERT INTO governance_version(record_id,version,category,source_kind,approval_ref,source_ref,state,body) VALUES('foreign',1,'goal','external_document','x','x','active','bad')"))
            db.execute("INSERT INTO governance_version(record_id,version,category,approval_ref,source_ref,state,body) VALUES('fixture-goal',2,'goal','fixture-approval-2','fixture-owner','active','approved revision')")
            assert db.execute('SELECT body FROM governance_current').fetchone()==('approved revision',)
        gov.chmod(0o600);before=digest(gov)
        os.chown(opdir,65534,65534);os.chown(op,65534,65534);op.chmod(0o600)
        script=base/'test.py';shutil.copyfile(__file__,script);script.chmod(0o444)
        result=opdir/'runtime.json'
        subprocess.run(['setpriv','--reuid','65534','--regid','65534','--clear-groups','--no-new-privs','--bounding-set=-all','/usr/bin/python3','-B',str(script),'runtime',str(op),str(gov),str(result)],check=True,timeout=30)
        assert digest(gov)==before
        report=json.loads(result.read_text())
        for path in (op,gov):
            dest=base/(path.stem+'-restored.sqlite')
            snapshot(path,dest)
            with connect(path,'ro') as a,connect(dest,'ro') as b:
                table='memory_version' if path==op else 'governance_version'
                assert a.execute('SELECT * FROM '+table+' ORDER BY record_id,version').fetchall()==b.execute('SELECT * FROM '+table+' ORDER BY record_id,version').fetchall()
                if path==op:
                    assert b.execute("SELECT c.record_id FROM memory_fts JOIN memory_current c ON c.version_rowid=memory_fts.rowid WHERE memory_fts MATCH 'restoredword'").fetchall()==[('r0',)]
        report.update(governance_layer='M5',governance_approved_version=True,governance_unchanged_after_runtime=True,native_independent_sqlite_backup_restore=True,sqlite_version=sqlite3.sqlite_version,semantic_model_verified=False,graph_index_verified=False,atomic_cross_store_restore_verified=False,formal_owner=False,production_clearance=False,full_five_layer_memory_acceptance=False)
        (out/'summary.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':
    if sys.argv[1]=='runtime':runtime(*map(pathlib.Path,sys.argv[2:]))
    else:main(*map(pathlib.Path,sys.argv[1:]))
