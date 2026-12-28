#!/usr/bin/env bash
# Adapt the signed Ubuntu package and native ELF checks from
# .github/workflows/r98-journal-library-publisher-binaries.yml (dfc0c1e).
set -euo pipefail

work=$1
out=$2
snapshot=20261228T120000Z
origin="https://snapshot.ubuntu.com/ubuntu/$snapshot"
keyring=/usr/share/keyrings/ubuntu-archive-keyring.gpg

fetch() {
    curl --fail --location --silent --show-error --retry 2 --connect-timeout 15 --max-time 100 \
        --proto '=https' --proto-redir '=https' --output "$2" "$1"
}

printf '%s\n' "$snapshot" > "$out/snapshot-id.txt"
mkdir -p "$out/signed-index" "$out/packages" "$out/notices" "$out/stanzas"
printf '80a36b0a6de2f69f49d2df75ef473ccde121e9e190b9ea01d20a4f63778d5c31  %s\n' "$keyring" | sha256sum --strict -c
for suite in noble noble-updates noble-security; do
    release="$out/signed-index/$suite.InRelease"
    compressed="$out/signed-index/$suite.Packages.xz"
    fetch "$origin/dists/$suite/InRelease" "$release"
    gpgv --status-fd 1 --keyring "$keyring" "$release" > "$out/signed-index/$suite.gpgv.txt" 2>&1
    grep -F '[GNUPG:] VALIDSIG ' "$out/signed-index/$suite.gpgv.txt"
    entry=$(awk '/^SHA256:/{insha=1;next} insha && /^[^ ]/{insha=0}
        insha && $3=="main/binary-amd64/Packages.xz"{print $1" "$2}' "$release")
    read -r hash size <<< "$entry"
    [[ "$hash" =~ ^[0-9a-f]{64}$ ]]
    fetch "$origin/dists/$suite/main/binary-amd64/Packages.xz" "$compressed"
    test "$size" = "$(stat -c %s "$compressed")"
    printf '%s  %s\n' "$hash" "$compressed" | sha256sum --strict -c
    xz -dc "$compressed" > "$work/$suite.Packages"
done

printf 'package\tversion\tpool_file\tsha256\tsource_package\tnotice\n' > "$out/publisher-packages.tsv"
printf 'package\tsoname\tpublisher_sha256\truntime_sha256\n' > "$out/publisher-elf-identities.tsv"
while read -r package sonames; do
    version=$(awk -F '\t' -v p="$package" '
        {name=$1; sub(/:amd64$/, "", name); if (name==p) {print $2; matches++}}
        END {exit !(matches==1)}
    ' "$work/runtime/runtime-package-identities.tsv")
    stanza="$out/stanzas/$package.txt"
    awk -v p="$package" -v v="$version" '
        BEGIN{RS="";FS="\n";ORS="\n\n"}
        {a=b=c=0; for(i=1;i<=NF;i++){
            if($i=="Package: "p)a=1;
            if($i=="Version: "v)b=1;
            if($i=="Architecture: amd64")c=1
        } if(a&&b&&c){print;matches++}}
        END {exit !(matches>0)}
    ' "$work/noble.Packages" "$work/noble-updates.Packages" "$work/noble-security.Packages" > "$stanza"
    filename=$(sed -n 's/^Filename: //p' "$stanza" | sort -u)
    hash=$(sed -n 's/^SHA256: //p' "$stanza" | sort -u)
    size=$(sed -n 's/^Size: //p' "$stanza" | sort -u)
    source=$(sed -n 's/^Source: //p' "$stanza" | sort -u)
    [[ "$filename" =~ ^pool/main/[a-z]+/[A-Za-z0-9.+-]+/[A-Za-z0-9.+_~-]+_amd64\.deb$ ]]
    [[ "$hash" =~ ^[0-9a-f]{64}$ ]]
    [[ "$size" =~ ^[0-9]+$ ]]
    [[ "$source" != *$'\n'* ]]
    deb="$out/packages/${filename##*/}"
    fetch "$origin/$filename" "$deb"
    test "$(stat -c %s "$deb")" = "$size"
    printf '%s  %s\n' "$hash" "$deb" | sha256sum --strict -c
    test "$(dpkg-deb -f "$deb" Package)" = "$package"
    test "$(dpkg-deb -f "$deb" Version)" = "$version"
    test "$(dpkg-deb -f "$deb" Architecture)" = amd64

    extracted="$work/$package"
    dpkg-deb -x "$deb" "$extracted"
    notice="$extracted/usr/share/doc/$package/copyright"
    notice_status=not-in-package
    if test -f "$notice"; then
        notice_real=$(realpath "$notice")
        if [[ "$notice_real" == "$extracted/"* ]]; then
            cp "$notice_real" "$out/notices/$package-copyright"
            test -s "$out/notices/$package-copyright"
            notice_status=retained
        fi
    fi
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$package" "$version" "$filename" "$hash" "${source:-$package}" "$notice_status" >> "$out/publisher-packages.tsv"

    IFS=, read -ra leaves <<< "$sonames"
    for soname in "${leaves[@]}"; do
        mapfile -t libs < <(find "$extracted" -type f \( -name "$soname" -o -name "$soname.*" \))
        test "${#libs[@]}" = 1
        readelf -d "${libs[0]}" > "$out/$soname.elf.txt"
        grep -F "Library soname: [$soname]" "$out/$soname.elf.txt"
        measured=$(awk -v name="$soname" '{
            path=$2; sub(/^.*\//, "", path);
            if(path==name){print $1; matches++}
          } END {exit !(matches==1)}' "$work/runtime/observed-runtime-sha256.txt")
        [[ "$measured" =~ ^[0-9a-f]{64}$ ]]
        publisher=$(sha256sum "${libs[0]}" | cut -d ' ' -f1)
        printf '%s\t%s\t%s\t%s\n' "$package" "$soname" "$publisher" "$measured" >> "$out/publisher-elf-identities.tsv"
        test "$publisher" = "$measured"
    done
    rm -rf "$extracted"
done <<'PACKAGES'
libc6 libc.so.6,libm.so.6,libresolv.so.2,ld-linux-x86-64.so.2
libcap2 libcap.so.2
libcrypt1 libcrypt.so.1
libcurl4t64 libcurl.so.4
libgpg-error0 libgpg-error.so.0
liblz4-1 liblz4.so.1
liblzma5 liblzma.so.5
libmicrohttpd12t64 libmicrohttpd.so.12
libmount1 libmount.so.1
libssl3t64 libssl.so.3,libcrypto.so.3
libzstd1 libzstd.so.1
PACKAGES
test "$(wc -l < "$out/publisher-packages.tsv")" = 12
test "$(wc -l < "$out/publisher-elf-identities.tsv")" = 16
jq -n '{verified_publisher_packages:11,verified_runtime_elf_matches:15,prior_runtime_artifact:18077093669,prior_gnutls_and_libgcrypt_proof_reused:true,binary_execution_performed:false,binary_rebuilt:false,p13_full_closure:false}' > "$out/result.json"
cat "$out/publisher-elf-identities.tsv"
