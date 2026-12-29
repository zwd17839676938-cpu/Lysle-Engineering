#!/usr/bin/env python3
"""Native OpenSSL client / Gitea Go TLS interoperability on a disposable loopback service."""

import configparser
from contextlib import contextmanager
import io
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import time


BASE = runpy.run_path(str(Path(__file__).with_name("r98-gitea-online-fenced-recovery.py")))
GITEA = BASE["FIXTURE"]
ISSUES = BASE["SQLITE"]["ISSUES"]
PORT = BASE["PORT"]
GROUPS = ["X25519MLKEM768", "SecP256r1MLKEM768", "SecP384r1MLKEM1024", "MLKEM1024"]


def client_environment(root):
    lib = root / "usr/lib/x86_64-linux-gnu"
    expected = {
        root / "usr/bin/openssl": "f2c0a1d66c49d2c4ba6988afaa4e44a3218846152c9f2fdfe9e7680e19854a76",
        lib / "libssl.so.3": "3a1d053113aa86882196c6d649222261e2e12cb5bc279a434952124cc4fcff20",
        lib / "libcrypto.so.3": "95b6c56e628dbd98abd9b4a3c1b1e9784352d9209a05d29eb31e11aeb20178ab",
    }
    assert all(GITEA["digest"](path) == check for path, check in expected.items())
    return dict(os.environ, OPENSSL_CONF=str(root / "etc/ssl/openssl.cnf"), LD_LIBRARY_PATH=str(lib))


def prepare_certificates(client):
    for role in ("trusted", "unrelated"):
        client("req", "-x509", "-newkey", "rsa:2048", "-noenc", "-sha256", "-days", "1", "-subj",
               f"/CN=R98 synthetic {role}", "-addext", "basicConstraints=critical,CA:TRUE",
               "-addext", "keyUsage=critical,keyCertSign,cRLSign", "-keyout", f"{role}.key", "-out", f"{role}.crt")
    client("req", "-newkey", "rsa:2048", "-noenc", "-sha256", "-subj", "/CN=localhost",
           "-keyout", "server.key", "-out", "server.csr")
    Path("server.ext").write_text("basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\n"
                                  "extendedKeyUsage=serverAuth\nsubjectAltName=DNS:localhost\n")
    client("x509", "-req", "-in", "server.csr", "-CA", "trusted.crt", "-CAkey", "trusted.key",
           "-CAcreateserial", "-days", "1", "-sha256", "-extfile", "server.ext", "-out", "server.crt")
    client("verify", "-CAfile", "trusted.crt", "-purpose", "sslserver", "-verify_hostname", "localhost", "server.crt")


@contextmanager
def https_service(command, home):
    with (home / "https.log").open("ab") as log:
        server = subprocess.Popen([*command, "web"], stdout=log, stderr=subprocess.STDOUT,
                                  env=dict(os.environ, SSL_CERT_FILE=str(home / "trusted.crt")))
        try:
            for _ in range(120):
                assert server.poll() is None, ("HTTPS service exited", server.returncode)
                line = subprocess.check_output(["ss", "-Hlnpt", f"( sport = :{PORT} )"], text=True, timeout=2)
                if f"127.0.0.1:{PORT}" in line and f"pid={server.pid}," in line:
                    break
                time.sleep(0.2)
            else:
                raise TimeoutError("Gitea HTTPS listener")
            yield
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)
        assert server.returncode == 0, ("Gitea graceful stop", server.returncode)


def apply_profile(home, profile):
    current = home / "live/app.ini"
    config = configparser.ConfigParser(interpolation=None)
    config.optionxform = str
    config.read_string("[DEFAULT]\n" + current.read_text())
    assert config.read(profile) == [str(profile)]
    config["server"].update(CERT_FILE=str(home / "server.crt"), KEY_FILE=str(home / "server.key"))
    assert config["server"]["SSL_CURVE_PREFERENCES"].split(",") == GROUPS
    assert config["server"]["SSL_MIN_VERSION"] == config["server"]["SSL_MAX_VERSION"] == "TLSv1.3"
    assert config["server"]["PROTOCOL"] == "https" and config["server"]["HTTP_ADDR"] == "127.0.0.1"
    raw = io.StringIO()
    config.write(raw)
    current.write_text(raw.getvalue().removeprefix("[DEFAULT]\n"))


