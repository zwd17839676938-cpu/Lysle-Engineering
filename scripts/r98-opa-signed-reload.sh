#!/usr/bin/env bash
# Isolated synthetic test on a disposable GitHub-hosted runner only.
# Reuse R98's TUF CLI, TLS roles, unmodified Rego rules and atomic file fixture.
set -euo pipefail
umask 077
kit="$1"; client="$2"; out="$3"
test "$(id -u)" = 0
test "$(readlink /proc/self/ns/net)" != "$(readlink /proc/1/ns/net)"
ip link set lo up
ip -json link show | jq -e 'length==1 and .[0].ifname=="lo"'
ip -json route show default | jq -e 'length==0'
image=openpolicyagent/opa@sha256:ec8889256b4141e2b9c4509e3a28f457d427b58ff1720d3fca813255736979dc
root="$(mktemp -d)"
cid=; origin_pid=
cleanup() {
  if test -n "$origin_pid"; then
    kill "$origin_pid" 2>/dev/null || true
    wait "$origin_pid" 2>/dev/null || true
  fi
  if test -n "$cid"; then
    docker logs "$cid" > "$out/opa.log" 2>&1 || true
    docker rm -f "$cid" >/dev/null || true
  fi
  rm -rf -- "$root"
}
trap cleanup EXIT
chmod 0711 "$root"
# No user provisioning. Reserve distinct numeric test identities only in this job.
service_uid=61231; eval_uid=61232; admin_uid=61233; cache_uid=61234; web_uid=61235
for uid in "$service_uid" "$eval_uid" "$admin_uid" "$cache_uid" "$web_uid"; do
  if getent passwd "$uid" >/dev/null || getent group "$uid" >/dev/null; then exit 1; fi
done
install -d -m 0755 "$root/bin" "$root/release" "$root/kit" "$root/web"
install -d -m 0700 "$root/pending"
install -d -m 0700 -o "$cache_uid" -g "$cache_uid" "$root/cache"
install -m 0555 "$client" "$root/bin/check-client"
install -m 0555 "$kit/tuf-client" "$root/kit/tuf-client"
install -m 0444 "$kit/signed-targets.tsv" "$kit/tested-commit" "$root/kit/"
cp -a "$kit"/v{1,2,3} "$root/kit/"
kit="$root/kit"
chown -R root:root "$kit"
chmod -R a+rX,a-w "$kit"
echo 'eb7109fad6a97f1c786c8ea7d0772df35bd746a9b825e306aecd8b8e99f4e53b  '"$kit/v1/metadata/1.root.json" | sha256sum --strict -c
echo 'f3b4a79321fdc73939ff72488e22c01a95bce5234734ea22487b4e1f8279795e  '"$kit/tuf-client" | sha256sum --strict -c
cd "$root"
mkdir -m 0700 "$root/ca" "$root/server" "$root/admin" "$root/evaluator"
# Adapt the publisher's documented TLS-authentication + basic authorization
# example, not custom authentication or a production authority.
# https://www.openpolicyagent.org/docs/security
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=R98-fixture-management-CA -keyout "$root/ca/ca.key" -out "$root/ca/ca.crt" >/dev/null 2>&1
for role in server admin evaluator; do
  openssl req -new -newkey rsa:2048 -nodes -subj "/CN=R98-fixture-$role" -keyout "$root/$role/tls.key" -out "$root/ca/$role.csr" >/dev/null 2>&1
  if test "$role" = server; then
    printf '%s\n' 'subjectAltName=IP:127.0.0.1' 'extendedKeyUsage=serverAuth' > "$root/ca/$role.ext"
  else
    printf '%s\n' 'extendedKeyUsage=clientAuth' > "$root/ca/$role.ext"
  fi
  openssl x509 -req -in "$root/ca/$role.csr" -CA "$root/ca/ca.crt" -CAkey "$root/ca/ca.key" -CAcreateserial -days 1 -extfile "$root/ca/$role.ext" -out "$root/$role/tls.crt" >/dev/null 2>&1
  cp "$root/ca/ca.crt" "$root/$role/ca.crt"
done
cat > "$root/server/system-authz.rego" <<'REGO'
package system.authz
default allow := false
allow if {
  input.identity == "CN=R98-fixture-admin"
  input.method in {"GET", "PUT"}
  input.path == ["v1", "data", "device_admission"]
}
allow if {
  input.identity == "CN=R98-fixture-evaluator"
  input.method == "POST"
  input.path == ["v1", "data", "envoy", "authz", "allow"]
}
REGO
# Reuse R98's existing isolated per-request decision shape
# (.github/workflows/r98-live-device-request-revocation.yml,
# blob 8b4fde1bf6100fe21419326a9eb559de5cbf7980).
cat > "$root/server/policy.rego" <<'REGO'
package envoy.authz
import input.attributes.request.http as http_request
default allow := false
allow if {
  http_request.method == "GET"
  http_request.path == "/projects"
  http_request.headers["x-lysle-tls-verified"] == "SUCCESS"
  data.device_admission[http_request.headers["x-lysle-device-serial"]] == true
}
REGO
chown -R "$service_uid:$service_uid" "$root/server"
chown -R "$eval_uid:$eval_uid" "$root/evaluator"
chown -R "$admin_uid:$admin_uid" "$root/admin"
chmod 0444 "$root/server/"*.rego
(cd server; sha256sum *.rego) > "$out/policies.sha256"

