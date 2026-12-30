#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-2.1-or-later
# Adapt the R98 virtual audit boot and systemd FSS/remote native tests.
# Single offline guest, no host devices or network; negative cases quarantined.
set -euo pipefail
export LC_ALL=C
umask 077
test "$(id -u)" -ne 0
staging=$(realpath "$1")
out=$(realpath "$2")
profile=$(realpath integrations/security/r98-journal-reopen)
deb=$(realpath "$staging/runtime")
ubu=$(realpath "$staging/ubuntu")
joint=$(realpath "$staging/joint")
lib="$deb/usr/lib/x86_64-linux-gnu"
kernel=6.12.117+deb13-cloud-amd64
work=$(mktemp -d /tmp/r98-reopen.XXXXXXXX)
cleanup() {
    case "$work" in /tmp/r98-reopen.????????) rm -rf -- "$work" ;; esac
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
test "$(wc -l < "$out/extra-source-checks.txt")" = 21
native() {
    "$lib/ld-linux-x86-64.so.2" --inhibit-cache --library-path "$lib" "$deb/usr/bin/$1" "${@:2}"
}
export OPENSSL_CONF="$deb/etc/ssl/openssl.cnf"
native openssl version > "$out/openssl.txt"
native qemu-system-x86_64 --version > "$out/qemu.txt"
grep -F 'version 10.0.13' "$out/qemu.txt"
grep -F 'OpenSSL 3.5.9' "$out/openssl.txt"
mkdir -p image/{bin,dev,etc,proc,sys,opt,run,tmp,var,usr/bin,usr/lib,lib64,debian,trust,client,server}
chmod 755 image image/{bin,dev,etc,proc,sys,opt,var,usr,usr/bin,usr/lib,lib64,debian,trust}
ln -s usr/lib image/lib
install -m755 "$deb/usr/bin/busybox" image/bin/busybox
ln -s busybox image/bin/sh
install -m755 "$profile/"{init,submit,receive,inspect} image/
xz -dc "$(find "$deb/usr/lib/modules/$kernel/kernel" -name virtio-rng.ko.xz)" > image/virtio-rng.ko
install -m644 "$OPENSSL_CONF" image/etc/openssl.cnf
printf 'root:*:0:0:root:/root:/bin/sh\n' > image/etc/passwd
printf 'root:x:0:\n' > image/etc/group
for pair in "receive 1000" "submit 1001" "inspect 1002"; do
    read -r name number <<< "$pair"
    printf '%s:*:%s:%s:synthetic:/:/bin/sh\n' "$name" "$number" "$number" >> image/etc/passwd
    printf '%s:x:%s:\n' "$name" "$number" >> image/etc/group
done
printf 'passwd: files\ngroup: files\nhosts: files\n' > image/etc/nsswitch.conf
printf '127.0.0.1 localhost\n' > image/etc/hosts
chmod 644 image/etc/*
include_executable() {
    local root=$1 executable=$2 program=$3 extra=$4 target=$5 base name sep path unused
    base="$root/usr/lib/x86_64-linux-gnu"
    install -m755 "$executable" "image/$program"
    "$base/ld-linux-x86-64.so.2" --inhibit-cache --library-path "$extra:$base" --list "$executable" > deps
    while read -r name sep path unused; do
        if [[ "$sep" = "=>" && "$name" != /lib64/ld-linux-x86-64.so.2 ]]; then
            [[ "$name" != */* && ( "$path" == "$base/"* || "$path" == "$extra/"* ) ]]
            if [[ -e "image/$target/$name" ]]; then
                cmp "$path" "image/$target/$name"
            else
                install -m755 "$path" "image/$target/$name"
            fi
        fi
    done < deps
}
u="$ubu/usr/lib/x86_64-linux-gnu"
install -m755 "$u/ld-linux-x86-64.so.2" image/lib64/
install -m755 "$lib/ld-linux-x86-64.so.2" image/debian/
include_executable "$ubu" "$joint/systemd-journal-remote" opt/systemd-journal-remote "$joint" usr/lib
include_executable "$ubu" "$ubu/usr/bin/curl" usr/bin/curl "$u" usr/lib
include_executable "$ubu" "$ubu/usr/bin/journalctl" usr/bin/journalctl "$u/systemd" usr/lib
include_executable "$deb" "$deb/usr/bin/journalctl" debian/journalctl "$lib/systemd" debian
include_executable "$deb" "$deb/usr/bin/openssl" debian/openssl "$lib" debian
for name in libgcrypt.so.20 libgpg-error.so.0 liblz4.so.1 liblzma.so.5; do
    install -m755 "$lib/$name" "image/debian/$name"
