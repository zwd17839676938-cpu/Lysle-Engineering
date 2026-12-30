#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-2.1-or-later
# Reuse the R98 LAN QEMU fixture, exact leaf HTTPS recipe and native
# journalctl FSS controls. No network adapter on provision or verify.
set -euo pipefail
umask 077
export LC_ALL=C
test "$(id -u)" -ne 0
staging=$(realpath "$1")
out=$(realpath "$2")
deb=$(realpath "$staging/runtime")
ubu=$(realpath "$staging/ubuntu")
joint=$(realpath "$staging/joint")
profile=$(realpath integrations/security/r98-audit-event-transfer)
original=$(realpath integrations/security/r98-audit-guest)
kernel=6.12.117+deb13-cloud-amd64
lib="$deb/usr/lib/x86_64-linux-gnu"
loader="$lib/ld-linux-x86-64.so.2"
work=$(mktemp -d /tmp/r98-event.XXXXXXXX)
pids=()
cleanup() {
    for p in "${pids[@]}"; do
        if kill -0 "$p" 2>/dev/null; then kill "$p" 2>/dev/null || true; fi
    done
    wait || true
    case "$work" in /tmp/r98-event.????????) rm -rf -- "$work" ;; esac
}
trap cleanup EXIT
cd "$work"
mkdir upstream
for subject in openssl-3.5.9 systemd-stable-255.4 systemd-257.13; do
    case "$subject" in
        openssl*) tarball="$staging/input/openssl_3.5.9.orig.tar.gz" ;;
        systemd-stable*) tarball="$staging/retained/17956447493/source-originals/systemd_255.4.orig.tar.gz" ;;
        systemd-257*) tarball="$staging/input/systemd_257.13.orig.tar.gz" ;;
    esac
    awk -v prefix="$subject/" 'index($2,prefix)==1 {print $2}' "$profile/upstream.sha256" > wanted
    test -s wanted
    tar -xf "$tarball" --no-same-owner --no-same-permissions -C upstream \
        --no-recursion --verbatim-files-from --files-from=wanted
done
(cd upstream; sha256sum --strict -c "$profile/upstream.sha256") > "$out/extra-source-checks.txt"
test "$(wc -l < "$out/extra-source-checks.txt")" = 31
native() {
    "$loader" --inhibit-cache --library-path "$lib" "$deb/usr/bin/$1" "${@:2}"
}
export OPENSSL_CONF="$deb/etc/ssl/openssl.cnf"
native qemu-system-x86_64 --version > "$out/qemu-version.txt"
native openssl version > "$out/openssl-version.txt"
grep -F 'version 10.0.13' "$out/qemu-version.txt"
grep -F 'OpenSSL 3.5.9' "$out/openssl-version.txt"
native openssl req -x509 -nodes -newkey rsa:2048 -sha256 -days 1 -subj '/CN=R98 virtual CA' \
    -addext 'basicConstraints=critical,CA:TRUE' -keyout ca.key -out ca.crt > setup.log 2>&1
for label in server first other; do
    if test "$label" = server; then
        name=192.0.2.2
        printf 'subjectAltName=IP:192.0.2.2\nextendedKeyUsage=serverAuth\n' > ext
    else
        name='R98 synthetic sender'
        printf 'extendedKeyUsage=clientAuth\n' > ext
    fi
    native openssl req -nodes -newkey rsa:2048 -sha256 -subj "/CN=$name" \
        -keyout "$label.key" -out "$label.csr" >> setup.log 2>&1
    native openssl x509 -req -days 1 -in "$label.csr" -CA ca.crt -CAkey ca.key \
        -extfile ext -CAcreateserial -out "$label.crt" >> setup.log 2>&1
done
native openssl verify -CAfile ca.crt -purpose sslserver -verify_ip 192.0.2.2 server.crt
for label in first other; do
    native openssl verify -CAfile ca.crt -purpose sslclient "$label.crt"
    native openssl x509 -in "$label.crt" -noout -subject -issuer -nameopt RFC2253 > "$out/$label.dn"
    native openssl x509 -in "$label.crt" -noout -fingerprint -sha256 > "$out/$label.fingerprint"
done
cmp "$out/first.dn" "$out/other.dn"
rc=0
cmp -s "$out/first.fingerprint" "$out/other.fingerprint" || rc=$?
test "$rc" = 1

# Event identities have their own issuer, purpose and key material. No
# verification input is obtained from the TLS session or the journal payload.
native openssl req -x509 -nodes -newkey rsa:2048 -sha256 -days 1 -subj '/CN=R98 synthetic event issuer' \
    -addext 'basicConstraints=critical,CA:TRUE' -keyout issuer.key -out issuer.crt >> setup.log 2>&1
