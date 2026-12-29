#!/bin/bash
# R98 synthetic Gitea gateway. Verify the R41 native executable and the
# corresponding Ubuntu source with the signed-index pattern from
# r98-journal-library-publisher-binaries.yml. No host package installation.
set -euo pipefail
export LC_ALL=C
out="$PWD/evidence/nginx"
work="$RUNNER_TEMP/r98-gitea-inflight"
mkdir -m 0700 "$out" "$work/nginx-origin"
cd "$work/nginx-origin"
archive=https://snapshot.ubuntu.com/ubuntu/20261201T120000Z
download() {
    curl -fsS --proto '=https' --retry 2 --retry-max-time 55 --max-time 25 "$1" -o "$2"
}
keyring=/usr/share/keyrings/ubuntu-archive-keyring.gpg
echo "80a36b0a6de2f69f49d2df75ef473ccde121e9e190b9ea01d20a4f63778d5c31  $keyring" | sha256sum --strict -c
download "$archive/dists/noble-updates/InRelease" "$out/InRelease"
echo "32630b4e04ebf398db4abccc80d63b06e647b6d5c7f00bf7720b6baf0dcefe63  $out/InRelease" | sha256sum --strict -c
gpgv --status-fd 1 --keyring "$keyring" "$out/InRelease" > "$out/archive.gpgv" 2>&1
grep -F '[GNUPG:] VALIDSIG F6ECB3762474EDA9D21B7022871920D1991BC93C ' "$out/archive.gpgv"
for index in main/binary-amd64/Packages.xz main/source/Sources.xz; do
    record=$(awk -v file="$index" '/^SHA256:/{inside=1;next}
        inside && /^[^ ]/{inside=0} inside && $3==file{print $1" "$2}' "$out/InRelease")
    read -r sum size <<< "$record"
    file=$(basename "$index")
    download "$archive/dists/noble-updates/$index" "$out/$file"
    test "$(stat -c %s "$out/$file")" = "$size"
    echo "$sum  $out/$file" | sha256sum --strict -c
    xzcat "$out/$file" | awk 'BEGIN{RS=""} /^Package: nginx\n/{print}' > "$out/$file.stanza"
    test "$(grep -cx 'Version: 1.24.0-2ubuntu7.21' "$out/$file.stanza")" = 1
done
binary=nginx_1.24.0-2ubuntu7.21_amd64.deb
dsc=nginx_1.24.0-2ubuntu7.21.dsc
pool=pool/main/n/nginx
grep -Fx "Filename: $pool/$binary" "$out/Packages.xz.stanza"
grep -Fx "Directory: $pool" "$out/Sources.xz.stanza"
for file in "$binary" "$dsc" nginx_1.24.0.orig.tar.gz nginx_1.24.0-2ubuntu7.21.debian.tar.xz; do
    if test "$file" = "$binary"; then
        sum=$(awk '/^SHA256: /{print $2}' "$out/Packages.xz.stanza")
        size=$(awk '/^Size: /{print $2}' "$out/Packages.xz.stanza")
    else
        read -r sum size <<< "$(awk -v file="$file" 'length($1)==64 && $3==file{print $1" "$2}' "$out/Sources.xz.stanza")"
    fi
    download "$archive/$pool/$file" "$file"
    test "$(stat -c %s "$file")" = "$size"
    echo "$sum  $file" | sha256sum --strict -c
    sha256sum "$file" >> "$out/packages.sha256"
done
fingerprint=C8C0C73931B4607E54B1A8C8F294825506581F28
download "https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x$fingerprint" signer.asc
gpg --batch --dearmor -o signer.gpg signer.asc
gpgv --status-fd 1 --keyring "$PWD/signer.gpg" --output verified.dsc "$dsc" > "$out/source.gpgv" 2>&1
grep -F "[GNUPG:] VALIDSIG $fingerprint " "$out/source.gpgv"
# The plaintext control file is emitted by gpgv after signature verification.
dpkg-source -x verified.dsc patched > "$out/patches.log" 2>&1
dpkg-deb -x "$binary" extracted
test "$(dpkg-deb -f "$binary" Package)" = nginx
test "$(dpkg-deb -f "$binary" Version)" = 1.24.0-2ubuntu7.21
test "$(dpkg-deb -f "$binary" Architecture)" = amd64
sha256sum --strict -c <<'HASHES'
6fa7bcff852a5498e63940784fb42f1419e7a54ac4272ea470bec9c46f2fb254  extracted/usr/sbin/nginx
7d84aad3d51a930c81bab6278583351406647c11dddd53b9260f9a45118adc96  extracted/usr/share/doc/nginx/copyright
ececed0b0e7243a4766cbc62b26df4bd3513b41de3a07425da1679c836d06320  patched/LICENSE
12f65a244e852e0c5cd3054eeaff194e93d892401e347f03f4f9b096a0bfb70d  patched/src/os/unix/ngx_process_cycle.c
879cdb4484ed20b6be9b2b8efd1e7221bb6a574d178f6f3368b22805d18ec2e0  patched/src/http/modules/ngx_http_proxy_module.c
8220c58f2dfc879efb2137a1ec137d0f0caa3b9f745ff5f9fd668949ed5009a4  patched/src/http/modules/ngx_http_access_module.c
464549c8d2804054af4fea78955a7862da6c070e24c581f2dafc469d3d235499  patched/src/http/ngx_http_request_body.c
e9b6df220d5ae07ad93ac954bbdfc067ccc644f7efa4936defce593f83ac677a  patched/src/http/ngx_http_core_module.c
99b5e1db6b5895028171cd256defd850073d7528d8f008355afcffc9e821bd0a  patched/src/http/ngx_http_upstream.c
HASHES
install -m 0555 extracted/usr/sbin/nginx "$work/nginx"
cp extracted/usr/share/doc/nginx/copyright patched/LICENSE patched/debian/patches/series "$dsc" "$out/"
cp nginx_1.24.0.orig.tar.gz nginx_1.24.0-2ubuntu7.21.debian.tar.xz "$out/"
ldd "$work/nginx" > "$out/ldd.txt"
if grep -F 'not found' "$out/ldd.txt"; then exit 1; fi
"$work/nginx" -V > "$out/build-version.txt" 2>&1
sha256sum "$work/nginx" /usr/bin/python3 /usr/bin/git /usr/bin/ss > "$out/executables.sha256"
dpkg-query -W libc6 libcrypt1 libpcre2-8-0 libssl3t64 zlib1g libsqlite3-0 git python3.12 iproute2 util-linux > "$out/runtime.tsv"
