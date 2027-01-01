#!/bin/bash
# Adapted from r98-debian-guest-runtime.sh and r98-signed-openssl-client.sh.
# Reuse an existing match first. Fetch only the pinned public Debian files.
set -euo pipefail
umask 077
export LC_ALL=C
cd "$1"
test "$(id -u)" != 0
case "$2" in
    stable) list=e9e0e1c75bca1a0ad7e6646f25e410050982c182d4600e8cebe773522c2e3aa0
        snapshot=https://snapshot.debian.org/archive/debian/20261227T000000Z; mirror=https://deb.debian.org/debian ;;
    security) list=57092e62f190627fb16aa6f94b6daf208bf759329f52df47700e30feb79baa21
        snapshot=https://snapshot.debian.org/archive/debian-security/20261003T000000Z; mirror=https://deb.debian.org/debian-security ;;
    *) exit 2 ;;
esac
export snapshot mirror
echo "$list  input/signed-downloads.tsv" | sha256sum --strict -c
mkdir -p packages traces
fetch_checked() {
    local h=$1 n=$2 p=$3 f prefix rc
    f=${p##*/}
    [[ $p =~ ^pool/(updates/)?main/[a-z0-9]+/[a-zA-Z0-9_.+-]+/[a-zA-Z0-9_.+~-]+$ ]]
    [[ $h =~ ^[0-9a-f]{64}$ && $n =~ ^[1-9][0-9]*$ && $n -le 56000000 ]]
    test ! -L "packages/$f"
    if test -f "packages/$f"; then
        test "$(stat -c %s "packages/$f")" = "$n"
        echo "$h  packages/$f" | sha256sum --strict -c --quiet
        echo "$f retained"
        return
    fi
    for prefix in "$mirror" "$snapshot"; do
        rc=0
        curl --proto '=https' --proto-redir '=https' -fsSL --connect-timeout 10 --retry 1 --max-time 100 \
             --max-filesize "$n" -w '%{http_code} %{size_download}\n' "$prefix/$p" -o "traces/$f.partial" >> "traces/$f.transfer" 2>&1 || rc=$?
        echo "$prefix $rc" >> "traces/$f.transfer"
        if test "$rc" = 0 && test "$(stat -c%s "traces/$f.partial")" = "$n" &&
           echo "$h  traces/$f.partial" | sha256sum --strict -c --quiet; then
            mv -n "traces/$f.partial" "packages/$f"
            echo "$h  packages/$f" | sha256sum --strict -c --quiet
            echo "$f verified"
            return
        fi
    done
    echo "$f failed"
    return 1
}
export -f fetch_checked
xargs -P 3 -n 3 bash -euc 'fetch_checked "$@"' -- < input/signed-downloads.tsv
