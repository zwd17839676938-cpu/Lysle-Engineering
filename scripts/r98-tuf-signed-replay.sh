#!/usr/bin/env bash
# Local independent replay on a non-root Linux host. Exact verified kit only.
# The isolated UID is mapped to the calling user. No host privilege is used.
set -euo pipefail
umask 077
test "$(id -u)" != 0
kit="$(realpath "$1")"
dir="$(realpath -m "$2")"
client="$(realpath "$(dirname "$0")/r98-tuf-signed-recovery.sh")"
mkdir -m 0700 "$dir" "$dir/cache" "$dir/web" "$dir/observations"
(cd "$kit"; sha256sum --strict -c --quiet SHA256SUMS)
unshare --user --map-root-user --net --mount --propagation private -- /bin/bash -s -- "$kit" "$dir" "$client" <<'NS'
set -euo pipefail
ip link set lo up
exec setpriv --no-new-privs --bounding-set=-all env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME="$2" /bin/bash -s -- "$@" <<'REPLAY'
set -euo pipefail
kit="$1";dir="$2";client="$3"
cd "$dir"
out="$dir/observations"
ip -json link show | jq -e 'length==1 and .[0].ifname=="lo"' > "$out/loopback-only"
ip -json route show default | jq -e 'length==0' > "$out/no-default-route"
grep -E '^(CapEff|NoNewPrivs):' /proc/self/status > "$out/privileges.txt"
python3 -V > "$out/runtime.txt"
unshare --version >> "$out/runtime.txt"
bash --version | head -1 >> "$out/runtime.txt"
sha256sum "$client" "$kit/tuf-client" > "$out/commands.sha256"
cp -a "$kit/v1/." web/
python3 -IB -m http.server 18791 --bind 127.0.0.1 --directory "$dir/web" > "$out/origin.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true' EXIT
for _ in $(seq 1 50); do
  kill -0 "$server"
  if ss -ltn | grep -Fq '127.0.0.1:18791'; then break; fi
  sleep 0.1
done
curl -fsS --noproxy '*' --max-time 3 http://127.0.0.1:18791/metadata/1.root.json | cmp "$kit/v1/metadata/1.root.json" -
for step in initial update missing resume older current; do
  case "$step" in
    initial) ;;
    update) cp -a "$kit/v2/." web/ ;;
    missing) cp -a "$kit/v3/metadata/." web/metadata/ ;;
    resume) cp -a "$kit/v3/targets/." web/targets/ ;;
    older) cp "$kit/v2/metadata/timestamp.json" web/metadata/ ;;
    current) cp "$kit/v3/metadata/timestamp.json" web/metadata/ ;;
  esac
  kill -0 "$server"
  bash "$client" "$kit" "$dir/cache" "$step" > "$out/$step.log" 2>&1
  (cd cache; sha256sum tuf_metadata/{root,timestamp,snapshot,targets}.json tuf_download/file1.txt) > "$out/$step.sha256"
done
cmp "$out/resume.sha256" "$out/older.sha256"
cmp "$out/resume.sha256" "$out/current.sha256"
cmp <(head -4 "$out/missing.sha256") <(head -4 "$out/resume.sha256")
hash="$(awk '$1==3{print $2}' "$kit/signed-targets.tsv")"
for status in 404 200; do
  grep -F "GET /targets/$hash.file1.txt HTTP/1.1\" $status" "$out/origin.log"
done
REPLAY
NS
