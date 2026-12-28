#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-2.1-or-later
# Adapt systemd-stable v255.4 test/units/testsuite-04.{journal-remote,fss}.sh
# and the repository's exact-leaf fixed-output fixture (db20a4f).
set -euo pipefail
umask 077

stage=/opt/r98-journal-joint-runtime

require_refusal() {
    if "$@"; then
        printf 'An expected refusal did not occur: %s\n' "$1" >&2
        return 1
    fi
}

require_difference() {
    local rc=0
    cmp -s "$1" "$2" || rc=$?
    test "$rc" = 1
}

verify_snapshot() {
    local anchor=$1 snapshot=$2 key
    IFS= read -r key < "$anchor"
    [[ "$key" =~ ^([a-f0-9]{6}-){3}[a-f0-9]{6}/[a-f0-9]+-[a-f0-9]+$ ]]
    exec env SYSTEMD_LOG_TARGET=console SYSTEMD_LOG_LEVEL=info SYSTEMD_LOG_COLOR=0 SYSTEMD_COLORS=0 \
        journalctl --no-pager --file="$snapshot" --verify --verify-key="$key"
}

run_receiver() {
    local output=$1 scope=$2 home=$3 collector=$4 sender=$5 good=$6 other=$7
    local verification_home=$8 verifier_gid=$9
    local pid= rc key machine state label target boot
    local collector_uid sender_uid collector_gid sender_gid
    cleanup_receiver() {
        if test -n "$pid"; then
            kill "$pid" 2>/dev/null || true
            wait "$pid" 2>/dev/null || true
        fi
    }
    trap cleanup_receiver EXIT
    collector_uid=$(id -u "$collector")
    collector_gid=$(id -g "$collector")
    sender_uid=$(id -u "$sender")
    sender_gid=$(id -g "$sender")
    local -a as_collector=(setpriv --reuid "$collector_uid" --regid "$collector_gid" --clear-groups --no-new-privs --bounding-set=-all)
    local -a as_sender=(setpriv --reuid "$sender_uid" --regid "$sender_gid" --clear-groups --no-new-privs --bounding-set=-all)
    local -a runtime=(env LD_LIBRARY_PATH="$stage" SYSTEMD_LOG_TARGET=console SYSTEMD_LOG_COLOR=0 SYSTEMD_PAGER=cat)
    local journal="$home/collector/received.journal"

    ip link set lo up
    ip -json link show | jq -e 'length == 1 and .[0].ifname == "lo"'
    ip -json route show default | jq -e 'length == 0'
    readlink /proc/self/ns/net > "$output/$scope.netns"
    readlink /proc/self/ns/mnt > "$output/$scope.mntns"
    stat -c '%d:%i' "$home/state" > "$output/$scope.state-inode"
    mount --bind "$home/state" /var/log/journal
    test "$(stat -c '%d:%i' /var/log/journal)" = "$(cat "$output/$scope.state-inode")"
    machine=$(cat /etc/machine-id)
    state="/var/log/journal/$machine/fss"
    mkdir -m 0700 "/var/log/journal/$machine"
    test ! -e "$state"
    journalctl --version | grep -F +GCRYPT
    journalctl --setup-keys --interval=2 > "$home/key-output" 2>&1
    key=$(sed -rn '/([a-f0-9]{6}-){3}[a-f0-9]{6}\/[a-f0-9]+-[a-f0-9]+/p' "$home/key-output")
    [[ "$key" =~ ^([a-f0-9]{6}-){3}[a-f0-9]{6}/[a-f0-9]+-[a-f0-9]+$ ]]
    # Provision the verifier from the trusted setup output before the
    # collector starts and without handing the key file to the collector.
    printf '%s\n' "$key" > "$verification_home/anchor"
    chgrp "$verifier_gid" "$verification_home/anchor"
    chmod 0440 "$verification_home/anchor"
    test -s "$state"
    chmod 0711 /var/log/journal
    chown "$collector_uid:$collector_gid" "/var/log/journal/$machine" "$state"
    chmod 0600 "$state"
    "${as_collector[@]}" test -w "$state"
    require_refusal "${as_collector[@]}" test -r "$home/key-output"
    require_refusal "${as_sender[@]}" test -r "$state"
    require_refusal "${as_sender[@]}" test -w "$state"
    require_refusal "${as_collector[@]}" test -w "$home/trust/allowed-leaf.crt"
    require_refusal "${as_sender[@]}" test -w "$home/trust/allowed-leaf.crt"
    sha256sum "$home/trust/allowed-leaf.crt" > "$home/leaf-checksum"

    cd /
    (exec "${as_collector[@]}" "${runtime[@]}" "$stage/systemd-journal-remote" \
        --listen-https=127.0.0.1:19532 --key="$home/collector/server.key" \
        --cert="$home/collector/server.crt" --trust="$home/trust/allowed-leaf.crt" \
        --split-mode=none --seal=yes --output="$journal") > "$home/receiver.log" 2>&1 &
    pid=$!
    for _ in $(seq 1 50); do
        kill -0 "$pid"
        if ss -ltn | grep -q ':19532 '; then break; fi
        sleep .1
    done
    ss -ltn | grep ':19532 ' > "$output/$scope.listener"
    boot=$(systemd-id128 new)
    for label in local-first opposite local-later; do
        if test "$label" = local-later; then
            cp "$state" "$home/state-before"
            sleep 5
        fi
        target=$good
        if test "$label" = opposite; then target=$other; fi
        printf '__REALTIME_TIMESTAMP=%s\n__MONOTONIC_TIMESTAMP=%s\n_BOOT_ID=%s\nMESSAGE=R98 reciprocal %s %s\nSYSLOG_IDENTIFIER=r98-reciprocal-receiver\n\n' \
            "$(date +%s%6N)" "$(cut -d. -f1 /proc/uptime)000000" "$boot" "$scope" "$label" > "$home/sender/event.export"
        chmod 0444 "$home/sender/event.export"
        rc=0
        "${as_sender[@]}" /usr/bin/curl --noproxy '*' --resolve localhost:19532:127.0.0.1 \
            --connect-timeout 4 --max-time 10 --silent --show-error --fail-with-body \
            --cacert "$home/sender/ca.crt" --key "$home/sender/$target.key" \
            --cert "$home/sender/$target.crt" --header 'Content-Type: application/vnd.fdo.journal' \
            --data-binary "@$home/sender/event.export" --output "$home/sender/http-body" \
            --write-out '%{http_code}\n' https://localhost:19532/upload > "$home/http-status" 2> "$home/curl.log" || rc=$?
        printf '%s\t%s\t%s\t%s\n' "$scope" "$label" "$rc" "$(cat "$home/http-status")" >> "$output/reciprocal-scope-result.tsv"
        if test "$label" = opposite; then
            test "$rc" = 22
            grep -Fx 401 "$home/http-status"
        else
            test "$rc" = 0
            grep -Fx 202 "$home/http-status"
        fi
        kill -0 "$pid"
    done
    kill "$pid"
    rc=0
    wait "$pid" || rc=$?
    pid=
    test "$rc" = 0 || test "$rc" = 143
    sha256sum --strict -c "$home/leaf-checksum" >/dev/null
    require_difference "$home/state-before" "$state"
    journalctl --file="$journal" --header | grep -E '^Compatible flags:|^Tag objects:' > "$output/$scope.header"
    grep -w SEALED "$output/$scope.header"
    awk '/^Tag objects:/ {n=$3} END {exit !(n>0)}' "$output/$scope.header"
    journalctl --file="$journal" --no-pager -o json SYSLOG_IDENTIFIER=r98-reciprocal-receiver |
        jq -sc 'map(.MESSAGE) | sort' > "$output/$scope.events.json"
    jq -e --arg scope "$scope" '. == ["R98 reciprocal " + $scope + " local-first", "R98 reciprocal " + $scope + " local-later"]' "$output/$scope.events.json"
    rc=0
    journalctl --file="$journal" --verify --verify-key="$key" > "$home/native-verify.log" 2>&1 || rc=$?
    printf '%s\t%s\n' "$scope" "$rc" >> "$output/correct-key-exits.tsv"
    test "$rc" = 0
    trap - EXIT
}

