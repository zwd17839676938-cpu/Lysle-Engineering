#!/usr/bin/env bash
# R98 test only. Reuse the upstream CLI with a single cache across all six phases.
# Source pins and the integration diff are in r98-tuf-opa-live-revocation-origins.json.
set -euo pipefail
umask 077
kit="$1"
cache="$2"
step="$3"
url=http://127.0.0.1:18791
test "$(awk '/^CapEff:/{print $2}' /proc/self/status)" = 0000000000000000
test "$(awk '/^NoNewPrivs:/{print $2}' /proc/self/status)" = 1
ip -json link show | jq -e 'length==1 and .[0].ifname=="lo"' >/dev/null
ip -json route show default | jq -e 'length==0' >/dev/null
test "$(cat "$kit/tested-commit")" = c1e7c7ac9804e76fe0d8d3315fd0f323c983aaa8
printf '%s  %s\n' f3b4a79321fdc73939ff72488e22c01a95bce5234734ea22487b4e1f8279795e "$kit/tuf-client" eb7109fad6a97f1c786c8ea7d0772df35bd746a9b825e306aecd8b8e99f4e53b "$kit/v1/metadata/1.root.json" | sha256sum --strict -c --quiet
cd "$cache"
# Before init, provision the exact fixed root from the independently pinned kit.
case "$step" in
  initial)
    test ! -e tuf_metadata
    cp "$kit/v1/metadata/1.root.json" root.json
    timeout 15 "$kit/tuf-client" init --url "$url/metadata" -f root.json
    expected=1
    ;;
  update) expected=2 ;;
  missing|resume|older|current) expected=3 ;;
  *) exit 2 ;;
esac
cmp "$kit/v1/metadata/1.root.json" tuf_metadata/root.json
# Keep the native process exit separate from the harness result.
rc=0
timeout 15 "$kit/tuf-client" get --url "$url/metadata" -t "$url/targets" file1.txt > "$step.native" 2>&1 || rc=$?
cat "$step.native"
printf 'get_exit=%s\n' "$rc"
case "$step" in
  missing)
    test "$rc" = 1
    grep -Fq 'failed to download target file file1.txt' "$step.native"
    grep -Fq '404' "$step.native"
    ;;
  older)
    test "$rc" = 1
    grep -Fq 'new timestamp version 2 must be >= 3' "$step.native"
    ;;
  *) test "$rc" = 0 ;;
esac
cmp "$kit/v1/metadata/1.root.json" tuf_metadata/root.json
for role in timestamp snapshot targets; do
  jq -e --argjson v "$expected" '.signed.version==$v' "tuf_metadata/$role.json" >/dev/null
  name="$expected.$role.json"
  if test "$role" = timestamp; then name=timestamp.json; fi
  cmp "$kit/v$expected/metadata/$name" "tuf_metadata/$role.json"
done
digest="$(jq -er '.signed.targets["file1.txt"].hashes.sha256' tuf_metadata/targets.json)"
test "$digest" = "$(awk -v v="$expected" '$1==v{print $2}' "$kit/signed-targets.tsv")"
actual="$(sha256sum tuf_download/file1.txt | cut -d' ' -f1)"
printf 'metadata_version=%s\nsigned_sha256=%s\ncached_sha256=%s\n' "$expected" "$digest" "$actual"
if test "$step" = missing; then
  # A current timestamp alone does not show that the target was delivered.
  test "$actual" = a66fbb58296abea77dd46d9f8816ae9a19293504d55dbf7ed3f873b0495a53c2
  test "$actual" != "$digest"
  cmp "$kit/v2/targets/$actual.file1.txt" tuf_download/file1.txt
else
  test "$actual" = "$digest"
  cmp "$kit/v$expected/targets/$digest.file1.txt" tuf_download/file1.txt
fi
