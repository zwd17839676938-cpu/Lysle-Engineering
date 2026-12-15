#!/usr/bin/env bash
# Disposable certificates only. No private key or CA database is retained.
set -euo pipefail
umask 077
cfg="$(realpath "$1")"
out="$(realpath "$2")"
image=envoyproxy/envoy@sha256:a85fb4ac4bce750803b9db6306152db456864486e36f61559731f9033a9293f0
work="$(mktemp -d)"
name="lysle-r98-device-revocation"
cleanup(){ docker rm -f "$name" >/dev/null 2>&1 || true; rm -rf -- "$work"; }
trap cleanup EXIT
mkdir "$work/ca" "$work/chain" "$work/clients"
cd "$work"
mkdir ca/newcerts
touch ca/index.txt
printf '1000\n' > ca/serial
printf '1000\n' > ca/crlnumber
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj /CN=R98-disposable-CA -keyout ca/ca.key -out chain/ca.crt > /dev/null 2>&1
cat > ca.cnf <<'CONF'
[ca]
default_ca=local
[local]
database=ca/index.txt
new_certs_dir=ca/newcerts
certificate=chain/ca.crt
private_key=ca/ca.key
serial=ca/serial
crlnumber=ca/crlnumber
default_md=sha256
default_days=1
default_crl_days=1
policy=policy
unique_subject=no
[policy]
commonName=supplied
[server]
basicConstraints=critical,CA:false
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:localhost
[client]
basicConstraints=critical,CA:false
keyUsage=critical,digitalSignature
extendedKeyUsage=clientAuth
CONF
issue(){
  local label="$1" dir="$2" extension="$3"
  openssl req -new -newkey rsa:2048 -nodes -subj "/CN=$label" -keyout "$dir/$label.key" -out "ca/$label.csr" >/dev/null 2>&1
  openssl ca -batch -notext -config ca.cnf -extensions "$extension" -in "ca/$label.csr" -out "$dir/$label.crt" >/dev/null 2>&1
}
issue server chain server
issue device-a clients client
issue device-b clients client
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=untrusted-device -keyout clients/rogue.key -out clients/rogue.crt >/dev/null 2>&1
openssl ca -gencrl -config ca.cnf -out chain/client.crl >/dev/null 2>&1
cp "$cfg" chain/envoy.yaml
docker image inspect "$image" >/dev/null
start(){
  docker run -d --name "$name" --network none --user "$(id -u):$(id -g)" --cap-drop ALL --security-opt no-new-privileges --read-only --mount "type=bind,source=$work/chain,target=/chain,readonly" --entrypoint envoy "$image" -c /chain/envoy.yaml --log-level warning >/dev/null
  pid="$(docker inspect --format '{{.State.Pid}}' "$name")"
  test "$pid" -gt 0
  test "$(docker inspect --format '{{.HostConfig.NetworkMode}}' "$name")" = none
  test "$(sudo nsenter --target "$pid" --net ip -json link show | jq 'length')" = 1
}
request(){
  sudo nsenter --target "$pid" --net setpriv --reuid "$(id -u)" --regid "$(id -g)" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME="$work" curl --noproxy '*' --cacert "$work/chain/ca.crt" --tlsv1.2 --tls-max 1.2 --connect-timeout 2 --max-time 5 -fsS "$@" https://localhost:18443/device-probe
}
allow(){
  local label="$1"
  test "$(request --cert "$work/clients/$label.crt" --key "$work/clients/$label.key")" = "R98 transport gate passed"
}
deny(){
  local rc=0
  request "$@" >/dev/null 2>&1 || rc=$?
  # Require curl's TLS handshake/receive failure, not an HTTP denial or timeout.
  case "$rc" in 35|56) ;; *) echo "Unexpected denial result: $rc" >&2; return 1;; esac
}
ready(){
  for i in $(seq 1 30); do
    if allow device-b 2>/dev/null; then return; fi
    sleep 1
  done
  docker logs --tail 20 "$name" >&2
  return 1
}
start; ready
allow device-a
allow device-b
deny
deny --cert "$work/clients/rogue.crt" --key "$work/clients/rogue.key"
allow device-b
echo "Native mTLS accepted two test devices and denied missing/untrusted credentials"
docker rm -f "$name" >/dev/null
openssl ca -config ca.cnf -revoke clients/device-a.crt >/dev/null 2>&1
openssl ca -gencrl -config ca.cnf -out chain/client.crl >/dev/null 2>&1
if openssl verify -crl_check -CAfile chain/ca.crt -CRLfile chain/client.crl clients/device-a.crt >/dev/null 2>&1; then
  echo "Revoked device still validates" >&2; exit 1
fi
openssl verify -crl_check -CAfile chain/ca.crt -CRLfile chain/client.crl clients/device-b.crt >/dev/null
start; ready
deny --cert "$work/clients/device-a.crt" --key "$work/clients/device-a.key"
allow device-b
deny
deny --cert "$work/clients/rogue.crt" --key "$work/clients/rogue.key"
allow device-b
printf '%s\n' '{"native_envoy":true,"disconnected_network":true,"two_test_devices_initially_allowed":true,"missing_client_certificate_denied":true,"untrusted_certificate_denied":true,"revoked_device_denied_after_restart":true,"other_device_still_allowed":true,"formal_owner":false,"physical_device":false,"production_clearance":false,"live_session_revocation_verified":false}' > "$out/summary.json"
cat "$out/summary.json"
