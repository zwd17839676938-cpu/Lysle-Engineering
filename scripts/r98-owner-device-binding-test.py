import hashlib, http.client, json, os, pathlib, ssl, subprocess, tempfile, uuid
from contextlib import contextmanager

source=str(pathlib.Path(__file__).with_name('r98-owner-device-binding.py'))
# No fixture private keys leave this temporary directory.
with tempfile.TemporaryDirectory(prefix='r98-owner-fixture-') as name:
    p=pathlib.Path(name); p.chmod(0o755)
    code=p/'gate.py'; code.write_bytes(pathlib.Path(source).read_bytes()); code.chmod(0o444)
    def openssl(*args):
        subprocess.run(['openssl',*args],cwd=p,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    def ca(n):
        openssl('req','-x509','-newkey','rsa:2048','-nodes','-days','1','-subj','/CN='+n,'-keyout',n+'.key','-out',n+'.crt','-addext','basicConstraints=critical,CA:TRUE','-addext','keyUsage=critical,keyCertSign,cRLSign')
    def leaf(n, issuer, server=False):
        openssl('req','-new','-newkey','rsa:2048','-nodes','-subj','/CN='+n,'-keyout',n+'.key','-out',n+'.csr')
        (p/(n+'.ext')).write_text('basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage='+('serverAuth\nsubjectAltName=IP:127.0.0.1\n' if server else 'clientAuth\n'))
        openssl('x509','-req','-in',n+'.csr','-CA',issuer+'.crt','-CAkey',issuer+'.key','-CAcreateserial','-days','1','-extfile',n+'.ext','-out',n+'.crt')
    ca('device-ca'); ca('foreign-ca'); ca('server-ca')
    for n in ('a','b','unknown','other-owner'):
        leaf(n,'device-ca')
    leaf('foreign','foreign-ca'); leaf('server','server-ca',True)
    owner=str(uuid.uuid4()); other=str(uuid.uuid4())
    def fp(n):
        return hashlib.sha256(ssl.PEM_cert_to_DER_cert((p/(n+'.crt')).read_text())).hexdigest()
    reg={'owner_id':owner,'devices':{fp('a'):{'owner_id':owner,'state':'active'},fp('b'):{'owner_id':owner,'state':'active'},fp('other-owner'):{'owner_id':other,'state':'active'}}}
    registry=p/'registry.json'
    def update(raw=None):
        temp=p/'registry.new';temp.write_text(json.dumps(reg) if raw is None else raw);temp.chmod(0o444);temp.replace(registry)
    update()
    os.chown(p/'server.key',65534,65534);(p/'server.key').chmod(0o400)
    cmd=['python3','-u',str(code),'--registry',str(registry),'--ca',str(p/'device-ca.crt'),'--cert',str(p/'server.crt'),'--key',str(p/'server.key')]
    results={}
    root=subprocess.run(cmd,capture_output=True,timeout=4); results['root_process_rejected']=root.returncode!=0
    launch=['setpriv','--reuid','65534','--regid','65534','--clear-groups','--no-new-privs','--bounding-set=-all',*cmd]
    proc=subprocess.Popen(launch,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    try:
        port=int(proc.stdout.readline().strip()); status=pathlib.Path(f'/proc/{proc.pid}/status').read_text(); fields=dict(line.split(':',1) for line in status.splitlines() if ':' in line)
        results['unprivileged_no_caps_no_new_privs']=fields['Uid'].split()[1]=='65534' and all(int(fields[n].strip(),16)==0 for n in ('CapEff','CapPrm','CapBnd','CapAmb')) and fields['NoNewPrivs'].strip()=='1' and not fields['Groups'].strip()
        results['registry_write_denied']=subprocess.run(['setpriv','--reuid','65534','--regid','65534','--clear-groups','sh','-c','printf bad >> "$1"','_',str(registry)],capture_output=True).returncode!=0
        def request(n,path='/identity',headers=None):
            c=ssl.create_default_context(cafile=str(p/'server-ca.crt')); c.minimum_version=ssl.TLSVersion.TLSv1_3
            if n: c.load_cert_chain(str(p/(n+'.crt')),str(p/(n+'.key')))
            con=http.client.HTTPSConnection('127.0.0.1',port,context=c,timeout=5)
            try:
                con.request('GET',path,headers=headers or {});r=con.getresponse();return r.status,json.loads(r.read())
            except (ssl.SSLError, ConnectionError): return 'tls-denied',{}
            finally: con.close()
        results['owner_cert_a']=request('a')==(200,{'bound':True,'owner_id':owner,'business_authorization':False})
        results['owner_cert_b']=request('b')[0]==200
        results['unknown_trusted_cert_denied']=request('unknown')[0]==403
        results['other_owner_cert_denied']=request('other-owner')[0]==403
        results['missing_certificate_denied']=request(None)[0]=='tls-denied'
        results['foreign_certificate_denied']=request('foreign')[0]=='tls-denied'
        results['forged_identity_header_denied']=request('unknown',headers={'Remote-User':'owner','X-Owner-ID':owner})[0]==403
        results['business_path_denied']=request('a','/projects')[0]==403
        reg['devices'][fp('a')]['state']='revoked'; update()
        results['revoked_cert_denied_without_restart']=request('a')[0]==403
        results['unrevoked_cert_still_allowed']=request('b')[0]==200
        update('{"owner_id":"bad","owner_id":"bad","devices":{}}')
        results['malformed_registry_fails_closed']=request('b')[0]==403
        update();registry.chmod(0o666)
        results['writable_registry_fails_closed']=request('b')[0]==403
        registry.chmod(0o444); results['protected_registry_restored']=request('b')[0]==200
        print(json.dumps(results,sort_keys=True)); assert all(results.values()),results
    finally:
        proc.terminate();proc.wait(timeout=5)
