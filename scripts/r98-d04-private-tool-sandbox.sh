#!/bin/bash
# D04 readback exercise. See r98-d04-private-tool-sandbox-origins.json.
# The outer unshare creates a network namespace with lo DOWN. Retain only
# that isolated network in bubblewrap, which would otherwise bring lo up.
set -euo pipefail
umask 077
root=$(realpath "$1")
result="$2"
test ! -e "$result" && test ! -L "$result"
test "$(id -u)" != 0
mkdir -m700 "$result"
result=$(realpath "$result")
mkdir -m700 "$result/work"
py=$(dirname "$(dirname "$(readlink -f "$(command -v python3)")")")
mounts=()
for p in scripts/r98-d01-private-volume-stage.py scripts/r98-d04-private-stage.py \
  scripts/r98-d04-offline-tool-{store,replay}.py manifests/r98-d04-offline-tool-volumes.json \
  manifests/r98-d04-offline-tools/{stable,security}/{packages,sources}.tsv; do
    mounts+=(--ro-bind "$p" "/$p")
done
parent=$(readlink /proc/self/ns/net)
echo "$parent" > "$result/host.net"
rc=0
timeout --kill-after=4s 180s prlimit --as=1610612736 --cpu=110 --nofile=128 --core=0 -- \
 unshare --map-current-user --net -- \
 bwrap --clearenv --die-with-parent --new-session --unshare-all --share-net --cap-drop ALL \
 --setenv PARENT_NET "$parent" --setenv PATH /python/bin:/usr/sbin:/usr/bin:/bin --setenv HOME /tmp \
 --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
 --dev /dev --proc /proc --tmpfs /tmp --ro-bind "$py" /python "${mounts[@]}" \
 --ro-bind "$root/readbacks" /received --ro-bind "$root/packages" /stable \
 --ro-bind "$root/security/packages" /security --bind "$result/work" /result --chdir /result \
 -- /bin/bash -euc '
    readlink /proc/self/ns/net
    test "$(readlink /proc/self/ns/net)" != "$PARENT_NET"
    id
    ip -o link show
    grep -E "^(Cap|NoNewPrivs:)" /proc/self/status
    test "$(id -u)" -ne 0
    test "$(id -G | wc -w)" -eq 1
    test "$(ip -o link show | wc -l)" = 1
    ip -o link show | grep -q "^1: lo: .*state DOWN"
    test "$(grep -Ec "^Cap(Inh|Prm|Eff|Bnd|Amb):[[:space:]]+0+$" /proc/self/status)" = 5
    grep -Eq "^NoNewPrivs:[[:space:]]+1$" /proc/self/status
    for path in /stable /security /received /python; do test ! -w "$path"; done
    exec python3 -IB /scripts/r98-d04-offline-tool-replay.py /result /stable /security /received/*.zip
 ' > "$result/replay.log" 2>&1 || rc=$?
echo "$rc" > "$result/replay.exit"
if test "$rc" != 0; then exit "$rc"; fi
test "$(head -n1 "$result/replay.log")" != "$(cat "$result/host.net")"
