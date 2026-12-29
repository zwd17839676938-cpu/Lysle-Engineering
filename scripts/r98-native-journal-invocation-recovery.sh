#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-2.1-or-later
# Adapt systemd-stable v255.4 test/units/testsuite-04.{journal-remote,fss}.sh
# with the repository reciprocal receiver and independent verifier (ef0ac8f).
set -Eeuo pipefail
trap 'printf "Native audit fixture refused at %s line %s (exit %s)\\n" "${0##*/}" "$LINENO" "$?" >&2' ERR
umask 077

test "$EUID" = 0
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

# Private mount used only while journalctl provisions disposable FSS state.
# The service manager will later bind the same directory into the collector.
if [[ ${1:-} == --prepare ]]; then
    home=$2
    scope=$3
    verifier=$4
    collector="r98collector-$scope"
    sender="r98sender-$scope"
    collector_uid=$(id -u "$collector")
    collector_gid=$(id -g "$collector")
    sender_uid=$(id -u "$sender")
    sender_gid=$(id -g "$sender")
    verifier_gid=$(id -g "r98verifier-$scope")
    verification_home="$verifier"
    as_collector=(setpriv --reuid "$collector_uid" --regid "$collector_gid" --clear-groups --no-new-privs --bounding-set=-all)
    as_sender=(setpriv --reuid "$sender_uid" --regid "$sender_gid" --clear-groups --no-new-privs --bounding-set=-all)
    mount --bind "$home/state" /var/log/journal
    test "$(stat -c '%d:%i' /var/log/journal)" = "$(stat -c '%d:%i' "$home/state")"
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

    exit 0
fi

output=$1
self=$(realpath "$0")
original=$(realpath scripts/r98-native-journal-reciprocal-receivers.sh)
starter=$(realpath integrations/security/r98-journal-test/start-receiver.sh)
root=$(mktemp -d /run/r98-journal-lab.XXXXXXXX)
unit_of() { printf 'r98-journal-%s-%s.service' "${root##*.}" "$1"; }
cleanup() {
    local scope unit
    for scope in a b; do
        unit=$(unit_of "$scope")
        if systemctl is-active --quiet "$unit"; then
            systemctl stop "$unit"
        fi
    done
    rm -rf "$root"
}
trap cleanup EXIT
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

printf 'scope\tgeneration\tinput\tclient_exit\thttp\n' > "$output/transport.tsv"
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
    install -d -m 0700 -o "$collector" -g "$collector" "$home/output"
    install -d -m 0755 "$home/trust"
    install -m 0400 -o "$collector" -g "$collector" "$pki/server-$scope.key" "$home/collector/server.key"
    install -m 0444 "$pki/server-$scope.crt" "$home/collector/server.crt"
    install -m 0444 "$pki/client-$scope.crt" "$home/trust/allowed-leaf.crt"
    install -m 0444 "$pki/ca.crt" "$pki/client-a.crt" "$pki/client-b.crt" "$home/sender/"
    install -m 0400 -o "$sender" -g "$sender" "$pki/client-a.key" "$pki/client-b.key" "$home/sender/"
done
test "$(id -u r98collector-a)" != "$(id -u r98collector-b)"

machine=$(cat /etc/machine-id)
declare -A pid invocation boot
for scope in a b; do
    home="$root/$scope"
    unshare --net --mount --propagation private -- bash "$self" --prepare "$home" "$scope" "$root/verifier-$scope"
    stat -c '%d:%i' "$home/state/$machine/fss" > "$output/$scope.state-inode"
    boot[$scope]=$(systemd-id128 new)
    bash "$starter" "$root" "$scope"
done
require_difference "$output/a.state-inode" "$output/b.state-inode"