# Only the designated synthetic origin is visible to the unprivileged CLI.
cp -a "$kit/v1/." web/
chmod -R u+w web/
setpriv --reuid "$web_uid" --regid "$web_uid" --clear-groups --no-new-privs --bounding-set=-all \
  env -i PATH=/usr/bin:/bin HOME=/tmp python3 -IB -m http.server 18791 --bind 127.0.0.1 --directory "$root/web" > "$out/origin.log" 2>&1 &
origin_pid=$!
for _ in $(seq 1 50); do
  kill -0 "$origin_pid"
  if ss -ltn | grep -Fq '127.0.0.1:18791'; then break; fi
  sleep 0.1
done
curl -fsS --noproxy '*' --max-time 3 http://127.0.0.1:18791/metadata/1.root.json | cmp "$kit/v1/metadata/1.root.json" -
run_client() {
  local phase="$1"
  kill -0 "$origin_pid"
  setpriv --reuid "$cache_uid" --regid "$cache_uid" --clear-groups --no-new-privs --bounding-set=-all \
    env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME="$root/cache" /bin/bash "$root/bin/check-client" "$kit" "$root/cache" "$phase" > "$out/$phase.log" 2>&1
  (cd cache; sha256sum tuf_metadata/{root,timestamp,snapshot,targets}.json tuf_download/file1.txt) > "$out/$phase.sha256"
}
# Move one verified file, never the mutable cache or a partially written file.
# The pending file is on the same filesystem, outside the directory watched by OPA.
stage() {
  local version="$1" phase="$2" expected
  grep -Fxq 'get_exit=0' "$out/$phase.log"
  grep -Fxq "metadata_version=$version" "$out/$phase.log"
  expected="$(awk -v v="$version" '$1==v{print $2}' "$kit/signed-targets.tsv")"
  test "$expected" = "$(jq -er '.signed.targets["file1.txt"].hashes.sha256' "$root/cache/tuf_metadata/targets.json")"
  cmp "$kit/v$version/metadata/$version.targets.json" "$root/cache/tuf_metadata/targets.json"
  grep -Fxq "signed_sha256=$expected" "$out/$phase.log"
  grep -Fxq "cached_sha256=$expected" "$out/$phase.log"
  test ! -e pending/approved.json
  setpriv --reuid "$cache_uid" --regid "$cache_uid" --clear-groups --no-new-privs --bounding-set=-all \
    env -i PATH=/usr/bin:/bin cat "$root/cache/tuf_download/file1.txt" > pending/approved.json
  chmod 0444 pending/approved.json
  cmp "pending/approved.json" "$kit/v$version/targets/$expected.file1.txt"
  printf '%s  %s\n' "$expected" pending/approved.json | sha256sum --strict -c
  test "$(stat -c %d pending)" = "$(stat -c %d release)"
  test "$(stat -c '%u:%g:%a' pending/approved.json)" = 0:0:444
}
publish() {
  local version="$1" expected
  expected="$(awk -v v="$version" '$1==v{print $2}' "$kit/signed-targets.tsv")"
  printf '%s  %s\n' "$expected" pending/approved.json | sha256sum --strict -c
  python3 -IB - <<'PY'
import os
def sync_dir(name):
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
with open("pending/approved.json", "rb") as handle:
    os.fsync(handle.fileno())
sync_dir("pending")
os.replace("pending/approved.json", "release/approved.json")
sync_dir("release")
sync_dir("pending")
PY
  test ! -e pending/approved.json
  test "$(stat -c '%u:%g:%a' release/approved.json)" = 0:0:444
  printf '%s  %s\n' "$expected" release/approved.json | sha256sum --strict -c
  stat -c "$version %u %g %a %d %i %s" release/approved.json >> "$out/publications.txt"
  cp release/approved.json "$out/accepted-v$version.json"
  setpriv --reuid "$cache_uid" --regid "$cache_uid" --clear-groups --no-new-privs --bounding-set=-all \
    env -i PATH=/usr/bin:/bin sh -c 'test ! -w release && test ! -w release/approved.json && test ! -x pending'
}

