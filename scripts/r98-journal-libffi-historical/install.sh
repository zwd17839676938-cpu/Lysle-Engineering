#!/usr/bin/env bash
# Adapt the native signed local APT transaction from R98 zstd at dab6800.
set -euo pipefail
export LC_ALL=C DEBIAN_FRONTEND=noninteractive
printf '%s  %s\n' '80a36b0a6de2f69f49d2df75ef473ccde121e9e190b9ea01d20a4f63778d5c31' \
  /usr/share/keyrings/ubuntu-archive-keyring.gpg | sha256sum --strict -c
opts=(-o Dir::Etc::sourcelist=/input/historical.sources -o Dir::Etc::sourceparts=-
  -o APT::Sandbox::User=_apt -o Acquire::Languages=none -o Acquire::CompressionTypes::Order::=xz
  -o Acquire::AllowInsecureRepositories=false -o APT::Get::AllowUnauthenticated=false)
apt-get "${opts[@]}" -o APT::Update::Error-Mode=any update
mapfile -t versions < <(awk -F '\t' '{print $1"="$2}' /input/expected.tsv)
test "${#versions[@]}" = 167
base_only=(libncursesw6 procps)
for pkg in "${base_only[@]}"; do
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = installed
    test "$(dpkg-query -W -f='${Essential}' "$pkg")" != yes
    test "$(dpkg-query -W -f='${Protected}' "$pkg")" != yes
    if awk -F '\t' -v pkg="$pkg" '$1==pkg{found=1} END{exit !found}' /input/expected.tsv; then exit 30; fi
done
apt-get "${opts[@]}" --simulate remove "${base_only[@]}" > /tmp/base-only-removal.log
printf '%s\n' "${base_only[@]}" | sort > /tmp/expected-removals
awk '$1=="Remv" {print $2}' /tmp/base-only-removal.log | sort > /tmp/planned-removals
cmp /tmp/expected-removals /tmp/planned-removals
if grep -Eq '^(Inst|Conf) ' /tmp/base-only-removal.log; then exit 31; fi
apt-get "${opts[@]}" -y remove "${base_only[@]}"
apt-get "${opts[@]}" --simulate --no-install-recommends --no-remove --allow-downgrades --reinstall install "${versions[@]}"
apt-get "${opts[@]}" -y --no-install-recommends --no-remove --allow-downgrades --reinstall install "${versions[@]}"
dpkg --audit > /tmp/audit.txt
test ! -s /tmp/audit.txt
: > /tmp/verified.tsv
while IFS=$'\t' read -r pkg version; do
    test "$(dpkg-query -W -f='${Version}' "$pkg")" = "$version"
    test "$(dpkg-query -W -f='${db:Status-Status}' "$pkg")" = installed
    printf '%s\t%s\n' "$pkg" "$version" >> /tmp/verified.tsv
done < /input/expected.tsv
cmp /input/expected.tsv /tmp/verified.tsv
dpkg-query -W -f='${binary:Package}\t${Version}\n' > /tmp/all-installed.tsv
