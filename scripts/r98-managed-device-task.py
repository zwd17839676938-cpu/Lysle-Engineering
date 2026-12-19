#!/usr/bin/env python3
"""Administrator-only device-bound managed task control using native systemd.
One fixed read-only demonstration workload per enrolled device. This is not a
public HTTP execution endpoint and does not grant authorization to arbitrary code.
Use the same root-owned registry lock as the existing enrollment utility.
"""
import argparse, fcntl, hashlib, importlib.util, json, os, pathlib, ssl, subprocess, tempfile
spec=importlib.util.spec_from_file_location('enrollment', pathlib.Path(__file__).with_name('r98-owner-device-enrollment.py'))
enrollment=importlib.util.module_from_spec(spec);spec.loader.exec_module(enrollment)
binding=enrollment.binding
require=binding.require

def run(argv):
    return subprocess.run(argv,check=True,timeout=25,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True).stdout

def unit_for(owner,fp):
    return 'lysle-r98-managed-'+owner+'-'+fp+'.service'

def properties(unit):
    result=run(['/usr/bin/systemctl','show',unit,'--property=ActiveState,MainPID,ControlGroup,KillMode,Result,ExecMainCode,ExecMainStatus'])
    return dict(line.split('=',1) for line in result.splitlines() if '=' in line)

def stop(unit):
    before=properties(unit)
    cgroup=before.get('ControlGroup','')
    # Reject unexpected control group location rather than inspecting arbitrary paths.
    require(not cgroup or cgroup=='/system.slice/'+unit,'unexpected service control group')
    if before.get('ActiveState') not in ('inactive','failed'):
        run(['/usr/bin/systemctl','stop',unit])
    after=properties(unit)
    require(after.get('ActiveState') in ('inactive','failed') and after.get('MainPID','0')=='0','task not stopped')
    # All descendants must be gone, not merely the main PID.
    if cgroup:
        root=pathlib.Path('/sys/fs/cgroup')/cgroup.lstrip('/')
        if root.exists():
            for f in root.rglob('cgroup.procs'):
                require(not f.read_text().strip(),'residual task processes')
    return {'unit':unit,'before':before,'after':after,'managed_process_group_empty':True}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['start-probe','revoke-and-stop'])
    p.add_argument('--registry',type=pathlib.Path,required=True)
    p.add_argument('--owner-uuid',required=True)
    p.add_argument('--certificate',type=pathlib.Path,required=True)
    p.add_argument('--ca',type=pathlib.Path)
    a=p.parse_args()
    require(os.geteuid()==0,'administrator only')
    require(binding.canonical_uuid(a.owner_uuid),'invalid owner UUID')
    st=a.registry.parent.stat()
    require(st.st_uid==0 and not st.st_mode & 0o022,'protected registry directory required')
    os.umask(0o077)
    pem=a.certificate.read_bytes()
    require(len(pem)<=16384 and pem.count(b'-----BEGIN CERTIFICATE-----')==1 and pem.count(b'-----END CERTIFICATE-----')==1 and b'PRIVATE KEY' not in pem,'single public certificate required')
    der=ssl.PEM_cert_to_DER_cert(pem.decode('ascii'))
    fp=hashlib.sha256(der).hexdigest()
    unit=unit_for(a.owner_uuid,fp)
    fd=os.open(a.registry.parent/'.registry.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'rb+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        data=binding.registry(a.registry)
        require(data['owner_id']==a.owner_uuid,'owner mismatch')
        device=data['devices'].get(fp)
        require(device is not None and device['owner_id']==a.owner_uuid,'device not enrolled')
        if a.action=='start-probe':
            require(device['state']=='active' and a.ca is not None,'active enrolled device and CA required')
            with tempfile.NamedTemporaryFile() as f:
                f.write(ssl.DER_cert_to_PEM_cert(der).encode('ascii'));f.flush()
                run(['/usr/bin/openssl','verify','-purpose','sslclient','-CAfile',str(a.ca),f.name])
            require(properties(unit).get('ActiveState')=='inactive','one task per device; active or failed unit denied')
            options=['Type=exec','Slice=system.slice','KillMode=control-group','SendSIGKILL=yes','TimeoutStopSec=5s','RuntimeMaxSec=120s','Restart=no','DynamicUser=yes','NoNewPrivileges=yes','CapabilityBoundingSet=','PrivateNetwork=yes','PrivateTmp=yes','PrivateDevices=yes','ProtectSystem=strict','ProtectHome=yes','RestrictSUIDSGID=yes','UMask=0077','TasksMax=16','MemoryMax=128M']
            run(['/usr/bin/systemd-run','--unit='+unit,*['--property='+x for x in options],'--','/usr/bin/bash','-c','/usr/bin/sleep 120 & wait'])
            result={'unit':unit,'state':properties(unit),'fixture_only':True}
        else:
            require(device['state'] in ('active','revoked'),'invalid device state')
            # Revocation must survive even if task termination fails. A repeated
            # revoke-and-stop is allowed to retry only stopping, not re-enrollment.
            if device['state']=='active':
                device['state']='revoked'
                enrollment.save(a.registry,data)
            result=stop(unit)
            result['registry_revoked']=True
        print(json.dumps(result,sort_keys=True))

if __name__=='__main__':
    main()
