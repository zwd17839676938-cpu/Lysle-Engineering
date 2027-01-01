#!/bin/bash
# Isolated, read-only D04 cache reproducibility check. No distribution imports.
set -euo pipefail
umask 077
[[ "$#" = 3 || "$#" = 5 || ( "$#" = 6 && "$6" = matrix ) ]]
test "$(id -u)" -ne 0
phase=bytecode
report=$3
test ! -e "$report"
test ! -L "$report"
mkdir -m0700 "$report"
report=$(realpath "$report")
py=$(dirname "$(dirname "$(readlink -f "$(command -v python3)")")")
compiler=/python/bin/python3
if [[ "$#" -ge 5 ]]; then
    python3 -IB scripts/r98-d04-restore-python316.py "$4" "$5" > "$report/restored.json"
    py=$(realpath "$5")
    compiler=/python/bin/python3.12
fi
parent=$(readlink /proc/self/ns/net)
echo "$parent" > "$report/host.net"
base=(--ro-bind "$1" /project --ro-bind "$2" /upstream.whl
      --ro-bind manifests/r98-d04-picklescan-sources.tsv /pins.tsv --ro-bind scripts/r98-d04-picklescan-bytecode.py /inspect.py)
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
        for p in /project /pins.tsv /upstream.whl /python /inspect.py; do test ! -w "$p"; done
        shift
        exec "$@"
      ' _ "$phase" "$@" > "$report/$label.out" 2> "$report/$label.log" || rc=$?
    echo "$rc" > "$report/$label.exit"
    test "$(head -1 "$report/$label.log")" != "$parent"
    case "$label" in
        dis|pickletools) test "$rc" = 3 ;;
        *) if test "$rc" != 0; then exit "$rc"; fi ;;
    esac
}
if [[ "$#" = 6 ]]; then
    for context in dis pickletools both; do
        run_offline "$context" "$compiler" -IB /inspect.py "$context"
    done
    python3 -IB - "$report" <<'PY'
import json
from pathlib import Path
import sys
root = Path(sys.argv[1])
for name, missing in (("dis", ["api"]), ("pickletools", ["call_graph"]), ("both", [])):
    lines = [json.loads(line) for line in (root / (name + ".out")).read_bytes().splitlines()]
    summary = lines.pop()
    assert len(lines) == len({r["file"] for r in lines}) == 6
    assert summary["total"] == len(lines) and summary["context"] == name
    assert summary["compiler"] == "3.12.16" and summary["controls"] == 12
    assert all(r["wrong_time_refused"] and r["wrong_name_refused"] for r in lines)
    assert all(r["equal"] == (r["compiled"] == r["published"]) for r in lines)
    assert [Path(r["file"]).name.split(".")[0] for r in lines if not r["equal"]] == missing
    assert summary["byte_equal"] == 6 - len(missing)
    print(json.dumps(summary, sort_keys=True))
PY
else
    run_offline bytecode "$compiler" -IB /inspect.py
fi
