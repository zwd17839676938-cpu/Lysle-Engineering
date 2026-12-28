#!/usr/bin/env bash
# Adapt signed source acquisition and native extraction from
# scripts/r98-journal-runtime-source-set.sh at 45ab112.
set -euo pipefail
export LC_ALL=C

work=$1
out=$2
group=$3
snapshot=20261129T120000Z
keyring=/usr/share/keyrings/ubuntu-archive-keyring.gpg

printf '80a36b0a6de2f69f49d2df75ef473ccde121e9e190b9ea01d20a4f63778d5c31  %s\n' "$keyring" | sha256sum --strict -c
for suite in noble noble-updates; do
    base="$work/source-index/signed-index/snapshot.ubuntu.com_ubuntu_${snapshot}_dists_$suite"
    gpgv --status-fd 1 --keyring "$keyring" "${base}_InRelease" > "$out/$suite-gpgv.txt" 2>&1
    grep -F '[GNUPG:] VALIDSIG ' "$out/$suite-gpgv.txt"
    entry=$(awk '/^SHA256:/{insha=1;next} insha && /^[^ ]/{insha=0}
        insha && $3=="main/source/Sources" {print $1" "$2}' "${base}_InRelease")
    read -r hash size <<< "$entry"
    [[ "$hash" =~ ^[0-9a-f]{64}$ ]]
    test "$size" = "$(stat -c %s "${base}_Sources")"
    printf '%s  %s\n' "$hash" "${base}_Sources" | sha256sum --strict -c
    printf '%s\t%s\t%s\n' "$suite" "$hash" "$size" >> "$out/reused-signed-source-indexes.tsv"
done

printf 'source_package\tversion\tsuite\tpublisher_binary_count\tverified_source_files\n' > "$out/source-coverage.tsv"
printf 'source_package\tsha256\tbytes\tfilename\n' > "$out/source-file-identities.tsv"
printf 'binary_package\tsource_package\tsource_notice_sha256\tbinary_notice_sha256\tcomparison\n' > "$out/notice-comparisons.tsv"
while read -r selected package version suite; do
    if test "$selected" != "$group"; then continue; fi
    awk -F '\t' -v p="$package" -v v="$version" '
        $3==p && $2==v && $7=="retained" {print $1; matches++}
        END {exit !(matches>0)}
    ' "$work/publisher/publisher-packages.tsv" > "$work/$package-binaries.txt"

    evidence="$out/$package"
    mkdir -p "$evidence/source-originals" "$evidence/notices"
    index="$work/source-index/signed-index/snapshot.ubuntu.com_ubuntu_${snapshot}_dists_${suite}_Sources"
    awk -v p="$package" -v v="$version" '
        BEGIN{RS="";FS="\n";ORS="\n\n"}
        {a=b=0;for(i=1;i<=NF;i++){
            if($i=="Package: "p)a=1;
            if($i=="Version: "v)b=1
        }if(a&&b){print;matches++}}
        END{exit !(matches==1)}
    ' "$index" > "$evidence/signed-stanza.txt" || {
        printf 'Exact source version absent: %s %s %s\n' "$package" "$version" "$suite" >&2
        exit 1
    }
    directory=$(sed -n 's/^Directory: //p' "$evidence/signed-stanza.txt")
    [[ "$directory" =~ ^pool/main/[a-z]+/[A-Za-z0-9.+-]+$ ]]
    awk '/^Checksums-Sha256:/{insha=1;next} insha && /^[^ ]/{insha=0}
        insha && NF==3 {print $1"\t"$2"\t"$3}' "$evidence/signed-stanza.txt" > "$evidence/publisher-source-files.tsv"
    count=$(wc -l < "$evidence/publisher-source-files.tsv")
    test "$count" -ge 3
    while IFS=$'\t' read -r hash size name; do
        [[ "$hash" =~ ^[0-9a-f]{64}$ ]]
        [[ "$name" =~ ^[A-Za-z0-9][A-Za-z0-9.+_~:-]*$ ]]
        path="$evidence/source-originals/$name"
        curl --fail --location --silent --show-error --retry 2 --connect-timeout 15 --max-time 100 \
            --proto '=https' --proto-redir '=https' --output "$path" \
            "https://snapshot.ubuntu.com/ubuntu/$snapshot/$directory/$name"
        test "$(stat -c %s "$path")" = "$size"
        printf '%s  %s\n' "$hash" "$path" | sha256sum --strict -c
        printf '%s\t%s\t%s\t%s\n' "$package" "$hash" "$size" "$name" >> "$out/source-file-identities.tsv"
    done < "$evidence/publisher-source-files.tsv"
    test "$(find "$evidence/source-originals" -maxdepth 1 -type f | wc -l)" = "$count"
    unpacked="$work/unpacked-$package"
    dpkg-source -x "$evidence/source-originals/${package}_${version#*:}.dsc" "$unpacked" > "$evidence/source-extract.log" 2>&1
    cp "$unpacked/debian/copyright" "$evidence/notices/debian-copyright"
    test -s "$evidence/notices/debian-copyright"
    find "$unpacked" -maxdepth 1 -type f \( -name 'COPYING*' -o -name 'LICENSE*' -o -name 'NOTICE*' \) \
        -exec cp -- {} "$evidence/notices/" \;
    source_sha=$(sha256sum "$evidence/notices/debian-copyright" | cut -d ' ' -f1)
    while read -r binary; do
        [[ "$binary" =~ ^[a-z0-9][a-z0-9.+-]*$ ]]
        notice="$work/publisher/notices/$binary-copyright"
        test -s "$notice"
        publisher_sha=$(sha256sum "$notice" | cut -d ' ' -f1)
        comparison=distinct
        if cmp -s "$evidence/notices/debian-copyright" "$notice"; then comparison=byte-equal; fi
        printf '%s\t%s\t%s\t%s\t%s\n' "$binary" "$package" "$source_sha" "$publisher_sha" "$comparison" \
            >> "$out/notice-comparisons.tsv"
    done < "$work/$package-binaries.txt"
    printf '%s\t%s\t%s\t%s\t%s\n' "$package" "$version" "$suite" "$(wc -l < "$work/$package-binaries.txt")" "$count" >> "$out/source-coverage.tsv"
