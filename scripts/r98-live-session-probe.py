import http.client, ssl, socket, pathlib, sys, time, json
chain, jar, dst, out = map(pathlib.Path, sys.argv[1:])
ctx = ssl.create_default_context(cafile=str(chain/'gateway/server.crt'))
ctx.load_cert_chain(str(chain/'clients/a.crt'), str(chain/'clients/a.key'))
cookies = []
for line in jar.read_text().splitlines():
    if line.startswith('#HttpOnly_'):
        line = line[len('#HttpOnly_'):]
    if not line or line.startswith('#'):
        continue
    fields = line.split('\t')
    if len(fields)==7:
        cookies.append(fields[5]+'='+fields[6])
assert cookies
raw = socket.create_connection(('127.0.0.1',9443), timeout=10)
tls = ctx.wrap_socket(raw, server_hostname='admin.example.com')
def request():
    tls.sendall(('GET /projects HTTP/1.1\r\nHost: admin.example.com\r\nCookie: '+'; '.join(cookies)+'\r\nConnection: keep-alive\r\n\r\n').encode())
    response = http.client.HTTPResponse(tls)
    response.begin()
    body = response.read()
    return response.status, body
status, body = request()
assert status == 200 and any(x['title']=='R96 recovery fixture' for x in json.loads(body))
(dst/'live-ready').touch()
for _ in range(60):
    if (dst/'live-revoked').exists():
        break
    time.sleep(1)
else:
    raise AssertionError('revocation synchronization missing')
denied = False
try:
    status2, _ = request()
    denied = status2 in (400,401,403)
except (ssl.SSLError, ConnectionError, http.client.RemoteDisconnected, BrokenPipeError):
    denied = True
finally:
    tls.close()
(out/'live-session.json').write_text(json.dumps({'pre_revocation_http':status,'same_socket_denied':denied,'no_reconnect':True,'mechanism':'gateway stop and restart with CRL; not graceful reload or in-flight cancellation','formal_owner':False}))
assert denied