case "${1:-}" in
    --receiver) shift; run_receiver "$@"; exit ;;
    --verify-snapshot) shift; verify_snapshot "$@" ;;
esac

output=$1
self=$(realpath "$0")
root=$(mktemp -d /run/r98-reciprocal.XXXXXXXX)
trap 'rm -rf "$root"' EXIT
chmod 0711 "$root"
pki="$root/pki"
mkdir -m 0700 "$pki"
openssl req -x509 -nodes -newkey rsa:2048 -sha256 -days 1 -subj '/CN=R98 synthetic reciprocal CA' \
    -addext 'basicConstraints=critical,CA:TRUE' -keyout "$pki/ca.key" -out "$pki/ca.crt" > "$pki/setup.log" 2>&1
for role in server-a server-b client-a client-b; do
    case "$role" in server-*) subject=localhost ;; client-*) subject='R98 synthetic sender' ;; esac
    openssl req -nodes -newkey rsa:2048 -sha256 -subj "/CN=$subject" \
        -keyout "$pki/$role.key" -out "$pki/$role.csr" >> "$pki/setup.log" 2>&1
    openssl x509 -req -days 1 -in "$pki/$role.csr" -CA "$pki/ca.crt" -CAkey "$pki/ca.key" \
        -CAcreateserial -out "$pki/$role.crt" >> "$pki/setup.log" 2>&1
