#!/usr/bin/env bash
# Adapt the signed Ubuntu index, dpkg-deb and ELF checks from
# scripts/r98-journal-runtime-publisher-set.sh at 2f84bae.
set -euo pipefail
export LC_ALL=C

work=$1
out=$2
keyring=/usr/share/keyrings/ubuntu-archive-keyring.gpg

mkdir -p "$out/packages" "$out/stanzas" "$out/notices" "$out/index-signatures"
mkdir -p "$work/extracted"
printf '80a36b0a6de2f69f49d2df75ef473ccde121e9e190b9ea01d20a4f63778d5c31  %s\n' "$keyring" | sha256sum --strict -c

indexes=()
for label in 20261129T120000Z-noble-updates-main 20261228T120000Z-noble-main 20261228T120000Z-noble-updates-main; do
    release="$work/direct-set/signed-index/$label.InRelease"
    compressed="$work/direct-set/signed-index/$label.Packages.xz"
    gpgv --status-fd 1 --keyring "$keyring" "$release" > "$out/index-signatures/$label.txt" 2>&1
    grep -F '[GNUPG:] VALIDSIG ' "$out/index-signatures/$label.txt"
    entry=$(awk '/^SHA256:/{insha=1;next} insha && /^[^ ]/{insha=0}
        insha && $3=="main/binary-amd64/Packages.xz"{print $1" "$2}' "$release")
    read -r hash size <<< "$entry"
    [[ "$hash" =~ ^[0-9a-f]{64}$ ]]
    test "$size" = "$(stat -c %s "$compressed")"
    printf '%s  %s\n' "$hash" "$compressed" | sha256sum --strict -c
    printf '%s\t%s\t%s\n' "$label" "$hash" "$size" >> "$out/reused-signed-indexes.tsv"
    xz -dc "$compressed" > "$work/$label.Packages"
    indexes+=("$work/$label.Packages")
done

cp "$work/inventory/runtime-package-ownership.tsv" "$out/inventory-input.tsv"
printf 'package\tversion\tsource_package\tindex\tpool_file\tdeb_sha256\tnotice\n' > "$out/publisher-packages.tsv"
printf 'path\tsoname\tpackage\tversion\tpublisher_sha256\tarchived_runtime_sha256\n' > "$out/publisher-elf-identities.tsv"
tail -n +2 "$out/inventory-input.tsv" > "$work/inventory-rows.tsv"
while IFS=$'\t' read -r path canonical expected installed package version source source_version arch status; do
    [[ "$path" =~ ^/lib/x86_64-linux-gnu/[A-Za-z0-9.+_-]+$ ]]
    [[ "$expected" =~ ^[0-9a-f]{64}$ ]]
    test "$arch" = amd64
    soname=${path##*/}
    package=${package%:amd64}
    if test "$status" = drifted; then
        # The new runner had .6. Do not reinstall or accept it as historical.
        # The .7 publisher candidate is accepted only if its ELF bytes match.
        test "$package" = libblkid1
        test "$soname" = libblkid.so.1
        test "$version" = 2.39.3-9ubuntu6.6
        test "$installed" != "$expected"
        version=2.39.3-9ubuntu6.7
        source_version=$version
    else
        test "$status" = matched
        test "$installed" = "$expected"
    fi

    stanza="$out/stanzas/$package.txt"
    extracted="$work/extracted/$package"
    if ! test -d "$extracted"; then
        awk -v p="$package" -v v="$version" '
            BEGIN{RS="";FS="\n";ORS="\n\n"}
            {a=b=c=0;for(i=1;i<=NF;i++){
                if($i=="Package: "p)a=1;
                if($i=="Version: "v)b=1;
                if($i=="Architecture: amd64")c=1
            }if(a&&b&&c){print "R98-Index: " FILENAME "\n" $0;matches++}}
            END{exit !(matches>0)}
        ' "${indexes[@]}" > "$stanza" || {
            printf 'Missing exact signed publisher package %s %s\n' "$package" "$version" >&2
            exit 1
        }
        index=$(sed -n 's/^R98-Index: //p' "$stanza" | sed -n '1p')
        index=${index##*/}
        index=${index%.Packages}
        snapshot=${index%%-*}
        filename=$(sed -n 's/^Filename: //p' "$stanza" | sort -u)
        hash=$(sed -n 's/^SHA256: //p' "$stanza" | sort -u)
        size=$(sed -n 's/^Size: //p' "$stanza" | sort -u)
        source_field=$(sed -n 's/^Source: //p' "$stanza" | sort -u)
        [[ "$filename" =~ ^pool/main/[a-z]+/[A-Za-z0-9.+-]+/[A-Za-z0-9.+_~-]+_amd64\.deb$ ]]
        [[ "$hash" =~ ^[0-9a-f]{64}$ ]]
        [[ "$size" =~ ^[0-9]+$ ]]
        if test "$source_version" = "$version"; then
            test "${source_field:-$package}" = "$source" || test "$source_field" = "$source ($source_version)"
        else
            test "$source_field" = "$source ($source_version)"
        fi

        deb="$out/packages/${filename##*/}"
        if test "$package" = libblkid1; then
            cp "$work/first/packages/${filename##*/}" "$deb"
        else
            curl --fail --location --silent --show-error --retry 2 --connect-timeout 15 --max-time 75 \
                --proto '=https' --proto-redir '=https' --output "$deb" "https://snapshot.ubuntu.com/ubuntu/$snapshot/$filename"
        fi
        test "$(stat -c %s "$deb")" = "$size"
        printf '%s  %s\n' "$hash" "$deb" | sha256sum --strict -c
        test "$(dpkg-deb -f "$deb" Package)" = "$package"
        test "$(dpkg-deb -f "$deb" Version)" = "$version"
        test "$(dpkg-deb -f "$deb" Architecture)" = amd64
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
        printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$package" "$version" "$source" "$index" "$filename" "$hash" "$notice_status" \
            >> "$out/publisher-packages.tsv"
    fi

    mapfile -t libs < <(find "$extracted" -type f \( -name "$soname" -o -name "$soname.*" \))
    test "${#libs[@]}" = 1
    readelf -d "${libs[0]}" > "$out/$soname.elf.txt"
    grep -F "Library soname: [$soname]" "$out/$soname.elf.txt"
    publisher=$(sha256sum "${libs[0]}" | cut -d ' ' -f1)
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$path" "$soname" "$package" "$version" "$publisher" "$expected" \
        >> "$out/publisher-elf-identities.tsv"
    test "$publisher" = "$expected"
done < "$work/inventory-rows.tsv"

test "$(wc -l < "$out/publisher-elf-identities.tsv")" = 28
packages=$(( $(wc -l < "$out/publisher-packages.tsv") - 1 ))
jq -n --argjson packages "$packages" '{verified_transitive_elfs:27,verified_transitive_publisher_packages:$packages,prior_elfs_reused:17,cumulative_system_elf_byte_matches:44,libblkid_candidate_version_verified:"2.39.3-9ubuntu6.7",binary_rebuilt:false,p13_full_closure:false}' > "$out/result.json"
cat "$out/result.json"