printf 'basicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=emailProtection\n' > ext
for label in permitted alternate; do
    native openssl req -nodes -newkey rsa:2048 -sha256 -subj '/CN=R98 synthetic event signer' \
        -keyout "$label.key" -out "$label.csr" >> setup.log 2>&1
    native openssl x509 -req -days 1 -in "$label.csr" -CA issuer.crt -CAkey issuer.key \
        -extfile ext -CAcreateserial -out "$label.crt" >> setup.log 2>&1
    native openssl verify -CAfile issuer.crt -no-CApath -no-CAstore -purpose smimesign "$label.crt"
    native openssl x509 -in "$label.crt" -noout -subject -issuer -nameopt RFC2253 > "$out/$label.dn"
    native openssl x509 -in "$label.crt" -noout -fingerprint -sha256 > "$out/$label.fingerprint"
done
cmp "$out/permitted.dn" "$out/alternate.dn"
test "$(sort -u "$out"/*.fingerprint | wc -l)" = 4
test "$(sort -u "$out"/*.dn | wc -l)" = 4

# Stage the loader and complete resolved dependencies of a single executable.
# Never fall back to a host library when an input is missing.
include_executable() {
    local root=$1 program=$2 destination=$3 extras=$4 target=${5:-usr/lib} base soname arrow path rest
    base="$root/usr/lib/x86_64-linux-gnu"
    install -Dm755 "$program" "$image/$destination"
    if [[ "$target" == debian ]]; then
        install -Dm755 "$base/ld-linux-x86-64.so.2" "$image/debian/ld-linux-x86-64.so.2"
    else
        install -Dm755 "$base/ld-linux-x86-64.so.2" "$image/lib64/ld-linux-x86-64.so.2"
    fi
    "$base/ld-linux-x86-64.so.2" --inhibit-cache --library-path "$extras:$base" --list "$program" > deps.list
    while read -r soname arrow path rest; do
        if [[ "$arrow" == "=>" && "$soname" != /lib64/ld-linux-x86-64.so.2 ]]; then
            [[ "$soname" != */* ]]
            [[ "$path" == "$base/"* || "$path" == "$extras/"* ]]
            install -Dm755 "$path" "$image/$target/$soname"
        fi
    done < deps.list
}
for image in provision receiver sender verify reference; do
    mkdir -p "$image"/{bin,dev,etc,modules,proc,run,sys,tmp,usr/bin,usr/lib,lib64,opt,var}
    chmod 755 "$image" "$image"/{bin,dev,etc,proc,run,sys,usr,usr/bin,usr/lib,lib64,opt}
    ln -s usr/lib "$image/lib"
    install -m755 "$deb/usr/bin/busybox" "$image/bin/busybox"
    ln -s busybox "$image/bin/sh"
    install -m755 "$profile/init" "$image/init"
    echo "$image" > "$image/role"
    printf '%s\n' 'root:*:0:0:root:/root:/bin/sh' 'worker:*:1000:1000:synthetic:/:/bin/sh' > "$image/etc/passwd"
    printf '%s\n' 'root:x:0:' 'worker:x:1000:' > "$image/etc/group"
    printf '%s\n' 'passwd: files' 'group: files' 'hosts: files' > "$image/etc/nsswitch.conf"
    printf '127.0.0.1 localhost\n' > "$image/etc/hosts"
    chmod 644 "$image/etc/"*
    if test "$image" != provision; then
        actor=$image
        if [[ "$image" == reference ]]; then actor=verify; fi
        if [[ "$image" == receiver ]]; then
            install -m755 "$original/receiver" "$image/actor"
        else
            install -m755 "$profile/$actor" "$image/actor"
        fi
    fi
    drivers=(virtio-rng)
    if test "$image" != sender; then drivers+=(virtio_blk); fi
    if [[ "$image" = receiver || "$image" = sender ]]; then
        drivers+=(failover net_failover virtio_net)
    fi
    for driver in "${drivers[@]}"; do
        file=$(find "$deb/usr/lib/modules/$kernel/kernel" -name "$driver.ko.xz")
        xz -dc "$file" > "$image/modules/$driver.ko"
    done
    case "$image" in
        provision|verify)
            include_executable "$deb" "$deb/usr/bin/journalctl" usr/bin/journalctl "$lib/systemd"
            # libgcrypt is dynamically loaded by the independent Debian verifier.
            for soname in libgcrypt.so.20 libgpg-error.so.0 liblz4.so.1 liblzma.so.5; do
                install -m755 "$lib/$soname" "$image/usr/lib/$soname"
            done
            ;;
        reference)
            include_executable "$ubu" "$ubu/usr/bin/journalctl" usr/bin/journalctl "$ubu/usr/lib/x86_64-linux-gnu/systemd"
            ;;
        receiver) include_executable "$ubu" "$joint/systemd-journal-remote" opt/systemd-journal-remote "$joint" ;;
        sender) include_executable "$ubu" "$ubu/usr/bin/curl" opt/curl "$ubu/usr/lib/x86_64-linux-gnu" ;;
    esac
    if [[ "$image" == sender || "$image" == verify || "$image" == reference ]]; then
        mkdir -m 755 "$image/debian"
        install -m644 "$OPENSSL_CONF" "$image/etc/openssl.cnf"
        include_executable "$deb" "$deb/usr/bin/openssl" debian/openssl "$lib" debian
    fi
    (cd "$image" && find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$out/$image-files.sha256"
    case "$image" in
        sender)
            mkdir -m700 sender/signing
            install -m600 permitted.key alternate.key sender/signing/
            install -m444 permitted.crt alternate.crt sender/signing/ ;;
        verify|reference)
            mkdir -m755 "$image/trust"
            install -m444 issuer.crt permitted.crt alternate.crt "$image/trust/" ;;
    esac
    if [[ "$image" = sender || "$image" = receiver ]]; then
        mkdir -p "$image/tls/private"
        chmod 755 "$image/tls"
        if [[ "$image" = receiver ]]; then
            install -m600 server.key receiver/tls/private/
            install -m444 server.crt receiver/tls/
            install -m444 first.crt receiver/tls/allowed.crt
        else
            install -m600 first.key other.key sender/tls/private/
            install -m444 ca.crt first.crt other.crt sender/tls/
        fi
    fi
    (cd "$image"; find . -print0 | sort -z | native cpio --null -o --format=newc --owner=0:0 --quiet | gzip -1) > "$image.img"
done
for volume in state anchors journal; do truncate -s 32M "$volume.raw"; done

# Each offline role has only its two explicitly assigned block devices.
launch() {
    local role=$1 seconds=$2
    shift 2
    timeout -k 6s "$seconds" "$loader" --inhibit-cache --library-path "$lib" "$deb/usr/bin/qemu-system-x86_64" \
        -accel tcg,thread=single -machine pc -cpu max -smp 1 -m 448M \
        -nodefaults -no-user-config -display none -monitor none -no-reboot \
        -sandbox on,obsolete=deny,elevateprivileges=deny,spawn=deny,resourcecontrol=deny \
        -L "$deb/usr/share/qemu" -bios "$deb/usr/share/seabios/bios-256k.bin" \
        -kernel "$deb/boot/vmlinuz-$kernel" -initrd "$role.img" \
        -append 'console=ttyS0,115200 loglevel=3 panic=1 rdinit=/init' \
        -object rng-random,id=rng0,filename=/dev/urandom -device virtio-rng-pci,rng=rng0 \
        "$@" -serial "file:$work/$role.tty" > "$out/qemu-$role.log" 2>&1 &
    pids+=("$!")
}
finish() {
    local role=$1 pid=$2 rc=0
    wait "$pid" || rc=$?
    echo "$rc" > "$out/$role.exit"
    cat "$out/qemu-$role.log"
    test -f "$role.tty" || return 1
    tr -d '\r' < "$role.tty" > "$out/$role.log"
    cat "$out/$role.log"
    test "$rc" = 0 || return 1
    grep -Fxq "GUEST PASS $role" "$out/$role.log" || return 1
    if grep -E 'GUEST FAIL|Kernel panic|BUG:|Oops:' "$out/$role.log"; then return 1; fi
}
devices=(-device virtio-blk-pci,drive=first -device virtio-blk-pci,drive=second)
launch provision 125s -nic none \
    -drive file=state.raw,id=first,if=none,format=raw \
    -drive file=anchors.raw,id=second,if=none,format=raw "${devices[@]}"
finish provision "${pids[0]}"
pids=()
launch receiver 165s \
    -drive file=state.raw,id=first,if=none,format=raw,readonly=on \
    -drive file=journal.raw,id=second,if=none,format=raw "${devices[@]}" \
    -netdev "stream,id=lan,server=on,addr.type=unix,addr.path=$work/lan" \
    -device virtio-net-pci,netdev=lan,mac=52:54:00:12:98:02,romfile=
for unused in {1..100}; do
    if [[ -S lan ]]; then break; fi
    if ! kill -0 "${pids[0]}" 2>/dev/null; then cat "$out/qemu-receiver.log"; exit 1; fi
    sleep 0.1
done
test -S lan
launch sender 145s \
    -netdev "stream,id=lan,server=off,addr.type=unix,addr.path=$work/lan" \
    -device virtio-net-pci,netdev=lan,mac=52:54:00:12:98:01,romfile=
pair_failed=0
finish receiver "${pids[0]}" || pair_failed=1
finish sender "${pids[1]}" || pair_failed=1
pids=()
test "$pair_failed" = 0
grep -Fxq 'PEER sender reachable' "$out/sender.log"
launch verify 120s -nic none \
    -drive file=anchors.raw,id=first,if=none,format=raw,readonly=on \
    -drive file=journal.raw,id=second,if=none,format=raw,readonly=on "${devices[@]}"
finish verify "${pids[0]}"
pids=()
launch reference 120s -nic none \
    -drive file=anchors.raw,id=first,if=none,format=raw,readonly=on \
    -drive file=journal.raw,id=second,if=none,format=raw,readonly=on "${devices[@]}"
finish reference "${pids[0]}"
pids=()
for role in provision sender receiver verify reference; do
    grep -Fq "BOOT $role $kernel " "$out/$role.log"
done
test "$(awk '/^BOOT / {print $4}' "$out"/{provision,receiver,sender,verify,reference}.log | sort -u | wc -l)" = 5
grep -Fxq 'MEDIA provision 0 0' "$out/provision.log"
grep -Fxq 'MEDIA sender none' "$out/sender.log"
grep -Fxq 'MEDIA receiver 1 0' "$out/receiver.log"
grep -Fxq 'MEDIA reference 1 1' "$out/reference.log"
grep -Fxq 'MEDIA verify 1 1' "$out/verify.log"
grep -Fxq 'OFFLINE provision' "$out/provision.log"
grep -Fxq 'OFFLINE verify' "$out/verify.log"
grep -Fxq 'SEAL receiver state-advanced accepted=4 denied=2 fixed-output=1' "$out/receiver.log"
grep -Fxq 'EVENTS sealed=4 signer-matched=2 different-signer=1 unsigned=1' "$out/verify.log"
grep '^HTTPS ' "$out/sender.log" | cmp - <(printf 'HTTPS %s\n' 'first 0 202' 'other 22 401' 'missing 22 401' 'sibling 0 202' 'unsigned 0 202' 'later 0 202')
grep '^VERIFY ' "$out/verify.log" | cmp - <(printf 'VERIFY %s\n' 'expected exit=0' 'other exit=1' 'absent exit=1')
digest=$(awk '/^SNAPSHOT receiver / {print $3}' "$out/receiver.log")
[[ "$digest" =~ ^[a-f0-9]{64}$ ]]
grep -Fxq "SNAPSHOT verify $digest" "$out/verify.log"
grep -Fxq "SNAPSHOT reference $digest" "$out/reference.log"
grep -Fxq 'OFFLINE reference' "$out/reference.log"
grep -Fxq 'EVENTS sealed=4 signer-matched=2 different-signer=1 unsigned=1' "$out/reference.log"
grep -Fxq 'systemd 255 (255.4-1ubuntu8.19)' "$out/reference.log"
grep -Fxq 'systemd 257 (257.13-1~deb13u1)' "$out/verify.log"
for label in verify reference; do
    grep -Fxq 'SCRATCH verifier unavailable exit=1 EACCES' "$out/$label.log"
    grep -Fxq 'SCRATCH verifier private writable' "$out/$label.log"
    grep -Fxq 'CMS first permitted exit=0' "$out/$label.log"
    grep -Fxq 'CMS later permitted exit=0' "$out/$label.log"
    grep -Fxq 'CMS sibling permitted exit=32' "$out/$label.log"
    grep -Fxq 'CMS sibling alternate-control exit=0' "$out/$label.log"
    grep -Fxq 'UNSIGNED unsigned no-signature' "$out/$label.log"
    grep -Fxq 'MISMATCH first later exit=32' "$out/$label.log"
    grep -Fxq 'MISMATCH later first exit=32' "$out/$label.log"
    cmp <(grep -E '^ORDER (first|sibling|unsigned|later) ' "$out/sender.log") <(grep '^ORDER ' "$out/$label.log")
    cmp <(sed -n 's/^SIGNED //p' "$out/sender.log") <(sed -n 's/^EXTRACTED //p' "$out/$label.log")
done
cmp <(grep -E '^(VERIFY |TAGS )' "$out/verify.log") <(grep -E '^(VERIFY |TAGS )' "$out/reference.log")
test "$(grep -c '^SIGNED ' "$out/sender.log")" = 3
echo 'Controlled software-only audit test. No external anchor or hardware clearance.' > "$out/simulation-only.txt"