done
for role in client-a client-b; do
    openssl verify -CAfile "$pki/ca.crt" -purpose sslclient "$pki/$role.crt"
    openssl x509 -in "$pki/$role.crt" -noout -subject -issuer -nameopt RFC2253 > "$output/$role.dn"
    openssl x509 -in "$pki/$role.crt" -noout -fingerprint -sha256 > "$output/$role.fingerprint"
done
cmp "$output/client-a.dn" "$output/client-b.dn"
require_difference "$output/client-a.fingerprint" "$output/client-b.fingerprint"

printf 'receiver\tinput\tclient_exit\thttp\n' > "$output/reciprocal-scope-result.tsv"
for scope in a b; do
    home="$root/$scope"
    collector="r98collector-$scope"
    sender="r98sender-$scope"
    verifier="r98verifier-$scope"
    useradd --system --no-create-home --shell /usr/sbin/nologin "$collector"
    useradd --system --no-create-home --shell /usr/sbin/nologin "$sender"
    useradd --system --no-create-home --shell /usr/sbin/nologin "$verifier"
    install -d -o root -g "$verifier" -m 0750 "$root/verifier-$scope"
    install -d -m 0711 "$home"
    install -d -m 0700 -o "$collector" -g "$collector" "$home/collector"
    install -d -m 0700 -o "$sender" -g "$sender" "$home/sender"
    install -d -m 0700 "$home/state"
    install -d -m 0755 "$home/trust"
    install -m 0400 -o "$collector" -g "$collector" "$pki/server-$scope.key" "$home/collector/server.key"
    install -m 0444 "$pki/server-$scope.crt" "$home/collector/server.crt"
    install -m 0444 "$pki/client-$scope.crt" "$home/trust/allowed-leaf.crt"
    install -m 0444 "$pki/ca.crt" "$pki/client-a.crt" "$pki/client-b.crt" "$home/sender/"
    install -m 0400 -o "$sender" -g "$sender" "$pki/client-a.key" "$pki/client-b.key" "$home/sender/"
done
test "$(id -u r98collector-a)" != "$(id -u r98collector-b)"
for pair in 'a b' 'b a'; do
    read -r scope other <<< "$pair"
    timeout -k 5 90 unshare --net --mount --propagation private -- \
        bash "$self" --receiver "$output" "$scope" "$root/$scope" \
        "r98collector-$scope" "r98sender-$scope" "client-$scope" "client-$other" \
        "$root/verifier-$scope" "$(id -g "r98verifier-$scope")"
done
# Namespaces may be recycled after the first process exits. Each unshare
# command is independently required to succeed; persistent stores must differ.
require_difference "$output/a.state-inode" "$output/b.state-inode"
machine=$(cat /etc/machine-id)
for pair in 'a b' 'b a'; do
    read -r scope other <<< "$pair"
    uid=$(id -u "r98collector-$scope")
    gid=$(id -g "r98collector-$scope")
    cross_state="$root/$other/state/$machine/fss"
    test -s "$cross_state"
    require_refusal setpriv --reuid "$uid" --regid "$gid" --clear-groups --no-new-privs --bounding-set=-all test -r "$cross_state"
    require_refusal setpriv --reuid "$uid" --regid "$gid" --clear-groups --no-new-privs --bounding-set=-all test -w "$cross_state"
    other_key=$(sed -rn '/([a-f0-9]{6}-){3}[a-f0-9]{6}\/[a-f0-9]+-[a-f0-9]+/p' "$root/$other/key-output")
    [[ "$other_key" =~ ^([a-f0-9]{6}-){3}[a-f0-9]{6}/[a-f0-9]+-[a-f0-9]+$ ]]
    rc=0
    journalctl --file="$root/$scope/collector/received.journal" --verify --verify-key="$other_key" \
        > "$root/$scope/cross-key.log" 2>&1 || rc=$?
    printf '%s\t%s\n' "$scope" "$rc" >> "$output/cross-key-exits.tsv"
    test "$rc" = 1
