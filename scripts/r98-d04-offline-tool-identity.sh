#!/bin/bash
# Adapted from scripts/r98-debian-guest-runtime.sh and scripts/r98-signed-openssl-client.sh.
# Native queries and extraction only. No maintainer scripts, package installation or upgrades.
set -euo pipefail
test "$(id -u)" -ne 0
export LC_ALL=C
umask 077
profiles=$(realpath manifests/r98-d04-offline-tools)
case "$1" in
    stable|security) profile="$profiles/$1" ;;
    *) exit 2 ;;
esac
work=$(realpath "$2")
cd "$work"
mkdir extraction verification
(
    cd packages
    { cut -f4-6 "$profile/packages.tsv"; cut -f3-5 "$profile/sources.tsv"; } |
        while IFS=$'\t' read -r digest bytes path; do
            file=${path##*/}
            test -f "$file" && test ! -L "$file" || exit 1
            test "$(stat -c %s "$file")" = "$bytes"
            echo "$digest  $file" | sha256sum --strict -c
        done
) > verification/downloads.txt
while IFS=$'\t' read -r pkg ver arch hash bytes path src srcver notice; do
    file="packages/${path##*/}"
    test "$(dpkg-deb -f "$file" Package)" = "$pkg"
    test "$(dpkg-deb -f "$file" Version)" = "$ver"
    test "$(dpkg-deb -f "$file" Architecture)" = "$arch"
    test "$(dpkg-query -W -f='${Version}' "$pkg")" = "$ver"
    test "$(dpkg-query -W -f='${source:Package}' "$pkg")" = "$src"
    test "$(dpkg-query -W -f='${source:Version}' "$pkg")" = "$srcver"
    dpkg-deb -x "$file" extraction
done < "$profile/packages.tsv"
mkdir verification/licenses
while IFS=$'\t' read -r pkg ver arch hash bytes path src srcver notice; do
    original="extraction/usr/share/doc/$pkg/copyright"
    [[ $(realpath "$original") == "$work/extraction/usr/share/doc/"* ]]
    echo "$notice  $original" | sha256sum --strict -c
    cmp "$original" "/usr/share/doc/$pkg/copyright"
    cp "$original" "verification/licenses/$pkg.txt"
done < "$profile/packages.tsv" > verification/notices.txt
while read -r digest path; do
    file="extraction$path"
    [[ $path == /usr/bin/* || $path == /usr/lib/x86_64-linux-gnu/* ]]
    [[ $(realpath "$file") == "$work/extraction/usr/"* ]]
    cmp "$file" "$path"
    echo "$digest  $file" | sha256sum --strict -c
    echo "$digest  $path" | sha256sum --strict -c
done < "$profile/commands.sha256" > verification/comparisons.txt
# Source upload checksums bound independently in Sources.xz and each .dsc.
while IFS=$'\t' read -r pkg version; do
    dsc=$(awk -F '\t' -v key="$pkg" -v v="$version" '$1==key && $2==v && $5~/[.]dsc$/ {print $5}' "$profile/sources.tsv")
    test -n "$dsc"
    grep -Fx "Source: $pkg" "packages/${dsc##*/}"
    grep -Fx "Version: $version" "packages/${dsc##*/}"
    awk -F '\t' -v key="$pkg" '$1==key && $5!~/[.]dsc$/ {n=split($5,t,"/");print $3,$4,t[n]}' \
        "$profile/sources.tsv" | sort > verification/expected
    awk '$1=="Checksums-Sha256:" {s=1;next} /^[^ ]/{s=0} s && NF==3 && length($1)==64 {print $1,$2,$3}' \
        "packages/${dsc##*/}" | sort > verification/actual
    test -s verification/actual
    cmp verification/expected verification/actual
    mv verification/actual "verification/$pkg.dsc-sha256"
done < <(cut -f1,2 "$profile/sources.tsv" | sort -u) > verification/source-checks.txt
wc -l verification/{downloads,notices,comparisons,source-checks}.txt
