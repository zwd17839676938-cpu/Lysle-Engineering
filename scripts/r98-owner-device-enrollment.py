#!/usr/bin/env python3
"""Explicit root-admin approval of client certificates for one fixed Owner.
No private key collection, self-enrollment, or automatic reactivation.
"""
import argparse, fcntl, hashlib, importlib.util, json, os, pathlib, ssl, subprocess, tempfile
spec=importlib.util.spec_from_file_location('binding',pathlib.Path(__file__).with_name('r98-owner-device-binding.py'))
binding=importlib.util.module_from_spec(spec);spec.loader.exec_module(binding)
require=binding.require

def save(path,data):
    raw=(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n').encode()
    require(len(raw)<=65536,'registry size')
    fd,name=tempfile.mkstemp(prefix='.registry-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(raw);f.flush();os.fchmod(f.fileno(),0o444);os.fsync(f.fileno())
        os.replace(name,path)
        d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(d)
        finally:os.close(d)
    finally:
        pathlib.Path(name).unlink(missing_ok=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['init','enroll','revoke'])
    p.add_argument('--registry',type=pathlib.Path,required=True)
    p.add_argument('--owner-uuid',required=True)
    p.add_argument('--certificate',type=pathlib.Path)
    p.add_argument('--ca',type=pathlib.Path)
    a=p.parse_args()
    require(os.geteuid()==0,'administrator approval required')
    require(binding.canonical_uuid(a.owner_uuid),'canonical owner UUID required')
    st=a.registry.parent.stat()
    require(st.st_uid==0 and not st.st_mode & 0o022,'protected registry directory required')
    os.umask(0o077)
    fd=os.open(a.registry.parent/'.registry.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'rb+') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if a.action=='init':
            require(not a.registry.exists() and not a.registry.is_symlink(),'registry already exists')
            save(a.registry,{'owner_id':a.owner_uuid,'devices':{}})
            return
        data=binding.registry(a.registry)
        require(data['owner_id']==a.owner_uuid,'owner mismatch')
        require(a.certificate is not None,'public certificate required')
        pem=a.certificate.read_bytes()
        require(len(pem)<=16384 and pem.count(b'-----BEGIN CERTIFICATE-----')==1 and pem.count(b'-----END CERTIFICATE-----')==1 and b'PRIVATE KEY' not in pem,'single public certificate required')
        der=ssl.PEM_cert_to_DER_cert(pem.decode('ascii'))
        fp=hashlib.sha256(der).hexdigest()
        if a.action=='enroll':
            require(a.ca is not None and fp not in data['devices'],'CA required and duplicate/revoked certificate forbidden')
            # Validate the exact bytes that are fingerprinted, not a second file read.
            with tempfile.NamedTemporaryFile() as f:
                f.write(ssl.DER_cert_to_PEM_cert(der).encode('ascii'));f.flush()
                subprocess.run(['/usr/bin/openssl','verify','-purpose','sslclient','-CAfile',str(a.ca),f.name],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
            data['devices'][fp]={'owner_id':a.owner_uuid,'state':'active'}
        else:
            require(fp in data['devices'] and data['devices'][fp]=={'owner_id':a.owner_uuid,'state':'active'},'active enrolled certificate required')
            data['devices'][fp]['state']='revoked'
        save(a.registry,data)

if __name__=='__main__':
    main()