done
printf 'distinct_collectors\t2\nindependent_state_stores\t2\ncross_state_access_denials\t4\n' > "$output/verified-boundaries.tsv"

printf 'scope\tinput\tverifier_uid\texit\n' > "$output/independent-verifier-exits.tsv"
printf 'scope\tactor\trejected_operation\n' > "$output/verifier-permission-denials.tsv"
for pair in 'a b' 'b a'; do
    read -r scope other <<< "$pair"
    verifier="r98verifier-$scope"
    uid=$(id -u "$verifier")
    gid=$(id -g "$verifier")
    verification_home="$root/verifier-$scope"
    anchor="$verification_home/anchor"
    test "$(stat -c '%u:%g:%a' "$anchor")" = "0:$gid:440"
    test "$uid" -ne 0
    test "$(id -u r98collector-a)" -ne "$uid"
    test "$(id -u r98collector-b)" -ne "$uid"
    test "$(id -u "r98verifier-$other")" -ne "$uid"
    for label in own opposite; do
        origin=$scope
        if test "$label" = opposite; then origin=$other; fi
        input="$root/$origin/collector/received.journal"
        snapshot="$verification_home/$label.journal"
        install -o root -g "$gid" -m 0440 "$input" "$snapshot"
        cmp "$input" "$snapshot"
    done
    for actor in "r98collector-$scope" "r98sender-$scope" "r98verifier-$other"; do
        actor_uid=$(id -u "$actor")
        actor_gid=$(id -g "$actor")
        test "$actor_uid" -ne "$uid"
        as_actor=(setpriv --reuid "$actor_uid" --regid "$actor_gid" --clear-groups --no-new-privs --bounding-set=-all)
        require_refusal "${as_actor[@]}" cat "$anchor" >/dev/null 2>&1
        printf '%s\t%s\tanchor-read\n' "$scope" "$actor" >> "$output/verifier-permission-denials.tsv"
        require_refusal "${as_actor[@]}" sh -c ': >> "$1"' sh "$verification_home/own.journal" 2>/dev/null
        printf '%s\t%s\tsnapshot-write\n' "$scope" "$actor" >> "$output/verifier-permission-denials.tsv"
    done
    as_verifier=(setpriv --reuid "$uid" --regid "$gid" --clear-groups --no-new-privs --bounding-set=-all)
    require_refusal "${as_verifier[@]}" sh -c ': >> "$1"' sh "$anchor" 2>/dev/null
    printf '%s\t%s\tanchor-write\n' "$scope" "$verifier" >> "$output/verifier-permission-denials.tsv"
    require_refusal "${as_verifier[@]}" sh -c ': >> "$1"' sh "$verification_home/own.journal" 2>/dev/null
    printf '%s\t%s\tsnapshot-write\n' "$scope" "$verifier" >> "$output/verifier-permission-denials.tsv"
    require_refusal "${as_verifier[@]}" test -r "$root/$scope/state/$machine/fss"
    printf '%s\t%s\tproducer-state-read\n' "$scope" "$verifier" >> "$output/verifier-permission-denials.tsv"
    for label in own opposite; do
        rc=0
        timeout -k 5 20 unshare --net --mount --propagation private --pid --fork --mount-proc --kill-child -- \
            "${as_verifier[@]}" bash -s -- --verify-snapshot "$anchor" "$verification_home/$label.journal" \
            < "$self" > "$verification_home/$label.verify.log" 2>&1 || rc=$?
        printf '%s\t%s\t%s\t%s\n' "$scope" "$label" "$uid" "$rc" >> "$output/independent-verifier-exits.tsv"
        if test "$label" = own; then
            test "$rc" = 0
            marker='PASS:'
        else
            test "$rc" = 1
            marker='FAIL:'
        fi
        if ! grep -Fq "$marker" "$verification_home/$label.verify.log"; then
            printf 'Receiver %s %s snapshot: expected native %s marker after exit %s\n' "$scope" "$label" "$marker" "$rc" >&2
            exit 1
        fi
        printf '%s\t%s\t%s\n' "$scope" "$label" "$marker" >> "$output/independent-verifier-markers.tsv"
    done
    cmp "$root/$scope/collector/received.journal" "$verification_home/own.journal"
done