url=https://127.0.0.1:18181
ready() {
  pid="$(docker inspect --format '{{.State.Pid}}' "$cid")"
  test "$pid" -gt 0
  docker inspect "$cid" | jq -e '.[0] | .HostConfig.NetworkMode=="none" and .HostConfig.ReadonlyRootfs and
    (.Mounts | length==2 and all(.[]; .RW==false) and ([.[].Destination] | sort) == ["/chain","/release"])'
  nsenter --target "$pid" --net ip -json link show | jq -e 'length==1 and .[0].ifname=="lo"'
  nsenter --target "$pid" --net ip -json route show default | jq -e 'length==0'
  test "$(readlink /proc/self/ns/net)" != "$(readlink "/proc/$pid/ns/net")"
  for _ in $(seq 1 60); do
    kill -0 "$pid"
    if nsenter --target "$pid" --net ss -ltn | grep -Fq '127.0.0.1:18181'; then break; fi
    sleep 0.1
  done
  nsenter --target "$pid" --net ss -ltn | grep -F '127.0.0.1:18181'
}
admin() {
  nsenter --target "$pid" --net setpriv --reuid "$admin_uid" --regid "$admin_uid" --clear-groups --no-new-privs --bounding-set=-all \
    env -i PATH=/usr/bin:/bin HOME=/tmp curl -fsS --noproxy '*' --max-time 5 --cacert "$root/admin/ca.crt" --cert "$root/admin/tls.crt" --key "$root/admin/tls.key" "$url/v1/data/device_admission"
}
evaluator() {
  nsenter --target "$pid" --net setpriv --reuid "$eval_uid" --regid "$eval_uid" --clear-groups --no-new-privs --bounding-set=-all \
    env -i PATH=/usr/bin:/bin HOME=/tmp curl -fsS --noproxy '*' --max-time 5 --cacert "$root/evaluator/ca.crt" --cert "$root/evaluator/tls.crt" --key "$root/evaluator/tls.key" "$@"
}
expected_data() { jq -ceS '.device_admission' "$out/accepted-v$1.json"; }
read_live() { admin | jq -ceS '.result | select(type=="object")'; }
decisions() {
  local phase="$1" version="$2" device expected req n response
  test "$pid" = "$(docker inspect --format '{{.State.Pid}}' "$cid")"
  test "$(read_live)" = "$(expected_data "$version")"
  cmp "$out/accepted-v$version.json" release/approved.json
  (cd server; sha256sum --strict -c --quiet "$out/policies.sha256")
  for n in 1 2 3; do
    for device in fixture-a fixture-b; do
      expected="$(jq -c --arg d "$device" '.device_admission[$d]' "$out/accepted-v$version.json")"
      req="$(jq -nc --arg d "$device" '{input:{attributes:{request:{http:{method:"GET",path:"/projects",headers:{"x-lysle-tls-verified":"SUCCESS","x-lysle-device-serial":$d}}}}}}')"
      response="$(evaluator -H 'Content-Type: application/json' --data "$req" "$url/v1/data/envoy/authz/allow")"
      printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$phase" "$pid" "$version" "$n" "$device" "$expected" "$response" >> "$out/decisions.tsv"
      jq -e --argjson expected "$expected" '(.result|type)=="boolean" and .result==$expected' <<< "$response" >/dev/null
    done
  done
}
reload() {
  local old="$1" version="$2" before after start now observed attempt
  before="$(expected_data "$old")"
  test "$(read_live)" = "$before"
  start="$(date +%s%N)"
  publish "$version"
  after="$(expected_data "$version")"
  test "$before" != "$after"
  for attempt in $(seq 1 60); do
    observed="$(read_live)"
    now="$(date +%s%N)"
    printf '%s\t%s\t%s\t%s\t%s\n' "$version" "$pid" "$attempt" "$((now-start))" "$observed" >> "$out/reload.tsv"
    if test "$observed" = "$after"; then return 0; fi
    test "$observed" = "$before"
    sleep 0.1
  done
  return 1
}

run_client initial
stage 1 initial
publish 1
cid="$(docker run --pull=never -d --network none --user "$service_uid:$service_uid" --cap-drop ALL \
  --security-opt no-new-privileges --read-only --mount "type=bind,source=$root/server,target=/chain,readonly" \
  --mount "type=bind,source=$root/release,target=/release,readonly" "$image" run --server --watch \
  --addr=https://127.0.0.1:18181 --authentication=tls --authorization=basic --log-format=json --skip-version-check \
  --tls-cert-file=/chain/tls.crt --tls-private-key-file=/chain/tls.key --tls-ca-cert-file=/chain/ca.crt \
  /chain/system-authz.rego /chain/policy.rego /release)"
ready
first_pid="$pid"
decisions initial 1

