#!/bin/bash
# R98 D04 private Setuptools comparison. Adapted from r98-d04-private-bytecode.sh.
set -euo pipefail
umask 077
test "$#" = 4
test "$(id -u)" -ne 0
py=$(realpath "$3")
new=$4
test ! -e "$new" && test ! -L "$new"
mkdir -m0700 "$new"
root=$(realpath "$new")
script=scripts/r98-d04-packageurl.py
test "$(sha256sum "$py/bin/python3.12" | cut -d ' ' -f 1)" = 869ff4b1d2d51e48d4b8cbba2decabccf5a4dc1c57c3890079dd486070eb6dff
report="$root/report"
mkdir -m0700 "$report"
git rev-parse HEAD > "$report/commit"
sha256sum "$script" "$0" > "$report/scripts.sha256"
parent=$(readlink /proc/self/ns/net)
echo "$parent" > "$report/host.net"

record() {
    local label=$1 rc=0
    shift
    "$@" > "$report/$label.out" 2> "$report/$label.log" || rc=$?
    echo "$rc" > "$report/$label.exit"
    test "$rc" = 0 || exit "$rc"
}
record prepare timeout 90s python3 -IB "$script" prepare "$1" "$2" "$root/stage"
for mode in unchanged notices; do
    mkdir -m0700 "$report/$mode"
    record "$mode" timeout --kill-after=3s 100s prlimit --as=2147483648 --cpu=65 --core=0 --nofile=192 -- \
        unshare --map-current-user --net -- \
        bwrap --clearenv --die-with-parent --new-session --unshare-all --share-net --cap-drop ALL \
        --setenv PARENT_NET "$parent" --setenv PATH /python/bin:/usr/sbin:/usr/bin:/bin \
        --setenv HOME /tmp --setenv LC_ALL C.UTF-8 --setenv PYTHONDONTWRITEBYTECODE 1 \
        --setenv TZ UTC --setenv PIP_NO_INDEX 1 --setenv PIP_DISABLE_PIP_VERSION_CHECK 1 \
        --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
        --ro-bind "$py" /python --ro-bind "$root/stage/project" /project \
        --ro-bind "$root/stage/backend" /backend --ro-bind "$script" /build.py \
        --bind "$report/$mode" /out --dev /dev --proc /proc --tmpfs /tmp --chdir /tmp \
        -- /bin/bash -euc '
            {
                readlink /proc/self/ns/net
                id
                ip -o link show
                grep -E "^(Cap|NoNewPrivs:)" /proc/self/status
            } >&2
            test "$(readlink /proc/self/ns/net)" != "$PARENT_NET"
            test "$(id -u)" -ne 0
            test "$(id -G | wc -w)" = 1
            test "$(ip -o link show | wc -l)" = 1
            ip -o link show | grep -q "^1: lo: .*state DOWN"
            test "$(grep -Ec "^Cap(Inh|Prm|Eff|Bnd|Amb):[[:space:]]+0+$" /proc/self/status)" = 5
            grep -Eq "^NoNewPrivs:[[:space:]]+1$" /proc/self/status
            for p in /project /backend /python /build.py; do test ! -w "$p"; done
            test -w /out
            exec /python/bin/python3.12 -IBS /build.py "$1"
        ' _ "$mode"
    test "$(head -1 "$report/$mode.log")" != "$parent"
done
record verify timeout 60s python3 -IB "$script" verify "$root/stage" "$report"
cat "$report/verify.out"
