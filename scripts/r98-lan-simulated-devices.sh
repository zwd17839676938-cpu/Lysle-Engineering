#!/usr/bin/env bash
# Disposable Linux guests following QEMU 10.0.13 direct boot / netdev stream,
# Linux 6.12.117 initramfs and the OpenSSH portable V_10_0_P1 regress fixtures.
set -euo pipefail
export LC_ALL=C
umask 077
test "$(id -u)" -ne 0
root=$(realpath "$1")
out=$(realpath "$2")
profile=$(realpath integrations/security/r98-lan-test)
lib="$root/usr/lib/x86_64-linux-gnu"
loader="$lib/ld-linux-x86-64.so.2"
kernel=6.12.117+deb13-cloud-amd64
work=$(mktemp -d /tmp/r98-lan.XXXXXXXX)
pids=()
cleanup() {
    for p in "${pids[@]}"; do
        if kill -0 "$p" 2>/dev/null; then kill "$p" 2>/dev/null || true; fi
    done
    wait || true
    case "$work" in /tmp/r98-lan.????????) rm -rf -- "$work" ;; esac
}
trap cleanup EXIT
cd "$work"
native() {
    "$loader" --inhibit-cache --library-path "$lib" "$root/usr/bin/$1" "${@:2}"
}
native qemu-system-x86_64 --version > "$out/qemu-version.txt"
native git version > "$out/git-version.txt"
native ssh -V 2> "$out/ssh-version.txt"
grep -F 'version 10.0.13' "$out/qemu-version.txt"
grep -F 'git version 2.47.3' "$out/git-version.txt"
grep -F 'OpenSSH_10.0p2 Debian-7+deb13u4' "$out/ssh-version.txt"

