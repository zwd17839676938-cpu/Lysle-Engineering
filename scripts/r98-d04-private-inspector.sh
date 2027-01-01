#!/bin/bash
# Adapted from r98-d-onnx-offline.sh and r98-d04-private-tool-sandbox.sh.
# install|verify  PRIVATE_ROOT  NEW_REPORT  WHEELS  MODELAUDIT_SDIST
# Install and verification never receive any model data.
set -euo pipefail
umask 077
phase=$1
work=$(realpath "$2")
report=$3
wheels=$(realpath "$4")
source=$(realpath "$5")
test "$(id -u)" != 0
test "$(stat -c '%u:%a' "$work")" = "$(id -u):700"
test ! -L "$3"
test ! -e "$report"
mkdir -m0700 "$report"
report=$(realpath "$report")
py=$(dirname "$(dirname "$(readlink -f "$(command -v python3)")")")
lock=manifests/r98-d04-onnx-inspection.tsv
echo "2705586897ae4a01160191eab9f388bcabb158942d2d373600a4a0f4e6e49aab  $lock" | sha256sum --strict -c
test "${source##*/}" = modelaudit-0.3.3.tar.gz
parent=$(readlink /proc/self/ns/net)
echo "$parent" > "$report/host.net"
base=(--ro-bind "$wheels" /wheels)
case "$phase" in
    install)
        mkdir -m0700 "$work/env"
        awk -F '\t' '{print $1 "==" $2 " --hash=sha256:" $5}' "$lock" > "$report/requirements.txt"
        test "$(wc -l < "$report/requirements.txt")" = 83
        base+=(--bind "$work/env" /env --ro-bind "$report/requirements.txt" /requirements.txt)
        ;;
    verify)
        test -d "$work/env" && test ! -L "$work/env"
        base+=(--ro-bind "$work/env" /env --ro-bind "$source" "/${source##*/}"
               --ro-bind "$work/installed.json" /installed.json)
        for p in "$lock" manifests/r98-d02-modelaudit-program.tsv scripts/r98-d04-{onnx-archives,inspection-modules}.py; do
            base+=(--ro-bind "$p" "/$p")
        done
        ;;
    *) exit 2 ;;
esac
run_offline() {
    local label=$1 rc=0
    shift
    timeout --kill-after=4s 180s prlimit --as=3221225472 --cpu=130 --nofile=160 --core=0 -- \
    unshare --map-current-user --net -- \
    bwrap --clearenv --die-with-parent --new-session --unshare-all --share-net --cap-drop ALL \
      --setenv PARENT_NET "$parent" --setenv PATH /python/bin:/usr/sbin:/usr/bin:/bin \
      --setenv HOME /tmp --setenv LC_ALL C.UTF-8 --setenv PYTHONDONTWRITEBYTECODE 1 \
      --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
      --ro-bind "$py" /python --dev /dev --proc /proc --tmpfs /tmp "${base[@]}" --chdir /tmp \
      -- /bin/bash -euc '
        {
            readlink /proc/self/ns/net
            id
            ip -o link show
            grep -E "^(Cap|NoNewPrivs:)" /proc/self/status
        } >&2
        test "$(readlink /proc/self/ns/net)" != "$PARENT_NET"
        test "$(id -u)" -ne 0
        test "$(id -G | wc -w)" -eq 1
        test "$(ip -o link show | wc -l)" = 1
        ip -o link show | grep -q "^1: lo: .*state DOWN"
        test "$(grep -Ec "^Cap(Inh|Prm|Eff|Bnd|Amb):[[:space:]]+0+$" /proc/self/status)" = 5
        grep -Eq "^NoNewPrivs:[[:space:]]+1$" /proc/self/status
        test ! -w /wheels && test ! -w /python || exit 43
        if test "$1" = verify; then test ! -w /env; fi
        shift
        exec "$@"
      ' _ "$phase" "$@" > "$report/$label.out" 2> "$report/$label.log" || rc=$?
    echo "$rc" > "$report/$label.exit"
    if test "$rc" != 0; then exit "$rc"; fi
    test "$(head -1 "$report/$label.log")" != "$parent"
}
pip=(/python/bin/python3 -IB -m pip --isolated --disable-pip-version-check --python /env/bin/python)
case "$phase" in
    install)
        run_offline create /python/bin/python3 -IB -m venv --copies --without-pip /env
        run_offline install "${pip[@]}" install --quiet --no-cache-dir --no-compile --no-index \
            --only-binary=:all: --find-links /wheels --require-hashes --report - -r /requirements.txt
        test ! -e "$work/installed.json"
        test ! -L "$work/installed.json"
        (set -C; cat "$report/install.out" > "$work/installed.json")
        ;;
    verify)
        run_offline check "${pip[@]}" check
        run_offline freeze "${pip[@]}" freeze --all
        test "$(wc -l < "$report/freeze.out")" = 83
        run_offline compare /env/bin/python -IB /scripts/r98-d04-inspection-modules.py \
            /wheels "/${source##*/}" /installed.json
        ;;
esac