def exchange(client, group, route, token=None, payload=None, *, version="-tls1_3", authority="trusted.crt",
             hostname="localhost", refuse=None):
    # HTTP/1.0 with close gives a single response body. Keep credentials and
    # all raw application headers private, including on failure.
    method = "GET" if payload is None else "POST"
    body = json.dumps(payload).encode() if payload else b""
    headers = [f"{method} {route} HTTP/1.0", f"Host: localhost:{PORT}", "Connection: close"]
    if token:
        headers.append(f"Authorization: token {token}")
    if body:
        headers.extend(["Content-Type: application/json", f"Content-Length: {len(body)}"])
    data = ("\r\n".join(headers) + "\r\n\r\n").encode() + body
    response = client("s_client", "-brief", "-ign_eof", "-connect", f"127.0.0.1:{PORT}", "-servername", "localhost",
                      "-verify_return_error", "-verifyCAfile", authority, "-verify_hostname", hostname,
                      version, "-groups", group, data=data, check=False)
    status = response.stderr.decode(errors="replace")
    if refuse:
        assert response.returncode != 0 and not response.stdout, (refuse, response.returncode, len(response.stdout))
        causes = {"group": r"alert handshake failure|alert number 40", "version": r"alert protocol version|alert number 70",
                  "issuer": r"verify error:num=(19|20|21):", "hostname": r"verify error:num=62:"}
        assert re.search(causes[refuse], status, re.I), (refuse, "different native refusal")
        return {"control": refuse, "exit": response.returncode, "http_bytes": len(response.stdout)}
    assert response.returncode == 0, (method, group, "native client", response.returncode)
    lines = status.splitlines()
    assert "Verification: OK" in lines and "Verified peername: localhost" in lines
    assert "Protocol version: TLSv1.3" in lines and f"Negotiated TLS1.3 group: {group}" in lines
    summary = [line for line in lines if line.startswith(("Protocol version:", "Verification:", "Verified peername:",
                                                        "Negotiated TLS1.3 group:", "Ciphersuite:"))]
    head, raw = response.stdout.split(b"\r\n\r\n", 1)
    code = int(head.splitlines()[0].split()[1])
    assert code == (201 if payload else 200), (method, group, code)
    assert b"transfer-encoding: chunked" not in head.lower()
    return json.loads(raw), {"client_exit": response.returncode, "http": code, "method": method, "openssl": summary}


def exercise(binary, client_root, template, profile, out, home):
    os.environ.update(HOME=str(home), TMPDIR=str(home))
    env = client_environment(client_root)
    exe = str(client_root / "usr/bin/openssl")

    def client(*args, data=b"", check=True):
        return subprocess.run([exe, *args], input=data, capture_output=True, timeout=15, env=env, check=check)

    os.chdir(home)
    prepare_certificates(client)
    # The earlier R98 native fixture provisions an empty private project on
    # isolated loopback. All issue operations below use certificate-verified TLS.
    with GITEA["service"](binary, template, home / "live") as (command, _):
        writer, reader = BASE["setup"](command)
    apply_profile(home, profile)
    accepted, denied, issues = [], [], []
    for generation in (1, 2):
        with https_service(command, home):
            for kind, group, options in (
                ("hostname", GROUPS[0], {"hostname": "wrong.invalid"}),
                ("issuer", GROUPS[0], {"authority": "unrelated.crt"}),
                ("group", "X25519", {}),
                ("version", "X25519", {"version": "-tls1_2"}),
            ):
                row = exchange(client, group, "/api/healthz", refuse=kind, **options)
                denied.append(dict(row, generation=generation))
                (out / "refusals.json").write_text(json.dumps(denied, indent=2) + "\n")
            for index, group in enumerate(GROUPS, 1):
                title = f"R98 native TLS project task {index}"
                if generation == 1:
                    issue, fact = exchange(client, group, ISSUES, writer, {"title": title})
                    issues.append(issue["number"])
                else:
                    issue, fact = exchange(client, group, f"{ISSUES}/{index}", reader)
                assert issue["number"] == index and issue["title"] == title and issue["state"] == "open"
                accepted.append(dict(fact, generation=generation, issue=index, group=group))
                (out / "negotiations.json").write_text(json.dumps(accepted, indent=2) + "\n")
    assert issues == [1, 2, 3, 4] and len(accepted) == len(denied) == 8
    result = {"groups": GROUPS, "tls": "TLSv1.3", "issue_writes": 4, "issue_reads_after_restart": 4,
              "refusals_before_http": len(denied), "schema": "Gitea native issue API", "native_server_restarted": True,
              "ephemeral_classical_rsa_test_certificate": True, "post_quantum_signatures": False,
              "independent_physical_hosts": False, "formal_acceptance": False, "production_clearance": False}
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    binary, client_root, template, profile, out = [Path(arg).resolve() for arg in sys.argv[1:]]
    assert __debug__ and GITEA["digest"](binary) == BASE["SQLITE"]["GITEA_SHA256"]
    assert os.geteuid() and not os.getgroups()
    status = dict(line.split(":", 1) for line in Path("/proc/self/status").read_text().splitlines() if ":" in line)
    assert status["NoNewPrivs"].strip() == "1"
    assert all(int(status[key].strip(), 16) == 0 for key in ("CapEff", "CapPrm", "CapInh", "CapBnd", "CapAmb"))
    assert [row["ifname"] for row in json.loads(subprocess.check_output(["ip", "-json", "link", "show"]))] == ["lo"]
    assert not json.loads(subprocess.check_output(["ip", "-json", "route", "show", "default"]))
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="r98-project-https-") as work:
        try:
            exercise(binary, client_root, template, profile, out, Path(work))
        finally:
            os.chdir(out)