done
(cd image; find . -type f -print0 | sort -z | xargs -0 sha256sum) > "$out/guest-software.sha256"

# Ephemeral keys are separate from the software inventory and never published.
native openssl req -x509 -nodes -newkey rsa:2048 -sha256 -days 1 -subj '/CN=R98 test issuer' \
    -addext 'basicConstraints=critical,CA:TRUE' -keyout ca.key -out image/trust/ca.crt > setup.log 2>&1
for name in server allowed peer; do
    folder=client
    subject='R98 shared name'
    printf 'extendedKeyUsage=clientAuth\n' > ext
    if [[ "$name" = server ]]; then
        folder=server
        subject='127.0.0.1'
        printf 'subjectAltName=IP:127.0.0.1\nextendedKeyUsage=serverAuth\n' > ext
    fi
    native openssl req -nodes -newkey rsa:2048 -sha256 -subj "/CN=$subject" \
        -keyout "image/$folder/$name.key" -out "$name.csr" >> setup.log 2>&1
    native openssl x509 -req -days 1 -in "$name.csr" -CA image/trust/ca.crt -CAkey ca.key \
        -extfile ext -CAcreateserial -out "image/trust/$name.crt" >> setup.log 2>&1
done
chmod 444 image/trust/*
native openssl verify -CAfile image/trust/ca.crt -purpose sslserver -verify_ip 127.0.0.1 image/trust/server.crt
for name in allowed peer; do
    native openssl verify -CAfile image/trust/ca.crt -purpose sslclient "image/trust/$name.crt"
    native openssl x509 -in "image/trust/$name.crt" -noout -subject -issuer -nameopt RFC2253 > "$out/$name.dn"
    native openssl x509 -in "image/trust/$name.crt" -noout -fingerprint -sha256 > "$out/$name.fingerprint"
done
cmp "$out/allowed.dn" "$out/peer.dn"
rc=0
cmp -s "$out/allowed.fingerprint" "$out/peer.fingerprint" || rc=$?
test "$rc" = 1
(cd image; find . -print0 | sort -z | native cpio --null -o --format=newc --owner=0:0 --quiet | gzip -1) > guest.img
rc=0
timeout -k 10s 320s "$lib/ld-linux-x86-64.so.2" --inhibit-cache --library-path "$lib" "$deb/usr/bin/qemu-system-x86_64" \
    -accel tcg,thread=single -machine pc -cpu max -smp 1 -m 640M -nic none \
    -nodefaults -no-user-config -display none -monitor none -no-reboot \
    -sandbox on,obsolete=deny,elevateprivileges=deny,spawn=deny,resourcecontrol=deny \
    -L "$deb/usr/share/qemu" -bios "$deb/usr/share/seabios/bios-256k.bin" \
    -kernel "$deb/boot/vmlinuz-$kernel" -initrd guest.img \
    -append 'console=ttyS0,115200 loglevel=3 panic=1 rdinit=/init' \
    -object rng-random,id=rng0,filename=/dev/urandom -device virtio-rng-pci,rng=rng0 \
    -serial "file:$work/control.tty" > "$out/qemu.log" 2>&1 || rc=$?
echo "$rc" > "$out/qemu.exit"
cat "$out/qemu.log"
tr -d '\r' < control.tty > "$out/control.log"
cat "$out/control.log"
test "$rc" = 0
grep -Fxq 'GUEST PASS controls' "$out/control.log"
if grep -E 'GUEST FAIL|Kernel panic|BUG:|Oops:' "$out/control.log"; then exit 1; fi
log="$out/control.log"
grep -Fxq 'systemd 255 (255.4-1ubuntu8.19)' "$log"
grep -Fxq 'systemd 257 (257.13-1~deb13u1)' "$log"
grep -Fxq 'REFUSED host-fresh duplicate-output before-start' "$log"
grep -Fxq 'UNCHANGED host-fresh first' "$log"
test "$(grep -c '^VERIFY ' "$log")" = 36
test "$(grep -c '^REJECTED ' "$log")" = 4
test "$(grep -c '^CHECKED ' "$log")" = 8
for fixture in host-reopen fixed-reopen host-batch fixed-held host-fresh; do
    grep -Fxq "DONE $fixture" "$log"
    grep -Fxq "HTTPS $fixture first peer 22 401" "$log"
    for label in first later; do
        grep -Fxq "CMS $fixture $label permitted=0 peer-self-control=0 exact-export=1" "$log"
    done
done
# Separate failed configurations from the positively verified fixtures.
grep '^REJECTED ' "$log" > "$out/rejected-controls.txt"
grep '^CHECKED ' "$log" > "$out/sealed-controls.txt"
echo 'Synthetic regression test only. Both same-file reopen configurations remain rejected.' > "$out/scope.txt"
