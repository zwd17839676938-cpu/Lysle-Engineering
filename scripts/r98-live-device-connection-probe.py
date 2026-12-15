#!/usr/bin/env python3
"""Disposable loopback fixture only: retain one authenticated TLS socket across revocation."""
import contextlib
import http.client
import http.cookiejar
import json
import pathlib
import socket
import ssl
import sys
import time
import urllib.request

chain, jar, ready, proceed, result = map(pathlib.Path, sys.argv[1:])
ctx = ssl.create_default_context(cafile=str(chain / "gateway/server.crt"))
ctx.load_cert_chain(str(chain / "clients/a.crt"), str(chain / "clients/a.key"))
cookies = http.cookiejar.MozillaCookieJar(str(jar))
cookies.load(ignore_discard=True, ignore_expires=False)
request = urllib.request.Request("https://admin.example.com:9443/projects")
cookies.add_cookie_header(request)
cookie = request.get_header("Cookie")
assert cookie, "missing actual MFA cookie"

class LoopbackHTTPS(http.client.HTTPSConnection):
    def connect(self):
        raw = socket.create_connection(("127.0.0.1", 9443), timeout=5)
        self.sock = self._context.wrap_socket(raw, server_hostname="admin.example.com")

def read_project(conn):
    conn.request("GET", "/projects", headers={"Cookie": cookie, "Connection": "keep-alive"})
    response = conn.getresponse()
    body = response.read()
    assert response.status == 200 and not response.will_close
    assert any(item.get("title") == "R96 recovery fixture" for item in json.loads(body))

with contextlib.closing(LoopbackHTTPS("admin.example.com", 9443, timeout=5, context=ctx)) as conn:
    read_project(conn)
    original = conn.sock
    assert original is not None
    read_project(conn)
    assert conn.sock is original, "positive control did not reuse the original TLS socket"
    ready.touch(exist_ok=False)
    deadline = time.monotonic() + 30
    while not proceed.exists():
        if time.monotonic() > deadline:
            raise TimeoutError("revocation controller did not signal")
        time.sleep(0.05)
    assert conn.sock is original
    try:
        conn.request("GET", "/projects", headers={"Cookie": cookie, "Connection": "keep-alive"})
        response = conn.getresponse()
    except (http.client.RemoteDisconnected, ConnectionResetError, BrokenPipeError, ssl.SSLEOFError):
        pass
    else:
        response.read()
        raise AssertionError("old TLS connection returned an HTTP response after gateway termination")
result.write_text(json.dumps({"two_authenticated_reads_same_tls_socket": True,
                             "original_tls_socket_closed_after_gateway_stop": True,
                             "new_connection_not_attempted_by_probe": True}) + "\n")
