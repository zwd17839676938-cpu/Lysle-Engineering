#!/bin/bash
# R98 D03 unshare/setpriv wrapper and D06 dedicated fixture user.
# Run only on the disposable Ubuntu Actions runner. No input is a command.
set -euo pipefail
test "$RUNNER_ENVIRONMENT" = github-hosted
root=$1 report=$2 phase=$3
cd "$root"
if [[ $phase == prepare ]]; then
    sudo useradd --system --no-create-home --shell /usr/sbin/nologin r98inspect
    sudo useradd --system --no-create-home --shell /usr/sbin/nologin r98install
fi
uid=$(id -u r98inspect) gid=$(id -g r98inspect)
builder=$(id -u r98install)
test "$uid" -ne 0 && test "$uid" -ne 65534 && test "$builder" -ne 0 && test "$builder" -ne "$uid" || exit 40
readlink /proc/self/ns/net > "$report/$phase-host.txt"

isolated_check() {
    local label=$1 account=$2 rc=0
    shift 2
    sudo unshare --net --fork setpriv --reuid="$account" --regid="$(id -g "$account")" \
        --clear-groups --no-new-privs --bounding-set=-all \
        env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin HOME=/nonexistent LC_ALL=C.UTF-8 \
        OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 HF_HUB_OFFLINE=1 \
        timeout --kill-after=5s 150s bash -euc '
            ulimit -v 3145728
            ulimit -n 128
            ulimit -c 0
            test "$(id -u)" = "$1"
            test "$(id -G | wc -w)" -eq 1
            test "$(ip -o link show | wc -l)" = 1
            ip -o link show | grep -q "^1: lo: .*state DOWN"
            test "$(grep -Ec "^Cap(Inh|Prm|Eff|Bnd|Amb):[[:space:]]+0+$" /proc/self/status)" = 5
            grep -Eq "^NoNewPrivs:[[:space:]]+1$" /proc/self/status
            test ! -w "$PWD"
            if [[ "$2" == inspect ]]; then
                test ! -w venv
                test ! -w tools
                test ! -w wheels
                if [[ -e model.onnx ]]; then test ! -w model.onnx; fi
            fi
            { readlink /proc/self/ns/net; id; ip -o link show; grep -E "^(Cap|NoNewPrivs:)" /proc/self/status; } >&2
            shift 2
            exec "$@"
        ' _ "$(id -u "$account")" "$([[ $account == r98inspect ]] && echo inspect || echo install)" "$@" \
        > "$report/$label.txt" 2> "$report/$label.log" || rc=$?
    printf '%s\n' "$rc" > "$report/$label.exit"
    head -n 9 "$report/$label.log" > "$report/$label-boundary.txt"
    grep -Eq '^net:\[[0-9]+\]$' "$report/$label-boundary.txt"
    grep -Eq '^uid=[1-9][0-9]+' "$report/$label-boundary.txt"
    test "$(head -1 "$report/$label-boundary.txt")" != "$(cat "$report/$phase-host.txt")"
    case "$label" in
        reject-root|reject-nested)
            test "$rc" = 1
            grep -Fxq 'RuntimeError: unknown protobuf field' "$report/$label.log" ;;
        *)
            if [[ $rc != 0 ]]; then tail -n 10 "$report/$label.log" >&2; exit "$rc"; fi ;;
    esac
}

python="$root/venv/bin/python"
wire="$root/tools/r98-d03-onnx-wire.py"
scanner="$root/tools/r98-d02-onnx-inspection.py"
case "$phase" in
    prepare)
        chmod 0755 "$root"
        chmod -R a+rX,go-w wheels tools
        cp "$report/requirements.txt" requirements.txt
        chmod 0444 requirements.txt
        python3 -m venv --copies venv
        sudo chown -R --no-dereference "$builder" venv
        isolated_check install r98install "$python" -IB -m pip --isolated --disable-pip-version-check \
            install --no-cache-dir --no-compile --no-index --only-binary=:all: --find-links wheels \
            --require-hashes -r requirements.txt
        sudo chmod -R a+rX,go-w venv
        isolated_check dependencies r98inspect "$python" -IB -m pip --isolated --disable-pip-version-check check
        isolated_check installed r98inspect "$python" -IB -m pip --isolated --disable-pip-version-check freeze --all
        sudo install -d -m0700 -o "$uid" -g "$gid" "$root/fixture"
        isolated_check external r98inspect "$python" -IB "$wire" fixture "$root/fixture"
        for kind in root nested; do
            isolated_check "reject-$kind" r98inspect "$python" -IB "$wire" control "$root/fixture/$kind.onnx"
        done
        isolated_check controls r98inspect "$python" -IB "$scanner" controls "$root/fixture"
        jq -es 'map(.case)==["relu","unsupported","custom","missing","root","nested"]' "$report/controls.txt"
        ;;
    observe)
        sha256sum --strict -c "$report/model.sha256"
        isolated_check static r98inspect "$python" -IB "$wire" observe "$root/model.onnx"
        isolated_check scanner r98inspect "$python" -IB "$scanner" observe "$root/model.onnx"
        sha256sum --strict -c "$report/model.sha256"
        jq -e '.inference==false and .admission==false and .unknown_bytes==0' "$report/static.txt"
        jq -e '.inference==false and .admission==false and .scanned==22972370' "$report/scanner.txt"
        ;;
    *) exit 41 ;;
esac