done <<'SOURCES'
authentication cyrus-sasl2 2.1.28+dfsg1-5ubuntu3.1 noble-updates
authentication krb5 1.20.1-6ubuntu2.12 noble-updates
authentication openldap 2.6.10+dfsg-0ubuntu0.24.04.1 noble-updates
authentication p11-kit 0.25.3-4ubuntu2.2 noble-updates
authentication libtasn1-6 4.19.0-3ubuntu0.24.04.2 noble-updates
authentication nettle 3.9.1-2.2build1.1 noble-updates
platform e2fsprogs 1.47.0-2.4~exp1ubuntu4.1 noble-updates
platform keyutils 1.6.3-3build1 noble
platform libffi 3.4.6-1build1 noble
platform libselinux 3.5-2ubuntu2.1 noble-updates
platform pcre2 10.42-4ubuntu2.2 noble-updates
transport brotli 1.1.0-2ubuntu0.1 noble-updates
transport libssh 0.10.6-2ubuntu0.6 noble-updates
transport nghttp2 1.59.0-1ubuntu0.4 noble-updates
transport rtmpdump 2.4+20151223.gitfa8646d.1-2build7 noble
text libidn2 2.3.7-2build1.1 noble-updates
text libpsl 0.21.2-1.1build1 noble
text libunistring 1.1-2build1.1 noble-updates
SOURCES

verified=$(( $(wc -l < "$out/source-coverage.tsv") - 1 ))
case "$group" in
    authentication) test "$verified" = 6 ;;
    platform) test "$verified" = 5 ;;
    transport) test "$verified" = 4 ;;
    text) test "$verified" = 3 ;;
    *) exit 1 ;;
esac
distinct=$(awk -F '\t' '$5=="distinct" {n++} END {print n+0}' "$out/notice-comparisons.tsv")
dpkg-query -W curl gpgv dpkg-dev ubuntu-keyring > "$out/verification-tool-packages.tsv"
jq -n --arg group "$group" --argjson versions "$verified" --argjson distinct "$distinct" \
    '{group:$group,verified_source_versions:$versions,distinct_binary_notice_comparisons:$distinct,native_extraction:true,maintainer_dsc_signature_independently_verified:false,source_rebuild_performed:false,p13_full_closure:false}' > "$out/result.json"
cat "$out/source-coverage.tsv"
cat "$out/result.json"
