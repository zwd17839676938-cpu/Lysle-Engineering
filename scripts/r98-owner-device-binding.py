#!/usr/bin/env python3
"""Loopback mTLS Owner/device identity binding; no business or production grant."""
import argparse, hashlib, http.server, json, os, pathlib, re, ssl, stat, uuid


def require(ok, label):
    if not ok:
        raise ValueError(label)


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate registry key')
        result[key] = value
    return result


def canonical_uuid(value):
    return isinstance(value, str) and str(uuid.UUID(value)) == value


def registry(path):
    # The unprivileged gateway must not be able to modify enrollment state.
    parent = path.parent.stat()
    require(parent.st_uid == 0 and not parent.st_mode & 0o022, 'registry directory not protected')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as f:
        st = os.fstat(f.fileno())
        require(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o222, 'registry not root-owned read-only')
        raw = f.read(65537)
    require(len(raw) <= 65536, 'registry size')
    data = json.loads(raw, object_pairs_hook=unique_pairs)
    require(type(data) is dict and set(data) == {'owner_id', 'devices'} and canonical_uuid(data['owner_id']), 'owner registry schema')
    require(type(data['devices']) is dict, 'device registry schema')
    for digest, device in data['devices'].items():
        require(re.fullmatch('[0-9a-f]{64}', digest) is not None, 'certificate fingerprint')
        require(type(device) is dict and set(device) == {'owner_id', 'state'} and canonical_uuid(device['owner_id']) and device['state'] in ('active', 'revoked'), 'device state')
    return data


def bound_owner(peer, path):
    # Only a successfully verified TLS peer certificate can reach this function
    # in the HTTP handler. Reload trusted local enrollment on each request.
    if not peer:
        return None
    data = registry(path)
    device = data['devices'].get(hashlib.sha256(peer).hexdigest())
    if device and device['owner_id'] == data['owner_id'] and device['state'] == 'active':
        return data['owner_id']
    return None


def require_process_boundary():
    require(os.geteuid() != 0 and not os.getgroups(), 'dedicated unprivileged process required')
    fields = dict(line.split(':', 1) for line in pathlib.Path('/proc/self/status').read_text().splitlines() if ':' in line)
    for name in ('CapEff', 'CapPrm', 'CapBnd', 'CapAmb'):
        require(int(fields[name].strip(), 16) == 0, 'nonzero capability: ' + name)
    require(fields['NoNewPrivs'].strip() == '1', 'no-new-privileges required')


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def reply(self, status, data):
        raw = json.dumps(data, separators=(',', ':')).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(raw)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(raw)
        self.close_connection = True

    def do_GET(self):
        if self.path != '/identity':
            self.reply(403, {'bound': False})
            return
        try:
            owner = bound_owner(self.connection.getpeercert(binary_form=True), self.server.registry_path)
        except (OSError, ValueError, TypeError, KeyError):
            owner = None
        self.reply(200 if owner else 403, {'bound': True, 'owner_id': owner, 'business_authorization': False} if owner else {'bound': False})


class Gate(http.server.HTTPServer):
    def get_request(self):
        conn, address = self.socket.accept()
        conn.settimeout(4)
        try:
            return self.context.wrap_socket(conn, server_side=True), address
        except BaseException:
            conn.close()
            raise


def serve(args):
    require_process_boundary()
    registry(args.registry)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.options |= ssl.OP_NO_TICKET
    ctx.num_tickets = 0
    ctx.load_cert_chain(args.cert, args.key)
    ctx.load_verify_locations(cafile=args.ca)
    with Gate(('127.0.0.1', args.port), Handler) as server:
        server.context = ctx
        server.registry_path = args.registry
        print(server.server_port, flush=True)
        server.serve_forever()


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry', type=pathlib.Path, required=True)
    p.add_argument('--ca', required=True)
    p.add_argument('--cert', required=True)
    p.add_argument('--key', required=True)
    p.add_argument('--port', type=int, default=0)
    serve(p.parse_args())