# The host never mounts the guest root or executes a guest init script.
mkdir -p common/{bin,dev,etc/ssh,home/syncpeer/.ssh,modules,proc,run/sshd,sys,tmp,usr/{bin,sbin,lib/openssh},var/empty}
ln -s usr/lib common/lib
ln -s usr/lib64 common/lib64
ln -s usr/sbin common/sbin
ln -s ../run common/var/run
install -Dm755 "$loader" common/usr/lib64/ld-linux-x86-64.so.2
install -Dm755 "$root/usr/bin/busybox" common/bin/busybox
ln -s busybox common/bin/sh
for prog in usr/bin/{git,ssh,ssh-keygen} usr/sbin/sshd usr/lib/openssh/{sshd-auth,sshd-session}; do
    install -Dm755 "$root/$prog" "common/$prog"
    "$loader" --library-path "$lib" --inhibit-cache --list "$root/$prog" > deps.list
    while read -r soname arrow path rest; do
        if [[ "$arrow" == "=>" ]]; then
            [[ "$path" == "$lib/"* ]]
            if [[ "$soname" != /lib64/ld-linux-x86-64.so.2 ]]; then
                [[ "$soname" != */* ]]
                install -Dm755 "$path" "common/usr/lib/$soname"
            fi
        fi
    done < deps.list
done
ln -s git common/usr/bin/git-upload-pack
for driver in failover net_failover virtio_net virtio-rng; do
    file=$(find "$root/usr/lib/modules/$kernel/kernel" -name "$driver.ko.xz")
    xz -dc "$file" > "common/modules/$driver.ko"
done
install -m755 "$profile/init" "$profile/test-client" common/
install -m644 "$profile/ssh_config" "$profile/sshd_config" common/etc/ssh/
printf '%s\n' 'root:*:0:0:root:/root:/bin/sh' 'sshd:*:101:101:sshd:/run/sshd:/bin/sh' \
    'syncpeer:*:1000:1000:synthetic:/home/syncpeer:/bin/sh' > common/etc/passwd
printf '%s\n' 'root:x:0:' 'sshd:x:101:' 'syncpeer:x:1000:' > common/etc/group
printf '%s\n' 'passwd: files' 'group: files' 'hosts: files' > common/etc/nsswitch.conf
printf '127.0.0.1 localhost\n' > common/etc/hosts
chmod 755 common common/{bin,etc,etc/ssh,home,usr,usr/bin,usr/lib,usr/lib64,usr/sbin}
chmod 644 common/etc/{passwd,group,nsswitch.conf,hosts}
: > common/etc/ssh/no-serials
# Hash the common image inputs before provisioning any ephemeral test key.
(cd common && find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$out/common-files.sha256"
key() { native ssh-keygen -q -t ed25519 -N '' -C 'R98 disposable fixture' -f "$1"; }
key user-ca
key host-ca
for role in a b; do
    if [[ "$role" == a ]]; then index=1; else index=2; fi
    key "host-$role"
    native ssh-keygen -q -s host-ca -I "host-$role" -h -n "192.0.2.$index" -V -5m:+1h \
        -z "$index" "host-$role.pub"
    serial=$((100*index))
    for label in first next other; do
        serial=$((serial+1))
        principal="device-$role"
        if [[ "$label" == other ]]; then principal="unlisted"; fi
        key "$role-$label"
        native ssh-keygen -q -s user-ca -I "device-$role-$label" -n "$principal" -V -5m:+1h \
            -z "$serial" -O clear "$role-$label.pub"
    done
done
for role in a b; do
    if [[ "$role" == a ]]; then peer=b; local_id=1; dest=2; else peer=a; local_id=2; dest=1; fi
    cp -a common "$role"
    sshdir="$role/etc/ssh"
    install -m600 "host-$role" "$sshdir/host"
    install -m644 "host-$role-cert.pub" "$sshdir/host-cert.pub"
    install -m644 user-ca.pub "$sshdir/"
    for label in first next other; do
        install -m600 "$role-$label" "$role/home/syncpeer/.ssh/$label"
        install -m644 "$role-$label-cert.pub" "$role/home/syncpeer/.ssh/$label-cert.pub"
    done
    for label in first next; do
        install -m644 "$peer-$label-cert.pub" "$sshdir/peer-$label.pub"
    done
    echo "device-$peer" > "$sshdir/peer"
    printf '@cert-authority [192.0.2.%s]:2222,incorrect.invalid,[incorrect.invalid]:2222 %s\n' \
        "$dest" "$(cat host-ca.pub)" > "$sshdir/known_hosts"
    echo "$role 192.0.2.$local_id 192.0.2.$dest $((100*dest+1))" > "$role/etc/side"
    (cd "$role"; find . -print0 | sort -z | native cpio --null -o --format=newc --owner=0:0 --quiet | gzip -1) > "$role.img"
done

# Private QEMU stream over a single Unix socket. No SLIRP, host bridge,
# tap device, file sharing, forwarded port, monitor, persistent disk or KVM.
launch() {
    local role=$1 server=$2 mac=$3
    timeout -k 8s 245s "$loader" --inhibit-cache --library-path "$lib" "$root/usr/bin/qemu-system-x86_64" \
        -accel tcg,thread=single -machine pc -cpu max -smp 1 -m 384M \
        -nodefaults -no-user-config -display none -monitor none -no-reboot \
        -sandbox on,obsolete=deny,elevateprivileges=deny,spawn=deny,resourcecontrol=deny \
        -L "$root/usr/share/qemu" -bios "$root/usr/share/seabios/bios-256k.bin" \
        -kernel "$root/boot/vmlinuz-$kernel" -initrd "$role.img" \
        -append 'console=ttyS0,115200 loglevel=3 panic=1 rdinit=/init' \
        -object rng-random,id=rng0,filename=/dev/urandom -device virtio-rng-pci,rng=rng0 \
        -netdev "stream,id=isolated,server=$server,addr.type=unix,addr.path=$work/lan" \
        -device "virtio-net-pci,netdev=isolated,mac=52:54:00:12:98:0$mac,romfile=" \
        -serial "file:$work/$role.tty" > "$out/qemu-$role.log" 2>&1 &
    pids+=("$!")
}
launch a on 1
for unused in {1..100}; do
    if [[ -S lan ]]; then break; fi
    if ! kill -0 "${pids[0]}" 2>/dev/null; then cat "$out/qemu-a.log"; exit 1; fi
    sleep 0.1
done
test -S lan
launch b off 2
failed=0
for role in a b; do
    if [[ "$role" == a ]]; then p=${pids[0]}; else p=${pids[1]}; fi
    rc=0
    wait "$p" || rc=$?
    echo "$rc" > "$out/qemu-$role.exit"
    if [[ "$rc" != 0 ]]; then failed=1; fi
    cat "$out/qemu-$role.log"
    tr -d '\r' < "$role.tty" > "$out/console-$role.log"
    cat "$out/console-$role.log"
done
pids=()
test "$failed" = 0
for role in a b; do
    log="$out/console-$role.log"
    grep -Fx "GUEST PASS $role" "$log"
    grep -Fx "FSCK $role strict exit=0" "$log"
    for direction in 'client->server' 'server->client'; do
        grep -Fx "TRANSPORT $role $direction aes256-gcm@openssh.com" "$log"
    done
    grep -Fx "ISOLATED $role one-route" "$log"
    test "$(awk '/^PEER / {print $3}' "$log")" = "$(awk '/^FINAL /{print $3}' "$log")"
    grep -Fx "READ $role first" "$log"
    grep -Fx "CERTIFICATE $role wrong-name no-plain-key-fallback" "$log"
    grep -Fx "RECOVERED $role replacement" "$log"
    grep -Fx "SERVER $role refused-revoked refused-unlisted" "$log"
    for cause in host unlisted revoked; do
        grep -Fx "DENIED $role $cause exit=128 bytes=0" "$log"
    done
    test "$(grep -c '^FINAL ' "$log")" = 1
    if grep -E 'GUEST FAIL|Kernel panic|BUG:|Oops:|^fatal:' "$log"; then exit 1; fi
done
grep -Fx 'DIVERGED a ff-only=128' "$out/console-a.log"
grep -Fx 'HEAD-PATTERN a 2' "$out/console-a.log"
grep -Fx 'MATCH a peer-main' "$out/console-a.log"
grep -E '^AUTO-MERGE a [a-f0-9]{40}' "$out/console-a.log"
grep -Fx 'ABORT a original-head clean-tree' "$out/console-a.log"
for step in abort resolve; do grep -Fx "CONFLICT a $step exit=1 stages=3" "$out/console-a.log"; done
test "$(awk '/^BOOT /{print $4}' "$out"/console-*.log | sort -u | wc -l)" = 2
test "$(awk '/^FINAL /{print $3,$4,$5,$6}' "$out"/console-*.log | sort -u | wc -l)" = 1
test "$(printf 'base\nfrom-a\nfrom-b\n' | sha256sum | cut -d' ' -f1)" = "$(awk '/^FINAL /{print $4}' "$out/console-a.log")"
echo 'Two virtual kernels, no physical identity or formal clearance' > "$out/simulation-only.txt"
