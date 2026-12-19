#!/usr/bin/env python3
"""Root-owned Unix listener with distinct unprivileged native auth worker.
The trusted NGINX UID remains the only peer permitted to assert verified TLS.
Reuses the original auth handler and exact Owner/MFA checks.
"""
import argparse, importlib.util, os, pathlib, socket, ssl, stat, sys

spec=importlib.util.spec_from_file_location('adapter', pathlib.Path(__file__).with_name('r98-owner-binding-nginx-auth.py'))
adapter=importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)
require=adapter.binding.require

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--socket',type=pathlib.Path,required=True)
    p.add_argument('--registry',type=pathlib.Path,required=True)
    p.add_argument('--owner-uuid',required=True)
    p.add_argument('--identity-ca',required=True)
    p.add_argument('--gateway-uid',type=int,required=True)
    p.add_argument('--gateway-gid',type=int,required=True)
    p.add_argument('--worker-uid',type=int,required=True)
    p.add_argument('--worker-gid',type=int,required=True)
    p.add_argument('--fd',type=int)
    a=p.parse_args()
    require(min(a.gateway_uid,a.gateway_gid,a.worker_uid,a.worker_gid)>0 and a.gateway_uid!=a.worker_uid and a.gateway_gid!=a.worker_gid,'distinct nonroot service identities')
    st=a.socket.parent.stat()
    require(st.st_uid==0 and not st.st_mode & 0o022,'protected socket directory')
    require(adapter.binding.canonical_uuid(a.owner_uuid) and adapter.binding.registry(a.registry)['owner_id']==a.owner_uuid,'owner registry')
    if a.fd is None:
        require(os.geteuid()==0,'root bootstrap only')
        require(not a.socket.exists() and not a.socket.is_symlink(),'fresh socket required')
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as listener:
            os.umask(0o177)
            listener.bind(str(a.socket))
            os.chown(a.socket,0,a.gateway_gid)
            a.socket.chmod(0o660)
            listener.listen(32)
            listener.set_inheritable(True)
            # Replace the bootstrap process; no privileged listening worker remains.
            os.execve('/usr/bin/setpriv',['setpriv','--reuid',str(a.worker_uid),'--regid',str(a.worker_gid),'--clear-groups','--no-new-privs','--bounding-set=-all','/usr/bin/python3','-B',str(pathlib.Path(__file__).resolve()),*sys.argv[1:],'--fd',str(listener.fileno())],{'PATH':'/usr/bin:/bin','HOME':'/tmp'})
    adapter.binding.require_process_boundary()
    require(os.getuid()==os.geteuid()==a.worker_uid and os.getgid()==os.getegid()==a.worker_gid,'worker identity')
    st=a.socket.lstat()
    require(stat.S_ISSOCK(st.st_mode) and st.st_uid==0 and st.st_gid==a.gateway_gid and stat.S_IMODE(st.st_mode)==0o660,'root-owned restricted socket')
    with adapter.Server(str(a.socket),adapter.Handler,bind_and_activate=False) as server:
        server.socket.close()
        server.socket=socket.socket(fileno=a.fd)
        require(server.socket.family==socket.AF_UNIX and server.socket.getsockname()==str(a.socket) and server.socket.getsockopt(socket.SOL_SOCKET,socket.SO_ACCEPTCONN)==1,'inherited listener')
        server.gateway_uid=a.gateway_uid
        server.registry=a.registry
        server.owner_uuid=a.owner_uuid
        server.owner_user='owner'
        server.tls_context=ssl.create_default_context(cafile=a.identity_ca)
        server.serve_forever()

if __name__=='__main__':
    main()
