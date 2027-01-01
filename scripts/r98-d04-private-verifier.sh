#!/bin/bash
# Private verification only. Use the 29 recovered, hash-locked verifier wheels.
# install|verify ROOT NEW_REPORT WHEELS
# controls|observe|bundles ROOT NEW_REPORT DIST_ROOT PROOF_DIRECTORY
set -euo pipefail
umask 077
phase=$1
work=$(realpath "$2")
report=$3
test "$(id -u)" -ne 0
test "$(stat -c '%u:%a' "$work")" = "$(id -u):700"
test ! -e "$report"
test ! -L "$report"
mkdir -m0700 "$report"
report=$(realpath "$report")
py=$(dirname "$(dirname "$(readlink -f "$(command -v python3)")")")
lock=manifests/r98-d04-verifier-requirements.txt
echo "e1dad6a3f7bd2a159cb4dd294ba0561e7936a7d93997cc2bb7272a3246a10d37  $lock" | sha256sum --strict -c
parent=$(readlink /proc/self/ns/net)
echo "$parent" > "$report/host.net"
case "$phase" in
    install)
        test "$#" = 4
        mkdir -m0700 "$work/env"
        base=(--bind "$work/env" /env --ro-bind "$lock" /requirements.txt --ro-bind "$4" /wheels)
        ;;
    verify)
        test "$#" = 4
        base=(--ro-bind "$work/env" /env --ro-bind "$4" /wheels)
        ;;
    bundles)
        test "$#" = 5
        base=(--ro-bind "$work/env" /env --ro-bind "$4/wheels" /wheels --ro-bind "$4/sdists" /sdists
              --ro-bind "$5" /proofs --ro-bind scripts/r98-d04-verify-build-bundles.py /inspect.py
              --ro-bind manifests/r98-d04-public-bundle-subjects.tsv /pairs.tsv
              --ro-bind manifests/r98-d04-build-workflows.tsv /publishers.tsv)
        ;;
    controls|observe)
        test "$#" = 5
        base=(--ro-bind "$work/env" /env --ro-bind "$4/wheels" /wheels --ro-bind "$4/sdists" /sdists
              --ro-bind "$5" /proofs --ro-bind scripts/r98-d04-verify-distributions.py /inspect.py
              --ro-bind manifests/r98-d04-onnx-inspection.tsv /pairs.tsv
              --ro-bind manifests/r98-d04-publisher-repositories.tsv /publishers.tsv)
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
        if test "$1" != install; then test ! -w /env; fi
        if test -e /proofs; then
            for p in /sdists /proofs /pairs.tsv /publishers.tsv /inspect.py; do test ! -w "$p"; done
        fi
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
        test "$(wc -l < "$report/freeze.out")" = 29
        run_offline version /env/bin/python -IB -m pypi_attestations --version
        ;;
    controls|observe|bundles)
        run_offline "$phase" /env/bin/python -IB /inspect.py "$phase"
        ;;
esac
