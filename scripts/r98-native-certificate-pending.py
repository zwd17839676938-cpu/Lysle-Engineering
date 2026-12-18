import http.client, ssl, socket, pathlib, sys, time, json
chain, jar, dst, out = map(pathlib.Path, sys.argv[1:])
cookies=[]
for line in jar.read_text().splitlines():
    line=line.removeprefix("#HttpOnly_")
    fields=line.split("\t")
    if len(fields)==7 and not line.startswith("#"):
        cookies.append(fields[5]+"="+fields[6])
assert cookies
def connect(name):
    ctx=ssl.create_default_context(cafile=str(chain/"gateway/server.crt"))
    ctx.load_cert_chain(chain/"clients"/(name+".crt"),chain/"clients"/(name+".key"))
    return ctx.wrap_socket(socket.create_connection(("127.0.0.1",9443),timeout=10),server_hostname="admin.example.com")
header=("GET /projects HTTP/1.1\r\nHost: admin.example.com\r\nCookie: "+"; ".join(cookies)+"\r\nConnection: keep-alive\r\n").encode()
def request(tls):
    tls.sendall(header+b"\r\n")
    response=http.client.HTTPResponse(tls)
    response.begin()
    assert response.status==200
    assert any(x["title"]=="R96 recovery fixture" for x in json.loads(response.read()))
a=connect("a")
request(a)
a.sendall(header) # incomplete HTTP headers: pending request, not upstream execution
(dst/"pending-port").write_text(str(a.getsockname()[1]))
(dst/"pending-ready").touch()
for _ in range(60):
    if (dst/"pending-revoked").exists(): break
    time.sleep(0.1)
else: raise AssertionError("revocation missing")
try:
    assert a.recv(1)==b""
except (ConnectionResetError,ssl.SSLEOFError):
    pass
finally: a.close()
with connect("b") as b: request(b)
(out/"native-pending.json").write_text(json.dumps(dict(authenticated_native_request=True,pending_socket_terminated=True,other_device_access=True,upstream_inflight_verified=False,production_clearance=False,formal_owner=False)))