cp -a "$kit/v2/." web/
run_client update
stage 2 update
decisions pending 1
reload 1 2
decisions first-revocation 2

# In this fixture an incomplete repository must not advance publication.
# Observe old data via management GET only. Do not issue application decisions
# on a failed refresh. This does not establish production traffic suspension.
cp -a "$kit/v3/metadata/." web/metadata/
run_client missing
grep -Fxq 'get_exit=1' "$out/missing.log"
test ! -e pending/approved.json
cmp release/approved.json "$out/accepted-v2.json"
read_live > "$out/while-missing.json"
test "$(cat "$out/while-missing.json")" = "$(expected_data 2)"
cp -a "$kit/v3/targets/." web/targets/
run_client resume
cmp <(head -4 "$out/missing.sha256") <(head -4 "$out/resume.sha256")
stage 3 resume
reload 2 3
decisions second-revocation 3
test "$pid" = "$first_pid"

cp "$kit/v2/metadata/timestamp.json" web/metadata/
run_client older
grep -Fxq 'get_exit=1' "$out/older.log"
cmp "$out/resume.sha256" "$out/older.sha256"
cmp release/approved.json "$out/accepted-v3.json"
cp "$kit/v3/metadata/timestamp.json" web/metadata/
run_client current
cmp "$out/resume.sha256" "$out/current.sha256"
decisions restored 3

# Verify the native watcher, then cold-read the same root-owned release.
docker logs "$cid" > "$out/before-restart.log" 2>&1
jq -sc '[.[] | select(.msg=="Processed file watch event.")]' "$out/before-restart.log" > "$out/watch-events.json"
jq -e 'length>=2 and all(.[]; .err==null)' "$out/watch-events.json"
docker stop --time 10 "$cid" >/dev/null
test "$(docker inspect --format '{{.State.Running}}' "$cid")" = false
docker start "$cid" >/dev/null
ready
test "$pid" != "$first_pid"
decisions restart 3
# Six phases, three requests per device per phase. Inspect the exact order,
# process, release, device and boolean returned by OPA, including cold restart.
jq -Rse --arg p1 "$first_pid" --arg p2 "$pid" '
  [split("\n")[] | select(length>0) | split("\t") |
    [.[0],.[1],(.[2]|tonumber),(.[3]|tonumber),.[4],(.[5]|fromjson),(.[6]|fromjson|.result)]] as $actual |
  [["initial",1],["pending",1],["first-revocation",2],["second-revocation",3],
   ["restored",3],["restart",3]] as $phases |
  [$phases[] as $p | range(1;4) as $i | ["fixture-a","fixture-b"][] as $d |
    (if $d=="fixture-a" then $p[1]==1 else $p[1]<3 end) as $decision |
    [$p[0],(if $p[0]=="restart" then $p2 else $p1 end),$p[1],$i,$d,$decision,$decision]] as $expected |
  ($p1!=$p2) and ($actual==$expected) and ($actual|length==36)
' "$out/decisions.tsv"
jq -se '
  [.[] | select(.msg=="Sent response.")] as $served |
  all($served[]; .resp_status==200 and ((.req_method=="GET" and .req_path=="/v1/data/device_admission") or
    (.req_method=="POST" and .req_path=="/v1/data/envoy/authz/allow"))) and
  ([$served[] | select(.req_method=="POST")] |
  length==30 and all(.[]; .req_path=="/v1/data/envoy/authz/allow" and .resp_status==200))
' "$out/before-restart.log"
docker logs "$cid" > "$out/including-restart.log" 2>&1
jq -se '
  [.[] | select(.msg=="Sent response.")] as $served |
  all($served[]; .resp_status==200 and ((.req_method=="GET" and .req_path=="/v1/data/device_admission") or
    (.req_method=="POST" and .req_path=="/v1/data/envoy/authz/allow"))) and
  ([$served[] | select(.req_method=="POST")] |
  length==36 and all(.[]; .req_path=="/v1/data/envoy/authz/allow" and .resp_status==200))
' "$out/including-restart.log"
test "$(wc -l < "$out/publications.txt")" = 3
test "$(grep -c 'GET /metadata/timestamp.json HTTP' "$out/origin.log")" = 6
hash="$(awk '$1==3{print $2}' "$kit/signed-targets.tsv")"
for status in 404 200; do grep -F "GET /targets/$hash.file1.txt HTTP/1.1\" $status" "$out/origin.log"; done
printf '%s\t%s\n' "$first_pid" "$pid" > "$out/pids.tsv"
jq -n '{same_process_two_reloads:true,synthetic_only:true,incomplete_delivery_held_at_v2:true,
  signed_v2_replay_refused:true,restart_read_v3:true,real_owner:false,traffic_suspension_verified:false,
  automatic_revocation_authority:false,physical_durability:false,production_clearance:false}' > "$out/result.json"
