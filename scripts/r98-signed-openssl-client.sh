#!/usr/bin/env bash
# Reuse the R98 signed-index and package extraction recipe with Debian's
# trixie security snapshot. Work only under the disposable runner directory.
set -euo pipefail
export LC_ALL=C
test "$RUNNER_ENVIRONMENT" = github-hosted
out="$PWD/evidence/openssl"
stage="$RUNNER_TEMP/r98-project/client"
mkdir -m 0700 "$out" "$stage"
cd "$stage"
export GNUPGHOME="$stage/verification"
mkdir -m 0700 "$GNUPGHOME"
fetch() {
    curl --proto '=https' --proto-redir '=https' --location --retry 2 --retry-max-time 100 \
        --connect-timeout 12 --max-time 85 -fsS "$1" -o "$2"
}
snapshot=https://snapshot.debian.org/archive/debian-security/20261227T000000Z
for version in 12 13; do
    fetch "https://ftp-master.debian.org/keys/archive-key-$version-security.asc" "archive-key-$version-security.asc"
done
sha256sum --strict -c <<'KEYS'
74f81645b4e3156d1e9a88c8dd9259271b89c7099d64af89a2a6996b592faa1f  archive-key-12-security.asc
844c07d242db37f283afab9d5531270a0550841e90f9f1a9c3bd599722b808b7  archive-key-13-security.asc
KEYS
for version in 12 13; do
    gpg --batch --dearmor -o "archive-$version.gpg" "archive-key-$version-security.asc"
done
fetch "$snapshot/dists/trixie-security/InRelease" "$out/InRelease"
echo "98595594ecee49c407783917470ca25f923a314770db2b3988712c654b3cff05  $out/InRelease" | sha256sum --strict -c
gpgv --status-fd 1 --keyring "$stage/archive-12.gpg" --keyring "$stage/archive-13.gpg" \
    "$out/InRelease" > "$out/archive.gpgv" 2>&1
grep -F '[GNUPG:] VALIDSIG B0CAB9266E8C3929798B3EEEBDE6D2B9216EC7A8 ' "$out/archive.gpgv"
grep -F '[GNUPG:] VALIDSIG 89C87ACEA5DD6B8E6A7068808E9F831205B4BA95 ' "$out/archive.gpgv"
for index in main/binary-amd64/Packages.xz main/source/Sources.xz; do
    file=$(basename "$index")
    record=$(awk -v file="$index" 'length($1)==64 && $3==file{print $1" "$2}' "$out/InRelease")
    read -r sum size <<< "$record"
    fetch "$snapshot/dists/trixie-security/$index" "$out/$file"
    test "$(stat -c %s "$out/$file")" = "$size"
    echo "$sum  $out/$file" | sha256sum --strict -c
done
xzcat "$out/Packages.xz" | awk 'BEGIN{RS=""} /^Package: (openssl|libssl3t64)\n/{print $0"\n"}' > "$out/packages"
xzcat "$out/Sources.xz" | awk 'BEGIN{RS=""} /^Package: openssl\n/{print}' > "$out/sources"
version='3.5.10-1~deb13u1'
pool=pool/updates/main/o/openssl
test "$(grep -Fxc "Version: $version" "$out/packages")" = 2
grep -Fx "Version: $version" "$out/sources"
grep -Fx "Directory: $pool" "$out/sources"
for pkg in libssl3t64 openssl; do
    file="${pkg}_${version}_amd64.deb"
    read -r sum size <<< "$(awk -v file="$pool/$file" '/^Filename: /{ok=$2==file}
        ok && /^Size: /{s=$2} ok && /^SHA256: /{print $2" "s}' "$out/packages")"
    fetch "$snapshot/$pool/$file" "$file"
    test "$(stat -c %s "$file")" = "$size"
    echo "$sum  $file" | sha256sum --strict -c
    test "$(dpkg-deb -f "$file" Version)" = "$version"
    test "$(dpkg-deb -f "$file" Package)" = "$pkg"
    test "$(dpkg-deb -f "$file" Architecture)" = amd64
    dpkg-deb -x "$file" runtime
done
dsc="openssl_$version.dsc"
for file in "$dsc" "openssl_$version.debian.tar.xz" openssl_3.5.10.orig.tar.gz{,.asc}; do
    read -r sum size <<< "$(awk -v file="$file" 'length($1)==64 && $3==file{print $1" "$2}' "$out/sources")"
    fetch "$snapshot/$pool/$file" "$file"
    test "$(stat -c %s "$file")" = "$size"
    echo "$sum  $file" | sha256sum --strict -c
