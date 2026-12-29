#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C DEBIAN_FRONTEND=noninteractive
opts=(-o Dir::Etc::sourcelist=/input/historical.sources -o Dir::Etc::sourceparts=-
  -o APT::Sandbox::User=_apt -o Acquire::Languages=none -o Acquire::CompressionTypes::Order::=xz
  -o Acquire::AllowInsecureRepositories=false -o APT::Get::AllowUnauthenticated=false)
apt-get "${opts[@]}" -o APT::Update::Error-Mode=any update
mapfile -t args < <(awk -F '\t' '{print $1"="$2}' /input/publisher-tools.tsv)
test "${#args[@]}" = 9
apt-get "${opts[@]}" -y --no-install-recommends --no-remove --reinstall install "${args[@]}"
for list in /input/expected.tsv /input/publisher-tools.tsv; do
    while IFS=$'\t' read -r pkg version; do
        test "$(dpkg-query -W -f='${Version}' "$pkg")" = "$version"
        test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = installed
    done < "$list"
done
dpkg-query -W -f='${binary:Package}\t${Version}\n' > /tmp/complete-installed.tsv
