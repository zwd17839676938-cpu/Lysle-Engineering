#!/usr/bin/env python3
"""Native task control regression: real cgroups, real children, no transport proxy."""
import hashlib,json,os,pathlib,ssl,subprocess,sys,tempfile,time,uuid

source=pathlib.Path(__file__).parent
out=pathlib.Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
assert os.geteuid()==0
def run(args,ok=True):
    r=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=35)
    if ok and r.returncode: raise RuntimeError(r.stderr)
    return r
def checked(result,**expected):
    assert all(result.get(k)==v for k,v in expected.items()),result
def state(unit):
    r=run(['systemctl','show',unit,'--property=ActiveState,MainPID,ControlGroup,KillMode,Result'])
    return dict(l.split('=',1) for l in r.stdout.splitlines() if '=' in l)
def group_pids(group):
    p=pathlib.Path('/sys/fs/cgroup')/group.lstrip('/')
    return sorted({int(x) for f in p.rglob('cgroup.procs') for x in f.read_text().split()})
def identity(pid):
    f=pathlib.Path('/proc')/str(pid)/'stat'
    try:return f.read_text().rsplit(')',1)[1].split()[19]
    except FileNotFoundError:return None

with tempfile.TemporaryDirectory(prefix='r98-managed-') as name:
    p=pathlib.Path(name);owner=str(uuid.uuid4());reg=p/'registry.json'
    enrollment=[sys.executable,'-B',source/'r98-owner-device-enrollment.py']
    task=[sys.executable,'-B',source/'r98-managed-device-task.py']
    common=['--registry',reg,'--owner-uuid',owner]
    def openssl(*args):run(['openssl',*args])
    openssl('req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN=R98 fixture CA','-addext','basicConstraints=critical,CA:TRUE','-addext','keyUsage=critical,keyCertSign,cRLSign','-keyout',p/'ca.key','-out',p/'ca.crt')
    ext=p/'client.ext';ext.write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=clientAuth\n')
    for n in ('a','b','c'):
        openssl('req','-new','-newkey','rsa:2048','-nodes','-subj','/CN=R98 fixture '+n,'-keyout',p/(n+'.key'),'-out',p/(n+'.csr'))
        openssl('x509','-req','-in',p/(n+'.csr'),'-CA',p/'ca.crt','-CAkey',p/'ca.key','-CAcreateserial','-days','1','-extfile',ext,'-out',p/(n+'.crt'))
    run([*enrollment,'init',*common])
    for n in ('a','b'):
        run([*enrollment,'enroll',*common,'--certificate',p/(n+'.crt'),'--ca',p/'ca.crt'])
    def ctl(n,action,ok=True):
        return run([*task,action,*common,'--certificate',p/(n+'.crt'),'--ca',p/'ca.crt'],ok)
    def unit(n):
        fp=hashlib.sha256(ssl.PEM_cert_to_DER_cert((p/(n+'.crt')).read_text())).hexdigest()
        return 'lysle-r98-managed-'+owner+'-'+fp+'.service'
    ua,ub=unit('a'),unit('b')
    try:
        assert ctl('c','start-probe',False).returncode!=0
        for n in ('a','b'):ctl(n,'start-probe')
        assert ctl('a','start-probe',False).returncode!=0
        for _ in range(50):
            sa,sb=state(ua),state(ub)
            if sa['ControlGroup'] and sb['ControlGroup']:
                pa,pb=group_pids(sa['ControlGroup']),group_pids(sb['ControlGroup'])
                if len(pa)>=2 and len(pb)>=2:break
            time.sleep(.1)
        else:raise AssertionError('missing running child processes')
        assert sa['ActiveState']==sb['ActiveState']=='active'
        assert sa['KillMode']==sb['KillMode']=='control-group'
        assert set(pa).isdisjoint(pb)
        ai={pid:identity(pid) for pid in pa};bi={pid:identity(pid) for pid in pb}
        assert all(ai.values()) and all(bi.values())
        # Both independent native task groups exist after the start CLI exits.
        for pid in pa+pb:
            fields=dict(l.split(':',1) for l in pathlib.Path(f'/proc/{pid}/status').read_text().splitlines() if ':' in l)
            assert fields['Uid'].split()[1]!='0'
            assert fields['NoNewPrivs'].strip()=='1'
            assert int(fields['CapEff'].strip(),16)==0
        t=time.monotonic()
        result=json.loads(ctl('a','revoke-and-stop').stdout)
        elapsed=time.monotonic()-t
        checked(result,registry_revoked=True,managed_process_group_empty=True)
        assert not group_pids(sa['ControlGroup'])
        assert all(identity(pid)!=old for pid,old in ai.items())
        assert state(ub)['MainPID']==sb['MainPID']
        assert state(ub)['ActiveState']=='active'
        assert all(identity(pid)==old for pid,old in bi.items())
        assert ctl('a','start-probe',False).returncode!=0
        checked(json.loads(ctl('a','revoke-and-stop').stdout),registry_revoked=True,managed_process_group_empty=True)
        peer_before=state(ub)
        assert peer_before['MainPID']==sb['MainPID']
        checked(json.loads(ctl('b','revoke-and-stop').stdout),registry_revoked=True,managed_process_group_empty=True)
        assert all(identity(pid)!=old for pid,old in bi.items())
        data=json.loads(reg.read_text())
        assert all(d['state']=='revoked' for d in data['devices'].values())
        summary={'native_systemd_managed_task':True,'target_main_and_child_processes_exited':True,'target_cgroup_empty':True,'other_device_task_unchanged_until_its_own_revocation':True,'control_client_already_exited_before_revoke':True,'revoked_start_denied':True,'unregistered_start_denied':True,'duplicate_start_denied':True,'retry_stop_idempotent':True,'nonroot_zero_effective_caps_no_new_privileges':True,'target_processes':len(ai),'peer_processes':len(bi),'stop_elapsed_seconds':elapsed,'native_http_request_binding':False,'gitea_or_model_task_termination_verified':False,'formal_owner':False,'production_clearance':False}
        (out/'summary.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
        (out/'task-state.json').write_text(json.dumps({'target_before':sa,'target_stop':result,'peer_before':sb,'peer_after_target_stop':peer_before},indent=2,sort_keys=True)+'\n')
    finally:
        for unit_name in (ua,ub):
            run(['systemctl','stop',unit_name],False)
