#!/usr/bin/env bash
set -euo pipefail
umask 077
trap 'echo "Service test failed at line $LINENO" >&2' ERR
archive="$1"; dst="$2"; out="$3"; source="$4"
runner_uid="$5"; runner_gid="$6"
source "$source/scripts/r98-live-device-chain-functions.sh"
test "$(id -u)" = 0
puid="$(id -u lysler97project)"; pgid="$(id -g lysler97project)"
iuid="$(id -u lysler97identity)"; igid="$(id -g lysler97identity)"
test "$puid" != "$iuid"; test "$puid" != "$runner_uid"; test "$iuid" != "$runner_uid"
for account in lysler97project lysler97identity; do getent passwd "$account" | grep -q ":/usr/sbin/nologin$"; done
test -z "$(ls -A "$dst")"
ip -json link show > "$out/namespace-links.json"
ip -json -4 route show default > "$out/namespace-default-route.json"
jq -e 'length==1 and .[0].ifname=="lo" and (.[0].flags|index("UP"))' "$out/namespace-links.json"
jq -e 'length==0' "$out/namespace-default-route.json"
tar -xzf "$archive" -C "$dst" --no-same-owner --no-same-permissions
(cd "$dst"; sha256sum --strict --check SHA256SUMS)
cmp "$dst/SHA256SUMS" "$out/payload-SHA256SUMS"
mkdir -p "$dst/state/project/custom" "$dst/state/identity" "$dst/repo" "$dst/cache" "$dst/recovered"
project="$dst/state/project"; ident="$dst/state/identity"
chmod 0711 "$dst" "$dst/state"
chmod 0755 "$dst/bin"; chmod 0555 "$dst/bin/"*
chown -R root:root "$dst/bin"
chmod 0700 "$project" "$ident"
project_exec=(setpriv --reuid "$puid" --regid "$pgid" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME="$project")
identity_exec=(setpriv --reuid "$iuid" --regid "$igid" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME="$ident" AUTHELIA_STORAGE_ENCRYPTION_KEY_FILE="$ident/storage-key" AUTHELIA_SESSION_SECRET_FILE="$ident/session-key" AUTHELIA_IDENTITY_VALIDATION_RESET_PASSWORD_JWT_SECRET_FILE="$ident/jwt-key")
runner_exec=(setpriv --reuid "$runner_uid" --regid "$runner_gid" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME=/tmp)
sed -e "s/^RUN_USER = runner$/RUN_USER = lysler97project/" -e "s|^APP_DATA_PATH = data$|APP_DATA_PATH = $project/data|" -e "s|^PATH = data/gitea.db$|PATH = $project/data/gitea.db|" "$source/integrations/project/r13-test/app.ini" > "$project/app.ini"
printf '\n[repository]\nROOT = %s/data/gitea-repositories\n[log]\nROOT_PATH = %s/log\n' "$project" "$project" >> "$project/app.ini"
grep -Fx "PATH = $project/data/gitea.db" "$project/app.ini"
grep -Fx "APP_DATA_PATH = $project/data" "$project/app.ini"
grep -Fx "ROOT = $project/data/gitea-repositories" "$project/app.ini"
sed "s|/srv/lysle-owner|$ident|g" "$source/integrations/security/r24-owner-local/configuration.yml" > "$ident/configuration.yml"
for name in storage session jwt; do openssl rand -hex 32 > "$ident/$name-key"; done
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj '/CN=login.example.com' -addext 'subjectAltName=DNS:login.example.com' -keyout "$ident/tls.key" -out "$ident/tls.crt" >/dev/null 2>&1
pw="$(openssl rand -hex 24)"
digest="$("$dst/bin/authelia" crypto hash generate argon2 --password "$pw" | sed -n 's/^Digest: //p')"
test -n "$digest"
printf 'users:\n  owner:\n    displayname: "Synthetic Owner"\n    email: "owner@example.invalid"\n    password: "%s"\n    groups: ["lysle-owner"]\n' "$digest" > "$ident/users.yml"
unset digest
probe_pw="$(openssl rand -hex 24)"
digest="$("$dst/bin/authelia" crypto hash generate argon2 --password "$probe_pw" | sed -n 's/^Digest: //p')"
test -n "$digest"
printf '  probe:\n    displayname: "Synthetic nonowner"\n    email: "probe@example.invalid"\n    password: "%s"\n    groups: ["lysle-owner"]\n' "$digest" >> "$ident/users.yml"
unset digest
chown -R "$puid:$pgid" "$project"
chown -R "$iuid:$igid" "$ident"
"${identity_exec[@]}" "$dst/bin/authelia" config validate --config "$ident/configuration.yml" > "$dst/validation.private" 2>&1
cd "$project"
gitea=("${project_exec[@]}" "$dst/bin/gitea" --work-path "$project" --custom-path "$project/custom" --config "$project/app.ini")
base=(curl -fsS --noproxy '*' --cacert "$ident/tls.crt" --resolve login.example.com:9091:127.0.0.1 --max-time 10)
url=https://login.example.com:9091
gp=; ap=
cleanup(){ cleanup_chain; if test -n "$gp"; then kill -TERM "$gp" 2>/dev/null || true; wait "$gp" 2>/dev/null || true; fi; if test -n "$ap"; then kill -TERM "$ap" 2>/dev/null || true; wait "$ap" 2>/dev/null || true; fi; }
trap cleanup EXIT
start(){
  "${gitea[@]}" web > "$dst/gitea.private" 2>&1 & gp=$!
  "${identity_exec[@]}" "$dst/bin/authelia" --config "$ident/configuration.yml" > "$dst/authelia.private" 2>&1 & ap=$!
  for i in $(seq 1 60); do
    kill -0 "$gp"; kill -0 "$ap"
    if curl -fsS --max-time 2 http://127.0.0.1:3002/api/healthz 2>/dev/null | jq -e '.status=="pass"' >/dev/null && "${base[@]}" "$url/api/health" 2>/dev/null | jq -e '.status=="OK"' >/dev/null; then break; fi
    sleep 1
  done
  curl -fsS http://127.0.0.1:3002/api/healthz | jq -e '.status=="pass"'
  "${base[@]}" "$url/api/health" | jq -e '.status=="OK"'
  test "$(awk '/^Uid:/{print $2}' "/proc/$gp/status")" = "$puid"
  test "$(awk '/^Uid:/{print $2}' "/proc/$ap/status")" = "$iuid"
  for pair in "$gp:$puid:$pgid" "$ap:$iuid:$igid"; do
    IFS=: read -r pid expected_uid expected_gid <<< "$pair"
    awk -v u="$expected_uid" -v g="$expected_gid" '
      /^Uid:/ { if (NF!=5 || $2!=u || $3!=u || $4!=u || $5!=u) exit 1; uid=1 }
      /^Gid:/ { if (NF!=5 || $2!=g || $3!=g || $4!=g || $5!=g) exit 1; gid=1 }
      /^Groups:/ { if (NF!=1) exit 1; groups=1 }
      END { if (!uid || !gid || !groups) exit 1 }
    ' "/proc/$pid/status"
    grep -Eq '^NoNewPrivs:[[:space:]]+1$' "/proc/$pid/status"
    grep -Eq '^CapEff:[[:space:]]+0+$' "/proc/$pid/status"
    test "$(readlink "/proc/$pid/ns/net")" = "$(readlink /proc/self/ns/net)"
  done
  echo "Distinct nonlogin service UIDs, no effective capabilities, no-new-privileges verified"
}
stop(){ kill -TERM "$gp" "$ap"; wait "$gp" || true; wait "$ap" || true; gp=; ap=; }
authz=(curl -sS --noproxy '*' --cacert "$ident/tls.crt" --resolve login.example.com:9091:127.0.0.1 --max-time 10 -H 'X-Forwarded-Method: GET' -H 'X-Forwarded-Proto: https' -H 'X-Forwarded-URI: /' -H 'X-Forwarded-Host: admin.example.com' -H 'Accept: text/html; charset=utf8')
login(){
  local user="${1:-owner}" password="$pw" key="$seed"
  if test "$user" = probe; then password="$probe_pw"; key="$probe_seed"; fi
  test "$user" = owner || test "$user" = probe
  jar="$dst/session.private"; rm -f "$jar"
  "${base[@]}" -c "$jar" -H 'Content-Type: application/json' -X POST "$url/api/firstfactor" -d "$(jq -nc --arg p "$password" --arg u "$user" '{username:$u,password:$p,keepMeLoggedIn:false,targetURL:"https://admin.example.com/"}')" | jq -e '.status=="OK"'
  "${base[@]}" -b "$jar" -c "$jar" "$url/api/state" | jq -e --arg u "$user" '.status=="OK" and .data.username==$u and .data.authentication_level==1'
  status="$("${authz[@]}" -b "$jar" -o /dev/null -w '%{http_code}' "$url/api/authz/forward-auth-attributes")"
  printf '%s\n' "$status" | grep -Ex '302|401|403'
  joint_firstfactor
  csrf="$(awk '$6 ~ /_csrf$/ {print $7}' "$jar" | tail -n 1)"
  test -n "$csrf"
  while test "$(($(date +%s)/30))" = "$last_slot" || test "$(($(date +%s)%30))" -gt 24; do sleep 1; done
  last_slot="$(($(date +%s)/30))"
  export R96_TOTP_SEED="$key"
  token="$(python3 - <<'PY'
import base64,hashlib,hmac,os,struct,time
key=base64.b32decode(os.environ["R96_TOTP_SEED"])
d=hmac.new(key,struct.pack(">Q",int(time.time())//30),hashlib.sha1).digest()
offset=d[-1]&15
print(f"{(int.from_bytes(d[offset:offset+4],'big')&0x7fffffff)%1000000:06d}")
PY
  )"
  unset R96_TOTP_SEED
  "${base[@]}" -b "$jar" -c "$jar" -H "X-CSRF-Token: $csrf" -H 'Content-Type: application/json' -X POST "$url/api/secondfactor/totp" -d "$(jq -nc --arg token "$token" '{token:$token,targetURL:"https://admin.example.com/"}')" | jq -e '.status=="OK"'
  unset token
  "${base[@]}" -b "$jar" -c "$jar" "$url/api/state" | jq -e --arg u "$user" '.status=="OK" and .data.username==$u and .data.authentication_level==2'
  status="$("${authz[@]}" -b "$jar" -D "$dst/mfa.private" -o /dev/null -w '%{http_code}' "$url/api/authz/forward-auth-attributes")"
  if test "$user" = owner; then
    test "$status" = 200
    tr -d '\r' < "$dst/mfa.private" | grep -iFx 'Remote-User: owner' >/dev/null
  else
    printf '%s\n' "$status" | grep -Ex '302|401|403'
    status="$("${authz[@]}" -b "$jar" -H 'Remote-User: owner' -H 'Remote-Groups: lysle-owner' -o /dev/null -w '%{http_code}' "$url/api/authz/forward-auth-attributes")"
    printf '%s\n' "$status" | grep -Ex '302|401|403'
    echo "Real same-group nonowner MFA authenticated but authorization denied, forged identity headers denied"
  fi
  joint_mfa "$user"
  cp "$jar" "$dst/pre-logout.private"
  csrf="$(awk '$6 ~ /_csrf$/ {print $7}' "$jar" | tail -n 1)"
  test -n "$csrf"
  "${base[@]}" -b "$jar" -c "$jar" -H "X-CSRF-Token: $csrf" -H 'Content-Type: application/json' -X POST "$url/api/logout" -d '{}' | jq -e '.status=="OK"'
  "${base[@]}" -b "$jar" "$url/api/state" | jq -e '.status=="OK" and .data.username=="" and .data.authentication_level==0'
  status="$("${authz[@]}" -b "$dst/pre-logout.private" -o /dev/null -w '%{http_code}' "$url/api/authz/forward-auth-attributes")"
  printf '%s\n' "$status" | grep -Ex '302|401|403'
  joint_logout
  echo "Native TOTP, exact identity authorization, logout and old-session denial passed"
}
start
seed="$(openssl rand 20 | base32 -w0)"
probe_seed="$(openssl rand 20 | base32 -w0)"
last_slot=-1
"${identity_exec[@]}" "$dst/bin/authelia" storage user totp generate owner --config "$ident/configuration.yml" --secret "$seed" --algorithm SHA1 --period 30 --digits 6 > "$dst/provision.private" 2>&1
"${identity_exec[@]}" "$dst/bin/authelia" storage user totp generate probe --config "$ident/configuration.yml" --secret "$probe_seed" --algorithm SHA1 --period 30 --digits 6 > "$dst/probe-provision.private" 2>&1
echo "Both native service health gates passed"
"${gitea[@]}" admin user create --username r96fixture --email fixture@example.invalid --password "$(openssl rand -hex 24)" --must-change-password=false > "$dst/user.private" 2>&1
write="$("${gitea[@]}" admin user generate-access-token --username r96fixture --token-name r96-write --scopes write:repository,write:issue,write:user --raw)"
read="$("${gitea[@]}" admin user generate-access-token --username r96fixture --token-name r96-read --scopes read:repository,read:issue,read:user --raw)"
test -n "$write"; test -n "$read"
api=http://127.0.0.1:3002/api/v1
curl -fsS -H "Authorization: token $write" -H 'Content-Type: application/json' -d '{"name":"r96-fixture","private":true,"auto_init":true}' "$api/user/repos" | jq -e '.name=="r96-fixture" and .private==true' >/dev/null
curl -fsS -H "Authorization: token $write" -H 'Content-Type: application/json' -d '{"title":"R96 recovery fixture"}' "$api/repos/r96fixture/r96-fixture/issues" | jq -e '.title=="R96 recovery fixture"' >/dev/null
verify_project(){
  curl -fsS -H "Authorization: token $read" "$api/repos/r96fixture/r96-fixture/issues" | jq -e 'any(.[];.title=="R96 recovery fixture")' >/dev/null
  code="$(curl -sS -o /dev/null -w '%{http_code}' "$api/repos/r96fixture/r96-fixture/issues")"
  printf '%s\n' "$code" | grep -Ex '401|403|404'
  code="$(curl -sS -H "Authorization: token $read" -H 'Content-Type: application/json' -d '{"title":"denied"}' -o /dev/null -w '%{http_code}' "$api/repos/r96fixture/r96-fixture/issues")"
  printf '%s\n' "$code" | grep -Ex '401|403|404'
}
# Exercise actual non-destructive open(2) denial, not merely mode predicates.
deny_open(){
  local account="$1" kind="$2" path="$3"
  test -e "$path"
  setpriv --reuid "$(id -u "$account")" --regid "$(id -g "$account")" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME=/tmp python3 - "$kind" "$path" <<'PY'
import errno, os, sys
kind, path = sys.argv[1:]
flags = (os.O_RDONLY | os.O_DIRECTORY,) if kind == "dir" else (os.O_RDONLY, os.O_WRONLY)
for flag in flags:
    try:
        fd = os.open(path, flag | os.O_NOFOLLOW)
    except OSError as exc:
        if exc.errno not in (errno.EACCES, errno.EPERM):
            raise
    else:
        os.close(fd)
        raise AssertionError("protected path unexpectedly opened")
PY
}
verify_isolation(){
  test -s "$project/data/gitea.db"; test -s "$ident/db.sqlite3"
  "${project_exec[@]}" test -r "$project/data/gitea.db"
  "${identity_exec[@]}" test -r "$ident/db.sqlite3"
  for f in "$ident/db.sqlite3" "$ident/tls.key" "$ident/storage-key" "$ident/session-key" "$ident/jwt-key" "$ident/users.yml"; do
    test -s "$f"
    "${project_exec[@]}" test ! -r "$f"
    "${project_exec[@]}" test ! -w "$f"
    "${runner_exec[@]}" test ! -r "$f"
  done
  for f in "$project/data/gitea.db" "$project/app.ini"; do
    test -s "$f"
    "${identity_exec[@]}" test ! -r "$f"
    "${identity_exec[@]}" test ! -w "$f"
    "${runner_exec[@]}" test ! -r "$f"
  done
  for f in "$dst/bin/gitea" "$dst/bin/authelia" "$dst/bin/restic"; do
    "${project_exec[@]}" test ! -w "$f"
    "${identity_exec[@]}" test ! -w "$f"
  done
  for pid in "$gp" "$ap"; do
    for field in CapInh CapPrm CapBnd CapAmb; do
      grep -Eq "^$field:[[:space:]]+0+$" "/proc/$pid/status"
    done
  done
  for f in "$dst/bin" "$dst"; do
    "${project_exec[@]}" test ! -w "$f"
    "${identity_exec[@]}" test ! -w "$f"
  done
  for f in "$dst/repo" "$dst/cache" "$dst/recovered"; do
    "${project_exec[@]}" test ! -r "$f"
    "${identity_exec[@]}" test ! -r "$f"
    "${project_exec[@]}" test ! -w "$f"
    "${identity_exec[@]}" test ! -w "$f"
  done
  for f in "$ident/db.sqlite3" "$ident/tls.key" "$ident/storage-key" "$ident/session-key" "$ident/jwt-key" "$ident/users.yml"; do
    deny_open lysler97project file "$f"
  done
  for f in "$project/data/gitea.db" "$project/app.ini"; do
    deny_open lysler97identity file "$f"
  done
  for f in "$dst/repo" "$dst/cache" "$dst/recovered"; do
    test "$(stat -c '%u:%a' "$f")" = 0:700
    for account in lysler97project lysler97identity; do
      deny_open "$account" dir "$f"
    done
    "${project_exec[@]}" test ! -x "$f"
    "${identity_exec[@]}" test ! -x "$f"
  done
  if test -d "$dst/pre-recovery"; then
    test "$(stat -c '%u:%a' "$dst/pre-recovery")" = 0:700
    for account in lysler97project lysler97identity; do
      deny_open "$account" dir "$dst/pre-recovery"
      deny_open "$account" file "$dst/pre-recovery/project/data/gitea.db"
      deny_open "$account" file "$dst/pre-recovery/identity/db.sqlite3"
    done
  fi
  # Probe actual directory mutation using only a fresh nonexistent sentinel.
  for account in lysler97project lysler97identity; do
    for protected in "$dst/bin" "$dst/repo" "$dst/cache" "$dst/recovered"; do
      setpriv --reuid "$(id -u "$account")" --regid "$(id -g "$account")" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME=/tmp python3 - "$protected" <<'PY'
import errno, os, sys, uuid
path = os.path.join(sys.argv[1], ".lysle-r98-probe-" + uuid.uuid4().hex)
try:
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
except OSError as exc:
    if exc.errno not in (errno.EACCES, errno.EPERM):
        raise
else:
    os.close(fd)
    os.unlink(path)
    raise AssertionError("protected directory unexpectedly permits file creation")
PY
    done
  done
  echo "Actual protected directory creation denied before and after recovery"
  echo "Actual open denial, complete process identity and recovery staging boundary passed"
  echo "All capability sets empty, parent directories immutable and backup state inaccessible to service accounts"
  echo "Actual reciprocal database/key access denials and immutable executable checks passed"
}
verify_device_trust_files(){
  test "$(stat -c '%u:%a' "$chain/ca")" = 0:700
  test "$(stat -c '%u:%a' "$chain/ca/ca.key")" = 0:600
  test "$(stat -c '%u:%a' "$chain/gateway/device.crl")" = "$runner_uid:600"
  openssl crl -in "$chain/gateway/device.crl" -noout -verify -CAfile "$chain/gateway/device-ca.crt" >/dev/null
  if openssl verify -crl_check -CAfile "$chain/gateway/device-ca.crt" -CRLfile "$chain/gateway/device.crl" "$chain/clients/a.crt" > "$dst/revoked-check.private" 2>&1; then return 1; fi
  grep -F "certificate revoked" "$dst/revoked-check.private" >/dev/null
  openssl verify -crl_check -CAfile "$chain/gateway/device-ca.crt" -CRLfile "$chain/gateway/device.crl" "$chain/clients/b.crt" >/dev/null
  for account in lysler97project lysler97identity; do
    deny_open "$account" file "$chain/ca/ca.key"
    deny_open "$account" file "$chain/gateway/server.key"
    deny_open "$account" file "$chain/gateway/gateway.key"
  done
  "${runner_exec[@]}" test ! -r "$chain/ca/ca.key"
  echo "Actual CA/CRL signature and revoked/nonrevoked certificate checks; cross-account private key access denied"
}
verify_project
start_chain
login owner
login probe
verify_isolation
verify_device_trust_files
echo "Native project read/write scope and first-factor denial passed"
stop_gateway
stop
test -s "$project/data/gitea.db" || { echo "Gitea exact configured database missing"; exit 1; }
test -s "$ident/db.sqlite3" || { echo "Authelia exact configured database missing"; exit 1; }
test -d "$project/data/gitea-repositories/r96fixture/r96-fixture.git"
python3 - "$project/data/gitea.db" "$ident/db.sqlite3" <<'PY'
import pathlib,sys,sqlite3
for f in sys.argv[1:]:
    p=pathlib.Path(f);assert p.is_file() and p.stat().st_size>0
    with sqlite3.connect("file:"+str(p)+"?mode=ro",uri=True) as db:assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
print("Both exact configured SQLite databases passed integrity_check")
PY
cd "$dst"
export RESTIC_REPOSITORY="$dst/repo" RESTIC_CACHE_DIR="$dst/cache"
export RESTIC_PASSWORD="$(openssl rand -hex 32)"
"$dst/bin/restic" init >/dev/null
"$dst/bin/restic" backup "$dst/state" "$chain/ca" "$chain/gateway" >/dev/null
# Do not include the synthetic client private keys in the backup.
"$dst/bin/restic" ls latest --json > "$dst/snapshot-members.private"
if grep -qF "$chain/clients/" "$dst/snapshot-members.private"; then exit 1; fi
python3 "$source/scripts/r98-restic-scope-verify.py" "$dst/snapshot-members.private" "$chain/clients" "$dst/state" "$chain/ca" "$chain/gateway" > "$out/backup-scope.json"
jq -e '.exact_snapshot_roots and .exact_snapshot_members and .client_directory_and_descendants_absent' "$out/backup-scope.json"
cat "$out/backup-scope.json"
for section in ca gateway; do
  (cd "$chain/$section"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$dst/trust-$section-manifest.private"
  (cd "$chain/$section"; find . -printf '%P\t%U\t%G\t%m\t%y\n' | LC_ALL=C sort) > "$dst/trust-$section-metadata.private"
done
"$dst/bin/restic" check --read-data >/dev/null
(cd "$dst/state"; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$dst/state-manifest.private"
(cd "$dst/state"; find . -printf '%P\t%U\t%G\t%m\t%y\n' | LC_ALL=C sort) > "$dst/state-metadata.private"
"$dst/bin/restic" restore latest --target "$dst/recovered" >/dev/null
test ! -e "$dst/recovered$chain/clients"
test ! -L "$dst/recovered$chain/clients"
(cd "$dst/recovered$dst/state"; sha256sum --strict --check "$dst/state-manifest.private") >/dev/null
mv "$dst/state" "$dst/pre-recovery"
chown root:root "$dst/pre-recovery"
chmod 0700 "$dst/pre-recovery"
mv "$dst/recovered$dst/state" "$dst/state"
(cd "$dst/state"; sha256sum --strict --check "$dst/state-manifest.private") >/dev/null
(cd "$dst/state"; find . -printf '%P\t%U\t%G\t%m\t%y\n' | LC_ALL=C sort) > "$dst/restored-metadata.private"
cmp "$dst/state-metadata.private" "$dst/restored-metadata.private"
echo "Restored exact state ownership and permission metadata matched"
mkdir -m 0700 "$dst/pre-trust-recovery"
for section in ca gateway; do
  restored="$dst/recovered$chain/$section"
  (cd "$restored"; sha256sum --strict --check "$dst/trust-$section-manifest.private") >/dev/null
  (cd "$restored"; find . -printf '%P\t%U\t%G\t%m\t%y\n' | LC_ALL=C sort) > "$dst/restored-trust-$section-metadata.private"
  cmp "$dst/trust-$section-metadata.private" "$dst/restored-trust-$section-metadata.private"
  mv "$chain/$section" "$dst/pre-trust-recovery/$section"
  mv "$restored" "$chain/$section"
  (cd "$chain/$section"; sha256sum --strict --check "$dst/trust-$section-manifest.private") >/dev/null
  for account in lysler97project lysler97identity; do deny_open "$account" dir "$dst/pre-trust-recovery"; done
done
"${runner_exec[@]}" test ! -x "$dst/pre-trust-recovery"
echo "Device CA database, CRL and gateway trust state restored byte-for-byte with original metadata; client keys excluded"
unset RESTIC_PASSWORD
cd "$project"
start
start_gateway
verify_project
login owner
login probe
verify_isolation
verify_device_trust_files
stop
cleanup_chain
unset pw write read seed csrf probe_pw probe_seed
printf '%s\n' '{"fresh_install_root":true,"isolated_native_services":2,"gitea_project_create_read_scope_denial":true,"authelia_firstfactor_and_twofactor_required_denial":true,"stopped_database_encrypted_backup_restore_exact_bytes":true,"both_services_restarted_and_state_verified":true,"mfa_secondfactor_proven":true,"mfa_before_after_recovery":true,"logout_and_old_session_denial":true,"distinct_service_uids":true,"reciprocal_actual_state_access_denied_before_after":true,"restored_ownership_permissions_equal":true,"no_new_privileges_and_zero_effective_capabilities":true,"same_group_nonowner_mfa_denied_before_after":true,"forged_identity_headers_denied":true,"all_capability_sets_empty":true,"binary_parent_not_writable":true,"backup_state_access_denied":true,"actual_open_denial":true,"actual_directory_creation_denied":true,"all_uid_gid_slots_and_groups_verified":true,"old_recovery_state_root_only":true,"native_device_mfa_opa_business_chain":true,"device_revocation_with_valid_mfa":true,"device_revocation_after_database_recovery":true,"opa_outage_denied_and_recovered":true,"separate_device_internal_ca":true,"device_ca_crl_encrypted_restore":true,"gateway_trust_state_byte_metadata_equal":true,"client_private_keys_excluded_from_backup":true,"exact_snapshot_scope_verified":true,"restored_client_directory_absent":true,"cross_account_device_ca_gateway_key_denial":true,"established_tls_socket_closed_by_controlled_restart":true,"live_session_revocation_verified":false,"formal_owner":false,"production_clearance":false,"distribution_clearance":false}' > "$out/summary.json"