inspect_receiver() {
    local scope=$1 generation=$2 unit home process id output_file other
    home="$root/$scope"
    unit=$(unit_of "$scope")
    systemctl is-active --quiet "$unit"
    process=$(systemctl show -P MainPID "$unit")
    id=$(systemctl show -P InvocationID "$unit")
    [[ "$process" =~ ^[1-9][0-9]+$ && "$id" =~ ^[[:xdigit:]]{32}$ ]]
    if test "$generation" = 2; then
        test "$id" != "${invocation[$scope,1]}"
    fi
    pid[$scope]=$process
    invocation[$scope,$generation]=$id
    output_file="$home/output/remote-$id.journal"
    for _ in $(seq 1 80); do
        if test -s "$output_file" && nsenter -t "$process" -n -- ss -ltn | grep -q ':19532 '; then break; fi
        sleep .1
    done
    test -s "$output_file"
    test ! -L "$output_file"
    test "$(stat -c '%u' "$output_file")" = "$(id -u "r98collector-$scope")"
    nsenter -t "$process" -n -- ss -ltn | grep ':19532 ' > "$output/$scope.$generation.listener"
    nsenter -t "$process" -n -- ip -json link show | jq -e 'length==1 and .[0].ifname=="lo"'
    nsenter -t "$process" -n -- ip -json route show default | jq -e 'length==0'
    nsenter -t "$process" -m -- stat -c '%d:%i' "/var/log/journal/$machine/fss" | cmp - "$output/$scope.state-inode"
    readlink "/proc/$process/ns/net" > "$output/$scope.$generation.netns"
    readlink "/proc/$process/ns/mnt" > "$output/$scope.$generation.mntns"
    awk '/^(Cap(Inh|Prm|Eff|Bnd|Amb)|NoNewPrivs|Uid|Gid):/{print}' "/proc/$process/status" > "$output/$scope.$generation.status"
    awk -v uid="$(id -u "r98collector-$scope")" '
        /^Uid:/ && $2==uid && $3==uid {u=1}
        /^Cap/ && $2 ~ /^0+$/ {caps++}
        /^NoNewPrivs:/ && $2==1 {n=1}
        END{exit !(n && u && caps==5)}' "$output/$scope.$generation.status"
    test "$(stat -c '%d:%i' "$home/state/$machine/fss")" = "$(cat "$output/$scope.state-inode")"
    cp "$home/state/$machine/fss" "$home/state-before-$generation"
    printf '%s\t%s\t%s\n' "$scope" "$generation" "$id" >> "$output/invocations.tsv"
}

send_event() {
    local scope=$1 generation=$2 label=$3 other=$4
    local home="$root/$scope" sender="r98sender-$scope" target="client-$scope" rc=0
    if test "$label" = opposite; then target="client-$other"; fi
    printf '__REALTIME_TIMESTAMP=%s\n__MONOTONIC_TIMESTAMP=%s\n_BOOT_ID=%s\n_HOSTNAME=shared-fixture-name\nMESSAGE=R98 invocation %s %s %s\nSYSLOG_IDENTIFIER=r98-invocation-receiver\n\n' \
        "$(date +%s%6N)" "$(cut -d. -f1 /proc/uptime)000000" "${boot[$scope]}" "$scope" "$generation" "$label" > "$home/sender/event.export"
    chmod 0444 "$home/sender/event.export"
    nsenter -t "${pid[$scope]}" -n -- \
        setpriv --reuid "$(id -u "$sender")" --regid "$(id -g "$sender")" --clear-groups --no-new-privs --bounding-set=-all \
        /usr/bin/curl --noproxy '*' --resolve localhost:19532:127.0.0.1 \
        --connect-timeout 4 --max-time 10 --silent --show-error --fail-with-body \
        --cacert "$home/sender/ca.crt" --key "$home/sender/$target.key" \
        --cert "$home/sender/$target.crt" --header 'Content-Type: application/vnd.fdo.journal' \
        --data-binary "@$home/sender/event.export" --output "$home/sender/http-body" \
        --write-out '%{http_code}\n' https://localhost:19532/upload > "$home/http-status" 2> "$home/curl.log" || rc=$?
    printf '%s\t%s\t%s\t%s\t%s\n' "$scope" "$generation" "$label" "$rc" "$(cat "$home/http-status")" >> "$output/transport.tsv"
    if test "$label" = opposite; then
        test "$rc" = 22
        grep -Fx 401 "$home/http-status"
    else
        test "$rc" = 0
        grep -Fx 202 "$home/http-status"
    fi
    test "$(systemctl show -P MainPID "$(unit_of "$scope")")" = "${pid[$scope]}"
}

for generation in 1 2; do
    for scope in a b; do
        inspect_receiver "$scope" "$generation"
    done
    require_difference "$output/a.$generation.netns" "$output/b.$generation.netns"
    require_difference "$output/a.$generation.mntns" "$output/b.$generation.mntns"
    for label in first opposite later; do
        if test "$label" = later; then sleep 5; fi
        send_event a "$generation" "$label" b
        send_event b "$generation" "$label" a
    done
    for scope in a b; do
        home="$root/$scope"
        require_difference "$home/state-before-$generation" "$home/state/$machine/fss"
        sha256sum --strict -c "$home/leaf-checksum" >/dev/null
        unit=$(unit_of "$scope")
        if test "$generation" = 1; then
            systemctl restart "$unit"
        else
            systemctl stop "$unit"
        fi
        file="$home/output/remote-${invocation[$scope,$generation]}.journal"
        test -f "$file"
        test ! -L "$file"
        test "$(grep -Fc "Opened output file $file" "$home/native.log")" = 1
        test "$(grep -Fc "Closing journal file $file." "$home/native.log")" = 1
        archive="$root/verifier-$scope/own-$generation.journal"
        install -o root -g "r98verifier-$scope" -m 0440 "$file" "$archive"
        cmp "$file" "$archive"
        sha256sum "$archive" > "$home/retained-$generation.sha256"
    done
done
test "$(cut -f3 "$output/invocations.tsv" | sort -u | wc -l)" = 4

