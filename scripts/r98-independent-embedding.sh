#!/bin/bash
# Isolated public-source build and synthetic training. No product integration.
set -euo pipefail
umask 077
test "$#" = 4
test "$(id -u)" -ne 0
mode=$1
archive=$(realpath "$2")
tree=$(realpath "$3")
out=$4
test ! -e "$out" && test ! -L "$out"
mkdir -m0700 "$out"
out=$(realpath "$out")
script=$(realpath scripts/r98-independent-embedding.py)
fixtures=$(realpath fixtures/r98-independent-embedding)
image=quay.io/pypa/manylinux_2_28_x86_64@sha256:a68affc83eb85ea2d53c3ae9a72166148da53633b0a0e78b09b4ada08d958f5e
readlink /proc/self/ns/net > "$out/host.net"
git rev-parse HEAD > "$out/commit"
sha256sum scripts/r98-independent-embedding.{py,sh} fixtures/r98-independent-embedding/*.tsv > "$out/inputs.sha256"

record() {
    local phase=$1 rc=0
    shift
    "$@" > "$out/$phase.json" 2> "$out/$phase.log" || rc=$?
    printf '%s\n' "$rc" > "$out/$phase.exit"
    if [[ $rc != 0 ]]; then tail -14 "$out/$phase.log" >&2; return "$rc"; fi
}

record source timeout 30s python3 -IB "$script" source "$archive" "$tree" "$out/source"
mkdir -m0700 "$out/bin" "$out/trained"
parent=$(cat "$out/host.net")
boundary='
    test "$(id -u)" -ne 0
    test "$(id -G | wc -w)" = 1
    test "$(readlink /proc/self/ns/net)" != "$R98_PARENT_NET"
    test "$(wc -l </proc/net/dev)" = 3
    grep -Eq "^[[:space:]]*lo:" /proc/net/dev
    test "$(grep -Ec "^Cap(Inh|Prm|Eff|Bnd|Amb):[[:space:]]+0+$" /proc/self/status)" = 5
    grep -Eq "^NoNewPrivs:[[:space:]]+1$" /proc/self/status
    test ! -w /upstream && test ! -w /fixtures && test ! -w /trial.py
    { readlink /proc/self/ns/net; id; cat /proc/net/dev;
      grep -E "^(Cap|NoNewPrivs:)" /proc/self/status; } >&2
    if test -d /opt/python/cp312-cp312/bin; then
        export PATH=/opt/python/cp312-cp312/bin:/usr/bin:/bin
        for toolchain in /opt/rh/gcc-toolset-*/enable; do
            if test -f "$toolchain"; then source "$toolchain"; break; fi
        done
    fi
    exec "$@"
'

isolate() {
    local phase=$1
    shift
    local workbind trainbind
    case "$phase" in
        build) workbind=rw; trainbind=ro ;;
        train) workbind=ro; trainbind=rw ;;
        evaluate) workbind=ro; trainbind=ro ;;
        *) return 2 ;;
    esac
    if [[ $mode == local ]]; then
        local mount_build=--ro-bind mount_train=--ro-bind
        [[ $workbind == ro ]] || mount_build=--bind
        [[ $trainbind == ro ]] || mount_train=--bind
        timeout --kill-after=4s 130s prlimit --as=1800000000 --cpu=105 --nofile=192 --core=0 -- \
            unshare --map-current-user --net -- \
            bwrap --clearenv --die-with-parent --new-session --unshare-all --share-net --cap-drop ALL \
              --setenv R98_PARENT_NET "$parent" --setenv PATH /usr/bin:/bin --setenv LC_ALL C.UTF-8 \
              --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
              --ro-bind "$out/source" /upstream --ro-bind "$fixtures" /fixtures --ro-bind "$script" /trial.py \
              "$mount_build" "$out/bin" /binout "$mount_train" "$out/trained" /trained \
              --tmpfs /tmp --proc /proc --dev /dev --chdir /tmp \
              -- /bin/bash -euc "$boundary" _ "$@"
    elif [[ $mode == hosted && $RUNNER_ENVIRONMENT == github-hosted ]]; then
        timeout --kill-after=5s 160s docker run --rm --pull never --network none --read-only \
          --user "$(id -u):$(id -g)" --cap-drop ALL --security-opt no-new-privileges \
          --memory 1200m --cpus 2 --pids-limit 128 --ulimit core=0 \
          --tmpfs /tmp:rw,nosuid,nodev,size=192m --workdir /tmp \
          -e "R98_PARENT_NET=$parent" -e LC_ALL=C.UTF-8 \
          -v "$out/source:/upstream:ro" -v "$fixtures:/fixtures:ro" -v "$script:/trial.py:ro" \
          -v "$out/bin:/binout:$workbind" -v "$out/trained:/trained:$trainbind" \
          --entrypoint /bin/bash "$image" -euc "$boundary" _ "$@"
    else
        return 2
    fi
}

record build isolate build /bin/bash -euc '
    test -w /binout && test ! -w /trained
    cp -R /upstream /tmp/build
    cd /tmp/build
    g++ --version
    make --version
    python3 --version
    make -j2 fasttext CXX=g++ CXXFLAGS="-pthread -std=c++11 -O2 -DNDEBUG"
    cp fasttext /binout/fasttext
    chmod 0500 /binout/fasttext
    sha256sum /binout/fasttext
'
record train isolate train /bin/bash -euc '
    test ! -w /binout && test -w /trained
    exec python3 -IB /trial.py train /binout/fasttext /fixtures /trained
'
record evaluate isolate evaluate /bin/bash -euc '
    test ! -w /binout && test ! -w /trained
    exec python3 -IB /trial.py evaluate /binout/fasttext /fixtures /trained
'
record controls isolate evaluate /bin/bash -euc '
    test ! -w /trained
    mkdir /tmp/test
    cp /trained/train.json /tmp/test/
    check_refusal() {
        local label=$1 rc=0
        python3 -IB /trial.py evaluate /binout/fasttext /fixtures /tmp/test \
            > "/tmp/$label.out" 2> "/tmp/$label.log" || rc=$?
        test "$rc" = 1 && test ! -s "/tmp/$label.out"
        printf "%s exit=%s\n" "$label" "$rc"
    }
    check_refusal missing-weight
    cp /trained/candidate.bin /tmp/test/
    printf X | dd status=none of=/tmp/test/candidate.bin bs=1 seek=0 conv=notrunc
    check_refusal altered-weight
    grep -Fq "digest or length mismatch: candidate.bin" /tmp/altered-weight.log
'
cat "$out/evaluate.json"
