#!/usr/bin/env python3
"""NGINX internal auth_request adapter: verified device pin AND native Authelia.
Only the configured gateway UID can reach the Unix socket. No public listener.
NGINX must terminate and verify client TLS, overwrite certificate headers,
disable forwarding of client headers, and protect the socket from other UIDs.
No business grant; the original Envoy/OPA decision remains downstream.
"""
import argparse, http.client, http.server, importlib.util, os, pathlib, socket, socketserver, ssl, struct, urllib.parse

spec = importlib.util.spec_from_file_location('binding', pathlib.Path(__file__).with_name('r98-owner-device-binding.py'))
binding = importlib.util.module_from_spec(spec)
spec.loader.exec_module(binding)

class AutheliaConnection(http.client.HTTPSConnection):
    def connect(self):
        raw = socket.create_connection(('127.0.0.1', 9091), timeout=5)
        try:
            self.sock = self._context.wrap_socket(raw, server_hostname='login.example.com')
        except BaseException:
            raw.close()
            raise

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def reply(self, status, user=None, groups=None):
        self.send_response(status)
        if user is not None:
            self.send_header('Remote-User', user)
            if groups is not None:
                self.send_header('Remote-Groups', groups)
        self.send_header('Content-Length', '0')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.close_connection = True
    def one(self, name):
        values = self.headers.get_all(name, [])
        if len(values) != 1:
            raise ValueError('missing or duplicate internal header')
        return values[0]
    def do_GET(self):
        try:
            if self.path != '/binding' or self.one('X-Lysle-TLS-Verify') != 'SUCCESS':
                self.reply(403)
                return
            pem = urllib.parse.unquote(self.one('X-Lysle-TLS-Cert'), errors='strict')
            if len(pem) > 16384:
                raise ValueError('certificate size')
            der = ssl.PEM_cert_to_DER_cert(pem)
            owner = binding.bound_owner(der, self.server.registry)
            if owner != self.server.owner_uuid:
                self.reply(403)
                return
            headers = {n:self.one(n) for n in ('X-Original-URL','X-Original-Method','X-Forwarded-Proto','X-Forwarded-Host','X-Forwarded-URI','X-Forwarded-For')}
            cookie = self.headers.get_all('Cookie', [])
            if len(cookie) > 1:
                raise ValueError('duplicate cookie')
            if cookie:
                headers['Cookie'] = cookie[0]
            if headers['X-Original-URL'] != 'https://admin.example.com:9443/projects' or headers['X-Original-Method'] != 'GET' or headers['X-Forwarded-Proto'] != 'https' or headers['X-Forwarded-Host'] != 'admin.example.com:9443' or headers['X-Forwarded-URI'] != '/projects':
                self.reply(403)
                return
            conn = AutheliaConnection('login.example.com',9091,timeout=5,context=self.server.tls_context)
            try:
                conn.request('GET','/api/authz/auth-request',headers=headers)
                response = conn.getresponse()
                users = [v for k,v in response.getheaders() if k.lower()=='remote-user']
                groups = [v for k,v in response.getheaders() if k.lower()=='remote-groups']
                allowed = response.status == 200 and users == [self.server.owner_user] and len(groups)<=1
            finally:
                conn.close()
            # Recheck current enrollment after the upstream auth call.
            if not allowed or binding.bound_owner(der,self.server.registry)!=owner:
                self.reply(403)
                return
            self.reply(200, users[0], groups[0] if groups else None)
        except (OSError,ValueError,TypeError,KeyError,http.client.HTTPException):
            self.reply(403)

class Server(socketserver.UnixStreamServer):
    def verify_request(self, request, address):
        _, uid, _ = struct.unpack('3i',request.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,struct.calcsize('3i')))
        request.settimeout(8)
        return uid == self.gateway_uid

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--socket',type=pathlib.Path,required=True)
    p.add_argument('--registry',type=pathlib.Path,required=True)
    p.add_argument('--owner-uuid',required=True)
    p.add_argument('--owner-user',required=True)
    p.add_argument('--identity-ca',required=True)
    p.add_argument('--gateway-uid',type=int,required=True)
    a=p.parse_args()
    binding.require_process_boundary()
    if not binding.canonical_uuid(a.owner_uuid) or binding.registry(a.registry)['owner_id']!=a.owner_uuid:
        raise ValueError('owner configuration mismatch')
    if a.owner_user != 'owner' or a.gateway_uid != os.getuid():
        raise ValueError('fixture-specific trusted gateway configuration required')
    os.umask(0o177)
    with Server(str(a.socket), Handler) as server:
        server.gateway_uid=a.gateway_uid
        server.registry=a.registry
        server.owner_uuid=a.owner_uuid
        server.owner_user=a.owner_user
        server.tls_context=ssl.create_default_context(cafile=a.identity_ca)
        a.socket.chmod(0o600)
        try:
            server.serve_forever()
        finally:
            a.socket.unlink(missing_ok=True)

if __name__=='__main__':
    main()