for pair in 'a b' 'b a'; do
    read -r scope other <<< "$pair"
    home="$root/$scope"
    test "$(find "$home/output" -type f | wc -l)" = 2
    test "$(grep -Fc 'Added RemoteSource as connection metadata' "$home/native.log")" = 4
    test "$(grep -Fc 'Cleaning up connection metadata' "$home/native.log")" = 4
    test "$(grep -Fc 'Finishing after writing 2 entries' "$home/native.log")" = 2
    grep -E 'Opened output file |Closing journal file |Added RemoteSource as connection metadata|Cleaning up connection metadata|Finishing after writing ' "$home/native.log" |
        sed -E 's@/run/[^ ]*/output/@@g; s/0x[a-f0-9]+/<address>/g' > "$output/$scope.writer-lifetime.log"
    verifier="r98verifier-$scope"
    uid=$(id -u "$verifier")
    gid=$(id -g "$verifier")
    verification_home="$root/verifier-$scope"
    anchor="$verification_home/anchor"
    test "$(stat -c '%u:%g:%a' "$anchor")" = "0:$gid:440"
    as_verifier=(setpriv --reuid "$uid" --regid "$gid" --clear-groups --no-new-privs --bounding-set=-all)
    require_refusal "${as_verifier[@]}" test -r "$home/state/$machine/fss"
    require_refusal "${as_verifier[@]}" test -w "$anchor"
    for generation in 1 2; do
        own="$verification_home/own-$generation.journal"
        opposite="$verification_home/opposite-$generation.journal"
        install -o root -g "$gid" -m 0440 "$root/verifier-$other/own-$generation.journal" "$opposite"
        cmp "$root/verifier-$other/own-$generation.journal" "$opposite"
        sha256sum --strict -c "$home/retained-$generation.sha256" >/dev/null
        cmp "$own" "$home/output/remote-${invocation[$scope,$generation]}.journal"
        require_refusal "${as_verifier[@]}" test -w "$own"
        for actor in "r98collector-$scope" "r98sender-$scope" "r98verifier-$other" "r98collector-$other"; do
            as_actor=(setpriv --reuid "$(id -u "$actor")" --regid "$(id -g "$actor")" --clear-groups --no-new-privs --bounding-set=-all)
            require_refusal "${as_actor[@]}" cat "$anchor" >/dev/null 2>&1
            require_refusal "${as_actor[@]}" sh -c ': >> "$1"' sh "$own" 2>/dev/null
            printf '%s\t%s\t%s\tanchor-read-denied\tsnapshot-write-denied\n' "$scope" "$generation" "$actor" >> "$output/permission-checks.tsv"
        done
        as_other=(setpriv --reuid "$(id -u "r98collector-$other")" --regid "$(id -g "r98collector-$other")" --clear-groups --no-new-privs --bounding-set=-all)
        require_refusal "${as_other[@]}" test -r "$home/state/$machine/fss"
        require_refusal "${as_other[@]}" test -w "$home/state/$machine/fss"
        for label in own opposite; do
            rc=0
            log="$verification_home/$label-$generation.verify.log"
            timeout -k 5 20 unshare --net --mount --propagation private --pid --fork --mount-proc --kill-child -- \
                "${as_verifier[@]}" bash -s -- --verify-snapshot "$anchor" "$verification_home/$label-$generation.journal" \
                < "$original" > "$log" 2>&1 || rc=$?
            printf '%s\t%s\t%s\t%s\t%s\n' "$scope" "$generation" "$label" "$uid" "$rc" >> "$output/verifier.tsv"
            if test "$label" = own; then
                test "$rc" = 0
                grep -Fq 'PASS:' "$log"
            else
                test "$rc" = 1
                grep -Fq 'FAIL:' "$log"
            fi
        done
        journalctl --file="$own" --header | grep -E '^Compatible flags:|^Tag objects:' > "$output/$scope.$generation.header"
        grep -w SEALED "$output/$scope.$generation.header"
        awk '/^Tag objects:/ {n=$3} END {exit !(n>0)}' "$output/$scope.$generation.header"
        journalctl --file="$own" --no-pager -o json |
            jq -sc 'map({message:.MESSAGE,host:._HOSTNAME,program:.SYSLOG_IDENTIFIER})|sort_by(.message)' > "$output/$scope.$generation.events.json"
        jq -e --arg scope "$scope" --arg n "$generation" '
            (map(.message)==["R98 invocation "+$scope+" "+$n+" first", "R98 invocation "+$scope+" "+$n+" later"])
            and all(.[]; .host=="shared-fixture-name" and .program=="r98-invocation-receiver")' "$output/$scope.$generation.events.json"
        printf '%s\t%s\t%s\t%s\t%s\n' "$scope" "$generation" "${invocation[$scope,$generation]}" \
            "$(cut -d= -f2 "$output/client-$scope.fingerprint")" "$(sha256sum "$own" | cut -d' ' -f1)" >> "$output/verified-segments.tsv"
    done
done
