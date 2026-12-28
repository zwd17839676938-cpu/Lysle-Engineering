#!/usr/bin/env bash
# Adapt signed source acquisition and dpkg-source extraction from
# .github/workflows/r98-journal-transport-source-retention.yml at f0869cb.
set -euo pipefail
export LC_ALL=C

work=$1
out=$2
group=$3
keyring=/usr/share/keyrings/ubuntu-archive-keyring.gpg
noon=20261228T120000Z
historical=20261129T120000Z

verify_index() {
    local label=$1 release=$2 source_index=$3 relative=$4 entry hash size
    gpgv --status-fd 1 --keyring "$keyring" "$release" > "$out/$label-gpgv.txt" 2>&1
    grep -F '[GNUPG:] VALIDSIG ' "$out/$label-gpgv.txt"
    entry=$(awk -v path="$relative" '/^SHA256:/{insha=1;next} insha && /^[^ ]/{insha=0}
        insha && $3==path {print $1" "$2}' "$release")
    read -r hash size <<< "$entry"
    [[ "$hash" =~ ^[0-9a-f]{64}$ ]]
    test "$size" = "$(stat -c %s "$source_index")"
    printf '%s  %s\n' "$hash" "$source_index" | sha256sum --strict -c
    printf '%s\t%s\t%s\n' "$label" "$hash" "$size" >> "$out/reused-signed-source-indexes.tsv"
}

printf '80a36b0a6de2f69f49d2df75ef473ccde121e9e190b9ea01d20a4f63778d5c31  %s\n' "$keyring" | sha256sum --strict -c
verify_index noon "$work/noon/signed-index/InRelease" "$work/noon/signed-index/Sources.xz" main/source/Sources.xz
xz -dc "$work/noon/signed-index/Sources.xz" > "$work/noon.Sources"
if test "$group" = libraries; then
    base="$work/historical/signed-index/snapshot.ubuntu.com_ubuntu_${historical}_dists_noble"
    verify_index historical "${base}_InRelease" "${base}_Sources" main/source/Sources
    cp "${base}_Sources" "$work/historical.Sources"
fi

printf 'binary_package\tsource_package\tversion\tsnapshot\tverified_files\tnative_extraction\n' > "$out/source-coverage.tsv"
printf 'package\tsha256\tbytes\tfilename\tacquisition\n' > "$out/source-file-identities.tsv"
while read -r selected binary package version snapshot index; do
    if test "$selected" != "$group"; then continue; fi
    awk -F '\t' -v b="$binary" -v p="$package" -v v="$version" '
        $1==b && $2==v && $6==p {matches++}
        END {exit !(matches==1)}
    ' "$work/runtime/publisher-packages.tsv"
    evidence="$out/$package"
    mkdir -p "$evidence/source-originals" "$evidence/notices"
    awk -v p="$package" -v v="$version" '
        BEGIN{RS="";FS="\n";ORS="\n\n"}
        {a=b=0;for(i=1;i<=NF;i++){
            if($i=="Package: "p)a=1;
            if($i=="Version: "v)b=1
        }if(a&&b){print;matches++}}
        END{exit !(matches==1)}
    ' "$work/$index.Sources" > "$evidence/signed-stanza.txt"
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
        acquisition=publisher
        if test "$package" = util-linux && test "$name" = util-linux_2.39.3.orig.tar.xz; then
            cp "$work/util-linux/source-originals/$name" "$path"
            acquisition=retained-17955953722
        elif test -f "$work/retry/$package/source-originals/$name"; then
            cp "$work/retry/$package/source-originals/$name" "$path"
            acquisition=retained-18094194957
        else
            curl --fail --location --silent --show-error --retry 2 --connect-timeout 15 --max-time 100 \
                --proto '=https' --proto-redir '=https' --output "$path" \
                "https://snapshot.ubuntu.com/ubuntu/$snapshot/$directory/$name"
        fi
        test "$(stat -c %s "$path")" = "$size"
        printf '%s  %s\n' "$hash" "$path" | sha256sum --strict -c
        printf '%s\t%s\t%s\t%s\t%s\n' "$package" "$hash" "$size" "$name" "$acquisition" >> "$out/source-file-identities.tsv"
    done < "$evidence/publisher-source-files.tsv"
    test "$(find "$evidence/source-originals" -maxdepth 1 -type f | wc -l)" = "$count"
    unpacked="$work/unpacked-$package"
    dpkg-source -x "$evidence/source-originals/${package}_${version#*:}.dsc" "$unpacked" > "$evidence/source-extract.log" 2>&1
    if test "$package" = libxcrypt; then
        # The published Debian package creates this notice at install-docs.
        grep -Fx $'\tcat debian/copyright.in LICENSING > debian/copyright' "$unpacked/debian/rules"
        cat "$unpacked/debian/copyright.in" "$unpacked/LICENSING" > "$evidence/notices/debian-copyright"
        cmp "$evidence/notices/debian-copyright" "$work/runtime/notices/libcrypt1-copyright"
        cp "$unpacked/debian/copyright.in" "$unpacked/LICENSING" "$evidence/notices/"
    else
        cp "$unpacked/debian/copyright" "$evidence/notices/debian-copyright"
    fi
    test -s "$evidence/notices/debian-copyright"
    find "$unpacked" -maxdepth 1 -type f \( -name 'COPYING*' -o -name 'LICENSE*' -o -name 'NOTICE*' \) \
        -exec cp -- {} "$evidence/notices/" \;
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$binary" "$package" "$version" "$snapshot" "$count" 'verified' >> "$out/source-coverage.tsv"
done <<'SOURCES'
libraries libcap2 libcap2 1:2.66-5ubuntu2.4 20261228T120000Z noon
libraries libcrypt1 libxcrypt 1:4.4.36-4build1 20261129T120000Z historical
libraries libgpg-error0 libgpg-error 1.47-3build2.1 20261228T120000Z noon
libraries liblz4-1 lz4 1.9.4-1build1.1 20261228T120000Z noon
libraries liblzma5 xz-utils 5.6.1+really5.4.5-1ubuntu0.4 20261228T120000Z noon
platform libmount1 util-linux 2.39.3-9ubuntu6.7 20261228T120000Z noon
platform libssl3t64 openssl 3.0.13-0ubuntu3.18 20261228T120000Z noon
SOURCES

verified=$(( $(wc -l < "$out/source-coverage.tsv") - 1 ))
if test "$group" = libraries; then test "$verified" = 5; else test "$verified" = 2; fi
dpkg-query -W curl gpgv dpkg-dev ubuntu-keyring > "$out/verification-tool-packages.tsv"
jq -n --argjson groups "$verified" '{verified_source_versions:$groups,prior_glibc_zstd_curl_microhttpd_and_journal_library_evidence_reused:true,native_extraction:true,maintainer_dsc_signature_independently_verified:false,source_rebuild_performed:false,p13_full_closure:false}' > "$out/result.json"
cat "$out/source-coverage.tsv"
