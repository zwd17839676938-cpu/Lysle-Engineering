"""Synthetic TLS fixture only; no production identity or authorization claims."""
import hashlib, json, pathlib, socket, ssl, subprocess, sys, tempfile, time

with tempfile.TemporaryDirectory() as tmp:
    p = pathlib.Path(tmp)
    def openssl(*args):
        subprocess.run(["openssl", *args], cwd=p, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    openssl("req","-x509","-newkey","rsa:2048","-nodes","-days","1","-subj","/CN=fixture-ca","-keyout","ca.key","-out","ca.crt")
    for name in ("server","a","b"):
        openssl("req","-new","-newkey","rsa:2048","-nodes","-subj","/CN="+name,"-keyout",name+".key","-out",name+".csr")
        openssl("x509","-req","-in",name+".csr","-CA","ca.crt","-CAkey","ca.key","-CAcreateserial","-days","1","-out",name+".crt")
    server=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.load_cert_chain(p/"server.crt",p/"server.key")
    server.load_verify_locations(p/"ca.crt")
    server.verify_mode=ssl.CERT_REQUIRED
    listener=socket.socket()
    listener.bind(("127.0.0.1",0))
    listener.listen()
    import concurrent.futures
    peers={}
    clients={}
    def fingerprint(name):
        return hashlib.sha256(ssl.PEM_cert_to_DER_cert((p/(name+".crt")).read_text())).hexdigest()
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        for name in ("a","b"):
            ctx=ssl.create_default_context(cafile=str(p/"ca.crt"))
            ctx.load_cert_chain(p/(name+".crt"),p/(name+".key"))
            def connect():
                return ctx.wrap_socket(socket.create_connection(listener.getsockname(),timeout=5),server_hostname="server")
            future=pool.submit(connect)
            raw,_=listener.accept()
            raw.settimeout(5)
            peer=server.wrap_socket(raw,server_side=True)
            identity=hashlib.sha256(peer.getpeercert(binary_form=True)).hexdigest()
            assert identity==fingerprint(name)
            peers[identity]=peer
            clients[name]=future.result()
            clients[name].sendall(b"pending")
            assert peer.recv(7)==b"pending"
    start=time.monotonic()
    revoked=fingerprint("a")
    peer=peers.pop(revoked)
    peer.shutdown(socket.SHUT_RDWR)
    peer.close()
    try:
        assert clients["a"].recv(1)==b""
    except (ConnectionResetError,ssl.SSLEOFError):
        pass
    elapsed=time.monotonic()-start
    assert elapsed<5
    peers[fingerprint("b")].sendall(b"completed")
    assert clients["b"].recv(9)==b"completed"
    clients["b"].sendall(b"next")
    assert peers[fingerprint("b")].recv(4)==b"next"
    pathlib.Path(sys.argv[1]).write_text(json.dumps(dict(synthetic_certificate_binding=True,selective_tls_cancellation=True,other_tls_peer_preserved=True,elapsed_seconds=elapsed,production_clearance=False,formal_owner=False,native_business_binding=False)))
