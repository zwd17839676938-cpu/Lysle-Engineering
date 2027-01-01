#!/bin/bash
# D03 private comparison. The environment is the verified D04 installation.
# controls ENV NEW_REPORT
# observe ENV NEW_REPORT VERIFIED_EMBEDDING_DIRECTORY
set -euo pipefail
umask 077
phase=$1
test "$(id -u)" -ne 0
test ! -L "$2" && test -d "$2" || exit 2
venv=$(realpath "$2")
report=$3
test ! -e "$report"
test ! -L "$report"
mkdir -m0700 "$report"
report=$(realpath "$report")
py=$(dirname "$(dirname "$(readlink -f "$(command -v python3)")")")
parent=$(readlink /proc/self/ns/net)
echo "$parent" > "$report/host.net"
base=(--ro-bind "$venv" /env --ro-bind scripts/r98-d03-bert-contract.py /inspect.py)
case "$phase" in
    controls) test "$#" = 3 ;;
    observe)
        test "$#" = 4
        test -d "$4"
        test ! -L "$4"
        for p in config.json tokenizer.json tokenizer_config.json special_tokens_map.json vocab.txt \
                 onnx/model_quantized.onnx; do
            test -f "$4/$p"
            test ! -L "$4/$p"
            base+=(--ro-bind "$4/$p" "/input/$p")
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
      --setenv HF_HUB_OFFLINE 1 --setenv OMP_NUM_THREADS 1 --setenv OPENBLAS_NUM_THREADS 1 \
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
        for p in /env /python /inspect.py; do test ! -w "$p"; done
        if test "$1" = controls; then
            test ! -e /input
        else
            test "$(find /input -type f | wc -l)" = 6
            for p in /input/*.json /input/vocab.txt /input/onnx/model_quantized.onnx; do
                test -f "$p"
                test ! -w "$p"
            done
        fi
        shift
        exec "$@"
      ' _ "$phase" "$@" > "$report/$label.out" 2> "$report/$label.log" || rc=$?
    echo "$rc" > "$report/$label.exit"
    if test "$rc" != 0; then exit "$rc"; fi
    test "$(head -1 "$report/$label.log")" != "$parent"
}
run_offline "$phase" /env/bin/python -IB /inspect.py "$phase"
