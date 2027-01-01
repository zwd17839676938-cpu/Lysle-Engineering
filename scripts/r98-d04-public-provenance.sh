#!/bin/bash
# Adapt the publisher selection loop and pypi-attestations' integrity route.
# Fetch only release attestations for the exact 83-pair inventory. Never upload files.
# Use a new directory or retain the lookup results and compare before reuse.
set -euo pipefail
umask 077
export LC_ALL=C
lock=manifests/r98-d04-onnx-inspection.tsv
echo "2705586897ae4a01160191eab9f388bcabb158942d2d373600a4a0f4e6e49aab  $lock" | sha256sum --strict -c
test "$(id -u)" -ne 0
dest=$(realpath "$1")
test "$(stat -c '%u:%a' "$dest")" = "$(id -u):700"
fetch_proof() {
    local project=$1 version=$2 file=$3 url path rc=0 http bytes
    [[ $project =~ ^[a-zA-Z0-9_]+$ && $version =~ ^[a-zA-Z0-9.+]+$ ]]
    [[ $file =~ ^[a-zA-Z0-9._+-]+$ ]]
    url="https://pypi.org/integrity/${project//_/-}/$version/$file/provenance"
    path="$dest/$file"
    if ! test -e "$path.status"; then
        for suffix in json log exit status; do
            test ! -e "$path.$suffix"
            test ! -L "$path.$suffix"
        done
        curl -sS --proto '=https' --connect-timeout 10 --retry 1 --retry-max-time 60 \
          --max-time 30 --max-filesize 3000000 -w '%{http_code} %{size_download}\n' \
          -o "$path.json" "$url" > "$path.status" 2> "$path.log" || rc=$?
        echo "$rc" > "$path.exit"
    fi
    test "$(cat "$path.exit")" = 0
    read -r http bytes < "$path.status"
    test "$(stat -c%s "$path.json")" = "$bytes"
    case "$http" in
        200) jq -e '.attestation_bundles | type=="array" and length>0' "$path.json" > /dev/null ;;
        404) jq -e --arg f "$file" '.message==("No provenance available for "+$f)' "$path.json" > /dev/null ;;
        *) echo "$file HTTP $http" >&2; return 1 ;;
    esac
    printf '%s\t%s\t%s\n' "$file" "$http" "$bytes"
}
export dest
export -f fetch_proof
awk -F '\t' '{print $1,$2,$3; print $1,$2,$6}' "$lock" | \
    xargs -P 2 -n 3 bash -euc 'fetch_proof "$@"' --
