#!/bin/bash
# Adapted from the D04 verifier-source and OpenBLAS publisher workflows.
# Only fetch the two exact filenames on each locked PyPI release. No build hooks.
set -euo pipefail
umask 077
if [[ ${1-} == --package ]]; then
    IFS=$'\t' read -r project version wheel wz wh source sz sh <<<"$2"
    [[ $project =~ ^[A-Za-z0-9_]+$ && $version =~ ^[0-9A-Za-z.]+$ ]]
    meta="pypi/$project-$version.json"
    curl -fsS --retry 1 --max-time 45 --max-filesize 4200000 \
        "https://pypi.org/pypi/$project/$version/json" -o "$meta"
    jq -e --arg p "$project" --arg v "$version" '
        (.info.name | ascii_downcase | gsub("[-_.]+";"_")) == ($p | ascii_downcase)
        and .info.version == $v and .info.yanked == false
        and ((.info.license_expression // .info.license // "") | length > 0)
    ' "$meta" >/dev/null
    for kind in bdist_wheel sdist; do
        if [[ $kind == bdist_wheel ]]; then
            name=$wheel size=$wz expected=$wh dir=wheels
        else
            name=$source size=$sz expected=$sh dir=sdists
        fi
        [[ $name =~ ^[A-Za-z0-9._+-]+$ && $expected =~ ^[0-9a-f]{64}$ ]]
        [[ $size =~ ^[1-9][0-9]*$ && $size -le 100000000 ]]
        url=$(jq -er --arg n "$name" --arg t "$kind" --arg h "$expected" --argjson z "$size" '
            [.urls[] | select(.filename==$n and .size==$z and .packagetype==$t
                              and .digests.sha256==$h and .yanked==false)]
            | if length==1 then .[0].url else error("publisher mismatch") end
        ' "$meta")
        [[ $url == https://files.pythonhosted.org/packages/* && ${url##*/} == "$name" ]]
        curl -fsS --retry 1 --max-time 120 --max-filesize "$size" "$url" -o "$dir/$name"
        test "$(stat -c %s "$dir/$name")" = "$size"
        echo "$expected  $dir/$name" | sha256sum --strict -c -
    done
    exit 0
fi

lock=$1
references=$2
report=$3
mkdir -m0700 wheels sdists pypi upstream
test "$(wc -l < "$lock")" = 83
test "$(wc -l < "$references")" = 24
# Only the static TSV is passed as data. xargs never evaluates fields as shell.
xargs -d '\n' -P4 -n1 bash "$0" --package < "$lock"
test "$(find wheels sdists -type f | wc -l)" = 166
while IFS=$'\t' read -r project name scope repo commit path expected; do
    case "$repo" in
        onnx/onnx|protocolbuffers/protobuf|promptfoo/modelaudit) ;;
        *) exit 41 ;;
    esac
    [[ $commit =~ ^[0-9a-f]{40}$ && $path =~ ^[A-Za-z0-9._/-]+$ && $path != *..* ]]
    [[ $expected =~ ^[0-9a-f]{64}$ ]]
    curl -fsS --retry 1 --max-time 45 --max-filesize 1250000 \
        "https://raw.githubusercontent.com/$repo/$commit/$path" -o "upstream/$commit-$expected"
    echo "$expected  upstream/$commit-$expected" | sha256sum --strict -c -
    printf '%s\t%s\t%s\t%s\n' "$project" "$name" "$scope" "$expected"
done < "$references" > "$report/upstream.txt"
sha256sum pypi/*.json > "$report/publisher.sha256"
sha256sum wheels/* sdists/* > "$report/downloads.sha256"
awk -F '\t' '{print $1 "==" $2 " --hash=sha256:" $5}' "$lock" > "$report/requirements.txt"
