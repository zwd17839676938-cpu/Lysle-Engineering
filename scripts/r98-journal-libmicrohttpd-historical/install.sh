#!/usr/bin/env bash
# Adapt the signed local APT transaction from the R98 exact libffi rebuild.
set -euo pipefail
export LC_ALL=C DEBIAN_FRONTEND=noninteractive
printf '80a36b0a6de2f69f49d2df75ef473ccde121e9e190b9ea01d20a4f63778d5c31  /usr/share/keyrings/ubuntu-archive-keyring.gpg\n' | sha256sum --strict -c
opts=(-o Dir::Etc::sourcelist=/input/historical.sources -o Dir::Etc::sourceparts=-
  -o APT::Sandbox::User=_apt -o Acquire::Languages=none -o Acquire::CompressionTypes::Order::=xz
  -o Acquire::AllowInsecureRepositories=false -o APT::Get::AllowUnauthenticated=false)
apt-get "${opts[@]}" -o APT::Update::Error-Mode=any update
cat /input/expected.tsv /input/publisher-tools.tsv > /tmp/expected.tsv
mapfile -t args < <(awk -F '\t' '{print $1"="$2}' /tmp/expected.tsv)
test "${#args[@]}" = 212
apt-get "${opts[@]}" --simulate --no-install-recommends --allow-downgrades --reinstall install "${args[@]}" > /tmp/solve.log
awk '$1=="Remv"{print $2}' /tmp/solve.log | sort -u > /tmp/removals.tsv
printf '%s\n' libdb5.3t64 libncursesw6 libssl3t64 procps > /tmp/expected-removals
cmp /tmp/expected-removals /tmp/removals.tsv
while read -r pkg; do
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = installed
    test "$(dpkg-query -W -f='${Essential}' "$pkg")" != yes
    test "$(dpkg-query -W -f='${Protected}' "$pkg")" != yes
    if awk -F '\t' -v pkg="$pkg" '$1==pkg{f=1} END{exit !f}' /tmp/expected.tsv; then exit 31; fi
done < /tmp/removals.tsv
apt-get "${opts[@]}" -y --no-install-recommends --allow-downgrades --reinstall install "${args[@]}"
dpkg --audit > /tmp/dpkg-audit.log
test ! -s /tmp/dpkg-audit.log
: > /tmp/verified.tsv
while IFS=$'\t' read -r pkg version; do
    test "$(dpkg-query -W -f='${Version}' "$pkg")" = "$version"
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = installed
    printf '%s\t%s\n' "$pkg" "$version" >> /tmp/verified.tsv
done < /tmp/expected.tsv
cmp /tmp/expected.tsv /tmp/verified.tsv
{
  dpkg --print-architecture
  dpkg-query -W -f='${binary:Package}\t${Version}\n'
} > /tmp/installed.tsv
