#!/bin/bash
# Adapt the R98 historical manylinux rebuild to the upstream PyO3 wheel job.
# Only previously locked public inputs. All service authentication ends before this step.
set -euo pipefail
umask 077
test "$(id -u)" != 0
out=$PWD/report
src=$WORK/source
cache=$WORK/home/.cargo/registry
project=/home/runner/work/modelaudit/modelaudit/packages/modelaudit-picklescan
registry=index.crates.io-1949cf8c6b5b557f
image=quay.io/pypa/manylinux_2_28_x86_64@sha256:a68affc83eb85ea2d53c3ae9a72166148da53633b0a0e78b09b4ada08d958f5e
product=scripts/r98-d04-picklescan-product.py
audit=scripts/r98-d04-picklescan-sources.py
test "$WORK" != "$HOME"
test -z "${GH_TOKEN:-}${GITHUB_TOKEN:-}"
case "$1" in
  prepare)
    test "$#" = 1
    echo "f425a5e61da0e5fcdd625c2cf14f745c64fb3e6ece2c39b6c4b57bb35561423b  $WORK/input.zip" | sha256sum --strict -c
    test "$(stat -c %s "$WORK/input.zip")" = 14585076
    unzip -q "$WORK/input.zip" -d "$src"
    test "$(cat "$src/commit.txt")" = 6e493604c9359e2f4a6e909b1a92f29fbb407dd1
    test "$(cat "$src/check.exit")" = 0 && test "$(cat "$src/cargo-fetch.exit")" = 0 || exit 1
    (cd "$src"; sha256sum --strict -c SHA256SUMS) > "$out/inputs.log"
    test "$(wc -l < "$out/inputs.log")" = 72
    python3 -IB "$audit" crates "$src/project" "$src/crates" > "$out/crate-check.json"
    cmp "$src/crate-check.json" "$out/crate-check.json"
    mkdir -p "$cache/index/$registry" "$cache/cache/$registry"
    cp "$src/index/config.json" "$cache/index/$registry/config.json"
    cp -R "$src/index/packages" "$cache/index/$registry/.cache"
    cp "$src"/crates/*.crate "$cache/cache/$registry/"
    mkdir "$WORK/bin" "$WORK/target" "$WORK/dist" "$src/project/target" "$src/project/dist"
    # Only the public release observed in the original job. Never select latest.
    archive=maturin-x86_64-unknown-linux-musl.tar.gz
    curl -q -fsSL --proto '=https' --proto-redir '=https' --connect-timeout 10 --retry 1 \
      --retry-max-time 120 --max-time 85 --max-filesize 10440643 \
      "https://github.com/PyO3/maturin/releases/download/v1.16.0/$archive" -o "$WORK/$archive"
    echo "804add817bf3b8a3760324ace2e2c39c345f7a99b3ace1296aeed1abc3a1d8c4  $WORK/$archive" | sha256sum --strict -c
    cp "$WORK/$archive" "$out/"
    python3 -IB "$product" tools "$src" "$WORK/$archive" "$WORK/bin" > "$out/tool-digests.json"
    compiler=$(rustup which rustc)
    test -x "$compiler"
    toolchain=$(dirname "$(dirname "$(realpath "$compiler")")")
    [[ "$toolchain" =~ /toolchains/[A-Za-z0-9._-]+-x86_64-unknown-linux-gnu$ ]]
    "$compiler" -vV > "$out/runner-rustc.txt"
    grep -Fxq 'commit-hash: 20ddd01716a87c0fcf06ae4752d85a4abc15bcdf' "$out/runner-rustc.txt"
    grep -Fxq 'release: 1.100.1' "$out/runner-rustc.txt"
    # Mount the compiler distribution only, never the runner home, Docker socket or checkout.
    echo "$toolchain" > "$WORK/toolchain"
    (cd "$toolchain"; sha256sum bin/rustc lib/librustc_driver-*.so lib/rustlib/x86_64-unknown-linux-gnu/lib/*.rlib) \
      > "$out/runner-rust-libraries.txt"
    printf '%s\n' "$image" > "$out/image.txt"
    timeout 420s docker pull "$image" > "$out/pull.log" 2>&1 || { tail -8 "$out/pull.log"; exit 1; }
    docker image inspect "$image" --format '{{json .RepoDigests}}' > "$out/repo-digests.json"
    jq -e --arg ref "$image" 'index($ref) != null' "$out/repo-digests.json"
    docker image inspect "$image" --format '{{.Id}} {{.Os}} {{.Architecture}}' > "$out/image-id.txt"
    ;;
  build)
    test "$#" = 1
    toolchain=$(cat "$WORK/toolchain")
    test "$(cat "$out/image.txt")" = "$image"
    # The /root path in the upstream compiled strings is an empty staging home in
    # this disposable container, owned by the unprivileged build UID.
    rc=0
    timeout --kill-after=10s 540s docker run --rm --pull never --network none --read-only \
      --cap-drop ALL --security-opt no-new-privileges --user "$(id -u):$(id -g)" \
      --cpus 2 --memory 4g --memory-swap 4g --pids-limit 256 \
      --tmpfs /tmp:rw,nosuid,nodev,size=384m --entrypoint /bin/bash \
      --mount "type=bind,source=$toolchain,target=/toolchain,readonly" \
      --mount "type=bind,source=$WORK/bin,target=/tools,readonly" \
      --mount "type=bind,source=$WORK/home,target=/root" \
      --mount "type=bind,source=$src/project,target=$project,readonly" \
      --mount "type=bind,source=$WORK/target,target=$project/target" \
      --mount "type=bind,source=$WORK/dist,target=$project/dist" \
      --workdir "$project" --env HOME=/root --env CARGO_HOME=/root/.cargo \
      --env CARGO_INCREMENTAL=0 --env CARGO_NET_OFFLINE=true --env CARGO_BUILD_JOBS=2 \
      --env PYTHONDONTWRITEBYTECODE=1 --env PYTHONNOUSERSITE=1 "$image" -euc '
        set -o pipefail
        ulimit -c 0
        export PATH="/tools:/toolchain/bin:$PATH"
        id
        test "$(id -u)" != 0
        grep -E "^(Cap|NoNewPrivs:)" /proc/self/status
        test "$(grep -Ec "^Cap(Inh|Prm|Eff|Bnd|Amb):[[:space:]]+0+$" /proc/self/status)" = 5
        grep -Eq "^NoNewPrivs:[[:space:]]+1$" /proc/self/status
        cat /proc/net/dev
        test "$(tail -n +3 /proc/net/dev | cut -d: -f1 | tr -d "[:space:]")" = lo
        for p in /tools /toolchain "$PWD" Cargo.lock Cargo.toml; do test ! -w "$p"; done
        for p in dist target "$CARGO_HOME"; do test -w "$p"; done
        rustc -vV
        cargo -Vv
        maturin --version
        test "$(maturin --version)" = "maturin 1.16.0"
        rustc -vV | grep -Fx "commit-hash: 20ddd01716a87c0fcf06ae4752d85a4abc15bcdf"
        cargo -Vv | grep -Fx "commit-hash: 3acc79c0c841844675bc53a605922dbfc441e750"
        command -v python3
        python3 -IB --version
        gcc --version
        ld --version
        for t in rustc cargo maturin python3 gcc ld; do sha256sum "$(readlink -f "$(command -v "$t")")"; done
        cargo metadata --format-version=1 --frozen --features extension-module,abi3 > target/metadata.json
        echo "Starting frozen public wheel"
        maturin build --manylinux 2_28 --release --frozen --out dist
        echo "Finished frozen public wheel"
      ' > "$out/build.log" 2>&1 || rc=$?
    printf '%s\n' "$rc" > "$out/build.exit"
    tail -18 "$out/build.log"
    test "$rc" = 0 || exit "$rc"
    test -f "$WORK/target/metadata.json"
    test ! -L "$WORK/target/metadata.json"
    jq -e '.packages | length == 15' "$WORK/target/metadata.json"
    jq -S '{packages: [.packages[] | {name,version,license,source}], nodes: [.resolve.nodes[] | {id,features}]}' \
      "$WORK/target/metadata.json" > "$out/resolved.json"
    name=modelaudit_picklescan-0.2.1-cp310-abi3-manylinux_2_28_x86_64.whl
    test -f "$WORK/dist/$name"
    test ! -L "$WORK/dist/$name"
    test "$(stat -c%s "$WORK/dist/$name")" -lt 8000000
    cp "$WORK/dist/$name" "$out/"
    (cd "$src"; sha256sum --strict --quiet -c SHA256SUMS)
    ;;
  compare)
    name=modelaudit_picklescan-0.2.1-cp310-abi3-manylinux_2_28_x86_64.whl
    rc=0
    python3 -IB "$product" product "$src/project" "$out/$name" "$out/native-result.so" > "$out/product.json" || rc=$?
    echo "$rc" > "$out/product.exit"
    cat "$out/product.json"
    exit "$rc"
    ;;
  *) exit 2 ;;
esac
