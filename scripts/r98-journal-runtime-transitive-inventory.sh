#!/usr/bin/env bash
# Adapt the exact runtime observations from
# .github/workflows/r98-native-journal-reciprocal-receivers.yml at b85f1cb.
set -euo pipefail

work=$1
out=$2
LC_ALL=C
export LC_ALL

# Preserve the successful publisher checks as the exclusion set.
{
    cut -f3 "$work/direct-one/library-elf-identities.tsv" | tail -n +2
    cut -f2 "$work/direct-set/publisher-elf-identities.tsv" | tail -n +2
} | sort -u > "$out/prior-publisher-sonames.txt"
test "$(wc -l < "$out/prior-publisher-sonames.txt")" = 17

awk -v covered="$out/prior-publisher-sonames.txt" '
    BEGIN {while ((getline name < covered) > 0) done[name]=1; close(covered)}
    $2 ~ /^\/lib(64)?\// {
        name=$2
        sub(/^.*\//, "", name)
        if (!(name in done)) print $1 "\t" $2
    }
' "$work/runtime/observed-runtime-sha256.txt" > "$out/pending-runtime-elfs.tsv"
test "$(wc -l < "$out/pending-runtime-elfs.tsv")" = 27

# Install runtime dependencies only if the hosted inventory actually lacks
# a file. Revalidate every file against the original runner measurement.
missing=0
while IFS=$'\t' read -r expected origin; do
    if ! test -r "$origin"; then missing=$((missing+1)); fi
done < "$out/pending-runtime-elfs.tsv"
printf '%s\n' "$missing" > "$out/missing-before-install-count.txt"
if test "$missing" -gt 0; then
    sudo apt-get -o Acquire::AllowInsecureRepositories=false -o APT::Update::Error-Mode=any update
    sudo apt-get -y --no-install-recommends --no-remove -o APT::Get::AllowUnauthenticated=false install \
        libmicrohttpd12t64 libgnutls30t64 libcurl4t64 libcap2 libcrypt1 \
        liblz4-1 libmount1 libssl3t64 liblzma5 libzstd1 libgcrypt20 libgpg-error0
fi

# Debian's database may register the real file under /lib or /usr/lib on a
# merged-/usr system. Accept exactly one owning amd64 package for that file.
owner_of() {
    local path=$1 prefix owner
    for prefix in "$path" "${path#/usr}"; do
        if owner=$(dpkg-query -S -- "$prefix" 2>/dev/null); then
            owner=${owner%: "$prefix"}
            if [[ "$owner" =~ ^[a-z0-9][a-z0-9.+-]*(:amd64)?$ ]]; then
                printf '%s\n' "$owner"
                return
            fi
        fi
    done
    return 1
}

printf 'observed_path\tcanonical_path\tprior_sha256\tcurrent_sha256\tbinary_package\tbinary_version\tsource_package\tsource_version\tarchitecture\tstatus\n' > "$out/runtime-package-ownership.tsv"
matched=0
drifted=0
unresolved=0
while IFS=$'\t' read -r expected origin; do
    [[ "$expected" =~ ^[0-9a-f]{64}$ ]]
    canonical=
    actual=
    package=
    version=
    source=
    source_version=
    arch=
    status=missing
    if test -f "$origin"; then
        canonical=$(realpath -e "$origin")
        actual=$(sha256sum "$canonical" | cut -d ' ' -f1)
        status=unowned
        if owner=$(owner_of "$canonical"); then
            identity=$(dpkg-query -W -f='${binary:Package}\t${Version}\t${source:Package}\t${source:Version}\t${Architecture}\t${db:Status-Abbrev}' "$owner")
            IFS=$'\t' read -r package version source source_version arch installed <<< "$identity"
            test "$arch" = amd64
            [[ "$installed" == ii* ]]
            test -n "$source"
            test -n "$source_version"
            if test "$actual" = "$expected"; then
                status=matched
            else
                status=drifted
            fi
        fi
    fi
    case "$status" in
        matched) matched=$((matched+1)) ;;
        drifted) drifted=$((drifted+1)) ;;
        missing|unowned) unresolved=$((unresolved+1)) ;;
    esac
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
        "$origin" "$canonical" "$expected" "$actual" "$package" "$version" "$source" "$source_version" "$arch" "$status" \
        >> "$out/runtime-package-ownership.tsv"
done < "$out/pending-runtime-elfs.tsv"

dpkg-query -W dpkg coreutils apt > "$out/verification-tool-packages.tsv"
jq -n --argjson match "$matched" --argjson drift "$drifted" --argjson unresolved "$unresolved" \
    '{prior_publisher_verified_elfs:17,remaining_elfs:27,archive_bound_package_owners:$match,byte_drift:$drift,unresolved:$unresolved,current_publisher_comparison_performed:false,p13_full_closure:false}' > "$out/result.json"
cat "$out/result.json"
test "$matched" = 27