done
sha256sum ./*.deb "$dsc" ./*.tar.* > "$out/inputs.sha256"
fetch https://openssl-library.org/source/pubkeys.asc openssl-pubkeys.asc
gpg --batch --no-default-keyring --keyring "$stage/release.gpg" --import openssl-pubkeys.asc > release-import.log 2>&1
gpgv --status-fd 1 --keyring "$stage/release.gpg" openssl_3.5.10.orig.tar.gz.asc openssl_3.5.10.orig.tar.gz > "$out/release.gpgv" 2>&1
grep -E '^\[GNUPG:\] VALIDSIG C46ED3F2CBEFDA1FDAADA44264ED7B1DCCE71CB2 .* B146647E45A7B33947AB226B2A2C87D161692D40$' "$out/release.gpgv"
uploader=57892E705233051337F6FDD105641F175712FA5B
fetch "https://keyring.debian.org/pks/lookup?op=get&search=0x$uploader" uploader-response
sed -n '/^-----BEGIN PGP PUBLIC KEY BLOCK-----/,/^-----END PGP PUBLIC KEY BLOCK-----/p' uploader-response > uploader.asc
gpg --batch --dearmor -o uploader.gpg uploader.asc
gpgv --status-fd 1 --keyring "$stage/uploader.gpg" --output verified.dsc "$dsc" > "$out/source.gpgv" 2>&1
grep -E "^\\[GNUPG:\\] VALIDSIG $uploader .* 64254695FFF0AA4466CC19E67B96E8162A8CF5D1$" "$out/source.gpgv"
if grep -E 'BADSIG|ERRSIG|EXPKEYSIG|EXPSIG|REVKEYSIG|KEYEXPIRED' "$out/"*.gpgv; then exit 1; fi
dpkg-source -x verified.dsc patched > "$out/patches.log" 2>&1
sha256sum --strict -c <<'RUNTIME'
f2c0a1d66c49d2c4ba6988afaa4e44a3218846152c9f2fdfe9e7680e19854a76  runtime/usr/bin/openssl
3a1d053113aa86882196c6d649222261e2e12cb5bc279a434952124cc4fcff20  runtime/usr/lib/x86_64-linux-gnu/libssl.so.3
95b6c56e628dbd98abd9b4a3c1b1e9784352d9209a05d29eb31e11aeb20178ab  runtime/usr/lib/x86_64-linux-gnu/libcrypto.so.3
6a7da622fe0637a334d2a8fc470852d2ffb77d9a2b2f930f854e32a41ad6ef35  runtime/usr/share/doc/openssl/copyright
a65a2cb9f4ee8ffdc7ef4f0ac600c0bdafb95b7b1ab457188ac610a62f5ad6b3  runtime/etc/ssl/openssl.cnf
RUNTIME
cp runtime/usr/share/doc/openssl/copyright "$dsc" "openssl_$version.debian.tar.xz" openssl_3.5.10.orig.tar.gz.asc "$out/"
while read -r hash path; do
    echo "$hash  patched/$path" | sha256sum --strict -c
    cp "patched/$path" "$out/$(basename "$path")"
done <<'ORIGINALS'
7d5450cb2d142651b8afa315b5f238efc805dad827d91ba367d8516bc9d49e7a LICENSE.txt
808c52cf5720d7142545be25a9ae10c6d088bd8c8331fcc60c087b57af906fdf apps/s_client.c
528173f7882caad5d945aa6397b2938f798176d637e21da6254a37b8df159d57 apps/lib/s_cb.c
8c54ba89a4a1fda26634bab4b72f9c86188c9618d17ec7fed8c407ac280d47ca doc/man1/openssl-s_client.pod.in
48d18b1997a95e56ef04e94192d46ab9051272c155668a1a5f00f21b19926798 doc/man3/SSL_CTX_set1_curves.pod
a0ea6a5df2bd802be852125696caf887a8832ce3581315bc66834db5db22b271 test/recipes/20-test_app_s_client.t
6ed23c5c888fff25fff8ec30a76e4b450fe6e821ff5bf1173ea9f53f75e481da test/recipes/70-test_tls13groupselection.t
cca5d1cdfe48944e3c2f03f045a377c7196bbf290522a0295ae28b85cda198c4 test/recipes/25-test_req.t
ab4d7739408491192ecbe6e29378c0c814cc049425816883f1400b72694ebc05 test/recipes/25-test_x509.t
8cc1b989348d15b43cad826d8897bf758d0132b3f2da97cccad9bf7eb4fb94be debian/patches/series
ORIGINALS
sha256sum runtime/usr/bin/openssl runtime/usr/lib/x86_64-linux-gnu/{libssl.so.3,libcrypto.so.3} > "$out/executables.sha256"
export LD_LIBRARY_PATH="$stage/runtime/usr/lib/x86_64-linux-gnu"
export OPENSSL_CONF="$stage/runtime/etc/ssl/openssl.cnf"
ldd runtime/usr/bin/openssl > "$out/client.ldd"
for so in libcrypto.so.3 libssl.so.3; do grep -F "$so => $LD_LIBRARY_PATH/$so " "$out/client.ldd"; done
if grep -F 'not found' "$out/client.ldd"; then exit 1; fi
runtime/usr/bin/openssl version -a > "$out/client-version.txt"
runtime/usr/bin/openssl list -tls-groups > "$out/client-groups.txt"
