#!/usr/bin/env bash
# Sourced only by the disposable native joint fixture. Real device keys are never used.
chain="$dst/device-chain"
ngp=
binding_pid=
revoked=false
gateway_exec=(setpriv --reuid "$runner_uid" --regid "$runner_gid" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME="$chain/gateway")
stop_gateway(){
  if test -n "$ngp"; then kill -TERM "$ngp" 2>/dev/null || true; wait "$ngp" 2>/dev/null || true; ngp=; fi
}
cleanup_chain(){ stop_gateway; if test -n "$binding_pid"; then kill -TERM "$binding_pid" 2>/dev/null || true; wait "$binding_pid" 2>/dev/null || true; binding_pid=; fi; docker rm -f r98-joint-envoy >/dev/null 2>&1 || true; }
start_gateway(){
  "${gateway_exec[@]}" "$dst/bin/nginx" -t -p "$chain/gateway/" -c "$chain/gateway/nginx.conf"
  "${gateway_exec[@]}" "$dst/bin/nginx" -p "$chain/gateway/" -c "$chain/gateway/nginx.conf" -g 'daemon off;' > "$chain/nginx.private" 2>&1 & ngp=$!
  for i in $(seq 1 30); do
    kill -0 "$ngp"
    if ss -ltn | grep -q '127.0.0.1:9443'; then return; fi
    sleep 1
  done
  return 1
}
start_chain(){
  mkdir -m 0711 "$chain"
  mkdir -m 0700 "$chain/ca" "$chain/clients" "$chain/gateway" "$chain/envoy"
  mkdir "$chain/ca/newcerts"; touch "$chain/ca/index.txt"
  printf '1000\n' > "$chain/ca/serial"; printf '1000\n' > "$chain/ca/crlnumber"
  openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=R98-device-CA -keyout "$chain/ca/ca.key" -out "$chain/ca/ca.crt" >/dev/null 2>&1
  cat > "$chain/ca/openssl.cnf" <<CONF
[ca]
default_ca=local
[local]
database=$chain/ca/index.txt
new_certs_dir=$chain/ca/newcerts
certificate=$chain/ca/ca.crt
private_key=$chain/ca/ca.key
serial=$chain/ca/serial
crlnumber=$chain/ca/crlnumber
default_md=sha256
default_days=1
default_crl_days=1
policy=policy
[policy]
commonName=supplied
[client]
basicConstraints=critical,CA:false
keyUsage=critical,digitalSignature
extendedKeyUsage=clientAuth
CONF
  for d in a b c; do
    openssl req -new -newkey rsa:2048 -nodes -subj "/CN=R98-device-$d" -keyout "$chain/clients/$d.key" -out "$chain/ca/$d.csr" >/dev/null 2>&1
    openssl ca -batch -notext -config "$chain/ca/openssl.cnf" -extensions client -in "$chain/ca/$d.csr" -out "$chain/clients/$d.crt" >/dev/null 2>&1
  done
  cp "$chain/ca/ca.crt" "$chain/gateway/device-ca.crt"
  openssl ca -gencrl -config "$chain/ca/openssl.cnf" -out "$chain/gateway/device.crl" >/dev/null 2>&1
  openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=admin.example.com -addext subjectAltName=DNS:admin.example.com -keyout "$chain/gateway/server.key" -out "$chain/gateway/server.crt" >/dev/null 2>&1
  # The device CA is deliberately distinct from the internal gateway transport CA.
  openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=R98-internal-CA -keyout "$chain/internal-ca.key" -out "$chain/internal-ca.crt" >/dev/null 2>&1
  for d in server gateway; do
    openssl req -new -newkey rsa:2048 -nodes -subj "/CN=$d" -keyout "$chain/$d.key" -out "$chain/$d.csr" >/dev/null 2>&1
    if test "$d" = server; then printf '%s\n' 'subjectAltName=DNS:localhost' 'extendedKeyUsage=serverAuth' > "$chain/$d.ext"; else printf '%s\n' 'extendedKeyUsage=clientAuth' > "$chain/$d.ext"; fi
    openssl x509 -req -in "$chain/$d.csr" -CA "$chain/internal-ca.crt" -CAkey "$chain/internal-ca.key" -CAcreateserial -days 1 -extfile "$chain/$d.ext" -out "$chain/$d.crt" >/dev/null 2>&1
  done
  mv "$chain/server.key" "$chain/server.crt" "$chain/envoy/"
  mv "$chain/gateway.key" "$chain/gateway.crt" "$chain/gateway/"
  cp "$chain/internal-ca.crt" "$chain/envoy/ca.crt"
  cp "$chain/internal-ca.crt" "$chain/gateway/internal-ca.crt"
  cp "$ident/tls.crt" "$chain/gateway/identity-ca.crt"
  rm -f "$chain/internal-ca.key"
  cat > "$chain/envoy/envoy.yaml" <<ENVOY
static_resources:
  listeners:
  - address:
      socket_address: { address: 127.0.0.1, port_value: 18000 }
    filter_chains:
    - transport_socket:
        name: envoy.transport_sockets.tls
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.transport_sockets.tls.v3.DownstreamTlsContext
          require_client_certificate: true
          common_tls_context:
            tls_certificates:
            - certificate_chain: { filename: /chain/server.crt }
              private_key: { filename: /chain/server.key }
            validation_context:
              trusted_ca: { filename: /chain/ca.crt }
      filters:
      - name: envoy.filters.network.http_connection_manager
        typed_config:
          "@type": type.googleapis.com/envoy.extensions.filters.network.http_connection_manager.v3.HttpConnectionManager
          stat_prefix: joint
          route_config:
            name: project
            virtual_hosts:
            - name: project
              domains: ["*"]
              routes:
              - match: { path: "/projects" }
                route: { cluster: project, prefix_rewrite: "/api/v1/repos/r96fixture/r96-fixture/issues" }
                request_headers_to_add:
                - header: { key: authorization, value: "token $read" }
                  append_action: OVERWRITE_IF_EXISTS_OR_ADD
          http_filters:
          - name: envoy.filters.http.ext_authz
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.filters.http.ext_authz.v3.ExtAuthz
              transport_api_version: V3
              failure_mode_allow: false
              grpc_service:
                envoy_grpc: { cluster_name: opa }
                timeout: 1s
          - name: envoy.filters.http.router
            typed_config:
              "@type": type.googleapis.com/envoy.extensions.filters.http.router.v3.Router
  clusters:
  - name: project
    connect_timeout: 1s
    type: STATIC
    load_assignment:
      cluster_name: project
      endpoints:
      - lb_endpoints:
        - endpoint:
            address:
              socket_address: { address: 127.0.0.1, port_value: 3002 }
  - name: opa
    connect_timeout: 1s
    type: STATIC
    http2_protocol_options: {}
    load_assignment:
      cluster_name: opa
      endpoints:
      - lb_endpoints:
        - endpoint:
            address:
              socket_address: { address: 127.0.0.1, port_value: 19191 }
ENVOY
  # No client identity or device private keys mounted in Envoy.
  chown -R "$runner_uid:$runner_gid" "$chain/envoy"
  docker run --pull=never -d --name r98-joint-envoy --network container:r98-joint-opa --user "$runner_uid:$runner_gid" --cap-drop ALL --security-opt no-new-privileges --read-only --mount "type=bind,source=$chain/envoy,target=/chain,readonly" --entrypoint envoy lysle-r41/envoy:offline -c /chain/envoy.yaml --log-level warning >/dev/null
  for d in client proxy fastcgi uwsgi scgi; do mkdir "$chain/gateway/$d"; done
  # New isolated adapter; bootstrap copies trusted sources to a root-owned path.
  install -d -m 0755 "$chain/binding-registry" "$chain/binding-code" "$chain/binding-socket"
  for name in r98-owner-device-binding.py r98-owner-binding-nginx-auth.py r98-owner-separated-auth.py r98-owner-device-enrollment.py; do
    install -o root -g root -m 0444 "$source/scripts/$name" "$chain/binding-code/$name"
    cmp "$source/scripts/$name" "$chain/binding-code/$name"
  done
  install -o root -g root -m 0444 "$ident/tls.crt" "$chain/binding-code/identity-ca.crt"
  owner_uuid="$(python3 -c 'import uuid; print(uuid.uuid4())')"
  enrollment=(python3 -B "$chain/binding-code/r98-owner-device-enrollment.py")
  enroll_args=(--registry "$chain/binding-registry/registry.json" --owner-uuid "$owner_uuid")
  "${enrollment[@]}" init "${enroll_args[@]}"
  for n in a b; do
    "${enrollment[@]}" enroll "${enroll_args[@]}" --certificate "$chain/clients/$n.crt" --ca "$chain/ca/ca.crt"
  done
  registry_before="$(sha256sum "$chain/binding-registry/registry.json")"
  if "${enrollment[@]}" enroll "${enroll_args[@]}" --certificate "$chain/clients/a.crt" --ca "$chain/ca/ca.crt" >/dev/null 2>&1; then return 1; fi
  if "${enrollment[@]}" enroll "${enroll_args[@]}" --certificate "$chain/clients/c.crt" --ca "$chain/internal-ca.crt" >/dev/null 2>&1; then return 1; fi
  if "${enrollment[@]}" enroll --registry "$chain/binding-registry/registry.json" --owner-uuid "$(python3 -c 'import uuid;print(uuid.uuid4())')" --certificate "$chain/clients/c.crt" --ca "$chain/ca/ca.crt" >/dev/null 2>&1; then return 1; fi
  test "$registry_before" = "$(sha256sum "$chain/binding-registry/registry.json")"
  chown -R "$runner_uid:$runner_gid" "$chain/gateway"
  buid="$(id -u lysler98binding)"; bgid="$(id -g lysler98binding)"
  test "$buid" != "$runner_uid"; test "$buid" != "$puid"; test "$buid" != "$iuid"
  test "$bgid" != "$runner_gid"; test "$bgid" != "$pgid"; test "$bgid" != "$igid"
  python3 -B "$chain/binding-code/r98-owner-separated-auth.py" --socket "$chain/binding-socket/binding.sock" --registry "$chain/binding-registry/registry.json" --owner-uuid "$owner_uuid" --identity-ca "$chain/binding-code/identity-ca.crt" --gateway-uid "$runner_uid" --gateway-gid "$runner_gid" --worker-uid "$buid" --worker-gid "$bgid" > "$chain/binding.private" 2>&1 & binding_pid=$!
  for i in $(seq 1 30); do
    kill -0 "$binding_pid"
    if test -S "$chain/binding-socket/binding.sock" && test "$(awk '/^Uid:/{print $2}' "/proc/$binding_pid/status")" = "$buid"; then break; fi
    sleep 1
  done
  test -S "$chain/binding-socket/binding.sock"
  test "$(stat -c '%u:%g:%a' "$chain/binding-socket/binding.sock")" = "0:$runner_gid:660"
  awk -v u="$buid" -v g="$bgid" '
    /^Uid:/ { if (NF!=5 || $2!=u || $3!=u || $4!=u || $5!=u) exit 1; uid=1 }
    /^Gid:/ { if (NF!=5 || $2!=g || $3!=g || $4!=g || $5!=g) exit 1; gid=1 }
    /^Groups:/ { if (NF!=1) exit 1; groups=1 }
    END { if (!uid || !gid || !groups) exit 1 }
  ' "/proc/$binding_pid/status"
  for field in CapInh CapPrm CapBnd CapAmb CapEff; do grep -Eq "^$field:[[:space:]]+0+$" "/proc/$binding_pid/status"; done
  grep -Eq '^NoNewPrivs:[[:space:]]+1$' "/proc/$binding_pid/status"
  "${gateway_exec[@]}" test ! -w "$chain/binding-socket"
  "${gateway_exec[@]}" test ! -w "$chain/binding-code/r98-owner-separated-auth.py"
  "${gateway_exec[@]}" test ! -w "$chain/binding-registry/registry.json"
  if "${gateway_exec[@]}" kill -0 "$binding_pid" 2>/dev/null; then return 1; fi
  binding_exec=(setpriv --reuid "$buid" --regid "$bgid" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME=/tmp)
  "${binding_exec[@]}" test ! -r "$chain/gateway/server.key"
  "${binding_exec[@]}" test ! -r "$ident/db.sqlite3"
  "${binding_exec[@]}" test ! -r "$project/data/gitea.db"
  "${binding_exec[@]}" test ! -w "$chain/binding-registry/registry.json"
  if "${gateway_exec[@]}" "${enrollment[@]}" revoke "${enroll_args[@]}" --certificate "$chain/clients/a.crt" >/dev/null 2>&1; then return 1; fi
  test "$registry_before" = "$(sha256sum "$chain/binding-registry/registry.json")"
  printf '%s\n' 'distinct binding UID/GID, zero caps, root socket and protected registry; admin enrollment and negative cases passed' >> "$out/separated-binding-checks.txt"
  test "$(stat -c '%u:%a' "$chain/binding-registry/registry.json")" = 0:444
  "${project_exec[@]}" test ! -w "$chain/binding-registry/registry.json"
  "${identity_exec[@]}" test ! -w "$chain/binding-registry/registry.json"
  "${project_exec[@]}" test ! -w "$chain/binding-socket/binding.sock"
  "${identity_exec[@]}" test ! -w "$chain/binding-socket/binding.sock"
  for account in lysler97project lysler97identity; do
    setpriv --reuid "$(id -u "$account")" --regid "$(id -g "$account")" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME=/tmp python3 - "$chain/binding-socket/binding.sock" <<'PY'
import errno,socket,sys
with socket.socket(socket.AF_UNIX) as s:
    try:s.connect(sys.argv[1])
    except OSError as e:assert e.errno in (errno.EACCES,errno.EPERM),e
    else:raise AssertionError('untrusted service unexpectedly connected to binding socket')
PY
  done
  printf '%s\n' 'actual untrusted service socket connect denied' >> "$out/binding-checks.txt"
  cat > "$chain/gateway/nginx.conf" <<NGINX
worker_processes 1;
pid $chain/gateway/nginx.pid;
error_log $chain/gateway/error.log warn;
events { worker_connections 128; }
http {
  access_log off;
  client_body_temp_path $chain/gateway/client;
  proxy_temp_path $chain/gateway/proxy;
  fastcgi_temp_path $chain/gateway/fastcgi;
  uwsgi_temp_path $chain/gateway/uwsgi;
  scgi_temp_path $chain/gateway/scgi;
  server {
    listen 127.0.0.1:9443 ssl;
    server_name admin.example.com;
    ssl_certificate $chain/gateway/server.crt;
    ssl_certificate_key $chain/gateway/server.key;
    ssl_client_certificate $chain/gateway/device-ca.crt;
    ssl_crl $chain/gateway/device.crl;
    ssl_verify_client on;
    ssl_session_cache off;
    ssl_session_tickets off;
    location = /internal/auth {
      internal;
      proxy_pass http://unix:$chain/binding-socket/binding.sock:/binding;
      proxy_pass_request_headers off;
      proxy_pass_request_body off;
      proxy_set_header Content-Length "";
      proxy_set_header Host localhost;
      proxy_set_header X-Lysle-TLS-Verify \$ssl_client_verify;
      proxy_set_header X-Lysle-TLS-Cert \$ssl_client_escaped_cert;
      proxy_set_header X-Original-URL https://admin.example.com:9443\$request_uri;
      proxy_set_header X-Original-Method \$request_method;
      proxy_set_header X-Forwarded-Proto https;
      proxy_set_header X-Forwarded-Host admin.example.com:9443;
      proxy_set_header X-Forwarded-URI \$request_uri;
      proxy_set_header X-Forwarded-For \$remote_addr;
      proxy_set_header Cookie \$http_cookie;
    }
    location = /projects {
      limit_except GET { deny all; }
      auth_request /internal/auth;
      auth_request_set \$user \$upstream_http_remote_user;
      auth_request_set \$groups \$upstream_http_remote_groups;
      proxy_set_header Remote-User \$user;
      proxy_set_header Remote-Groups \$groups;
      proxy_set_header Remote-Is-Admin "";
      proxy_set_header Authorization "";
      proxy_set_header Cookie "";
      proxy_ssl_certificate $chain/gateway/gateway.crt;
      proxy_ssl_certificate_key $chain/gateway/gateway.key;
      proxy_ssl_trusted_certificate $chain/gateway/internal-ca.crt;
      proxy_ssl_verify on;
      proxy_ssl_name localhost;
      proxy_ssl_server_name on;
      proxy_http_version 1.1;
      proxy_set_header Connection "";
      proxy_pass https://127.0.0.1:18000/projects;
      add_header Cache-Control no-store always;
    }
    location / { return 404; }
  }
}
NGINX
  chown -R "$runner_uid:$runner_gid" "$chain/gateway"
  start_gateway
  for i in $(seq 1 30); do
    if ss -ltn | grep -q '127.0.0.1:18000'; then break; fi
    sleep 1
  done
  ss -ltn | grep -F '127.0.0.1:18000'
  curl -fsS --noproxy '*' --cacert "$chain/internal-ca.crt" --cert "$chain/gateway/gateway.crt" --key "$chain/gateway/gateway.key" --max-time 5 https://localhost:18000/projects -H 'Remote-User: owner' | jq -e 'any(.[];.title=="R96 recovery fixture")' >/dev/null
  test "$(curl -sS --noproxy '*' --cacert "$chain/internal-ca.crt" --cert "$chain/gateway/gateway.crt" --key "$chain/gateway/gateway.key" --max-time 5 https://localhost:18000/projects -H 'Remote-User: probe' -o /dev/null -w '%{http_code}')" = 403
  # Dedicated device CA cannot authenticate to the internal Envoy hop.
  local rc=0
  curl -fsS --noproxy '*' --cacert "$chain/internal-ca.crt" --cert "$chain/clients/b.crt" --key "$chain/clients/b.key" --max-time 5 https://localhost:18000/projects -H 'Remote-User: owner' >/dev/null 2>&1 || rc=$?
  case "$rc" in 35|56) ;; *) echo "Unexpected direct device-to-Envoy result $rc" >&2; return 1;; esac
  echo "Separate device CA and internal gateway trust boundary verified"
}
business(){
  local device="$1"; shift
  local options=()
  if test "$device" != none; then options=(--cert "$chain/clients/$device.crt" --key "$chain/clients/$device.key"); fi
  curl -sS --noproxy '*' --cacert "$chain/gateway/server.crt" --resolve admin.example.com:9443:127.0.0.1 --max-time 10 "${options[@]}" "$@" https://admin.example.com:9443/projects
}
business_allow(){ business "$1" --fail -b "$jar" | jq -e 'any(.[];.title=="R96 recovery fixture")' >/dev/null; }
business_deny(){
  local device="$1"; shift
  local code rc=0
  code="$(business "$device" "$@" -o /dev/null -w '%{http_code}' 2>/dev/null)" || rc=$?
  if test "$rc" = 0; then printf '%s\n' "$code" | grep -Ex '400|401|403|500|502|503|504' >/dev/null
  else case "$rc" in 35|56) ;; *) echo "Unexpected request error $rc" >&2; return 1;; esac; fi
}
# New enrollment tests must return an explicit auth denial, not an outage.
business_bound_deny(){
  local device="$1"; shift
  local code
  code="$(business "$device" "$@" -o /dev/null -w '%{http_code}')"
  test "$code" = 403
}
joint_firstfactor(){ business_deny b -b "$jar"; business_deny b -H 'Remote-User: owner' -H 'Remote-Groups: lysle-owner'; }
joint_mfa(){
  local who="$1"
  if test "$who" != owner; then
    business_deny b -b "$jar" -H 'Remote-User: owner'
    echo "Real same-group nonowner MFA denied through joint business chain"
    return
  fi
  business_allow b
  business_bound_deny c -b "$jar"
  business_bound_deny c -b "$jar" -H 'X-Lysle-TLS-Verify: SUCCESS' -H 'Remote-User: owner' -H 'X-Lysle-TLS-Cert: forged'
  business_deny none -b "$jar"
  business_deny b -b "$jar" -X POST
  if test "$revoked" = false; then
    business_allow a
    # Keep the actual MFA cookie valid while independent policy is suspended.
    docker pause r98-joint-opa >/dev/null
    business_deny b -b "$jar"
    docker unpause r98-joint-opa >/dev/null
    business_allow b
    # Revoke enrollment first while CA CRL is unchanged and NGINX stays running.
    "${enrollment[@]}" revoke "${enroll_args[@]}" --certificate "$chain/clients/a.crt"
    revoked_before="$(sha256sum "$chain/binding-registry/registry.json")"
    if "${enrollment[@]}" enroll "${enroll_args[@]}" --certificate "$chain/clients/a.crt" --ca "$chain/ca/ca.crt" >/dev/null 2>&1; then return 1; fi
    test "$revoked_before" = "$(sha256sum "$chain/binding-registry/registry.json")"
    printf '%s\n' 'revoked certificate cannot be enrolled again' >> "$out/separated-binding-checks.txt"
    business_bound_deny a -b "$jar"
    business_allow b
    sha256sum "$chain/binding-registry/registry.json" | cut -d' ' -f1 > "$out/revoked-registry-sha256.txt"
    printf '%s\n' 'registry-only revocation with valid MFA passed' >> "$out/binding-checks.txt"
    stop_gateway
    openssl ca -config "$chain/ca/openssl.cnf" -revoke "$chain/clients/a.crt" >/dev/null 2>&1
    openssl ca -gencrl -config "$chain/ca/openssl.cnf" -out "$chain/gateway/device.crl" >/dev/null 2>&1
    chown "$runner_uid:$runner_gid" "$chain/gateway/device.crl"
    start_gateway
    revoked=true
  fi
  test "$(sha256sum "$chain/binding-registry/registry.json" | cut -d' ' -f1)" = "$(cat "$out/revoked-registry-sha256.txt")"
  business_deny a -b "$jar"
  business_allow b
  printf '%s\n' 'MFA owner bound, unregistered cert and forged headers denied; revoked device denied, valid device allowed' >> "$out/binding-checks.txt"
  echo "Actual MFA business access: revoked device denied, other device allowed"
}
joint_logout(){ business_deny b -b "$dst/pre-logout.private"; }
