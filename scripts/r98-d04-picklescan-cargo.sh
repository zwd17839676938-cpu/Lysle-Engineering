#!/bin/bash
# Use public release inputs only. Keep the sparse cache needed for cargo --frozen.
# No build, registry login, test binary or model invocation in this job.
set -euo pipefail
umask 077
test "$(id -u)" != 0
root=$PWD
out=$root/report
work=$(mktemp -d "$RUNNER_TEMP/r98-cargo.XXXXXXXX")
src=$out/project
mkdir -m0700 "$src" "$out/crates" "$out/index" "$work/home" "$work/cache" "$work/bin"
lock=manifests/r98-d04-picklescan-sources.tsv
deps=manifests/r98-d04-picklescan-crates.tsv
audit=scripts/r98-d04-picklescan-sources.py
echo "a68b97c200185a336b0fca0c9f904d8efef2505bad5ad29c5569317884400f84  $lock" | sha256sum --strict -c
echo "78c1e6d4d91792b9330aa5ad912cf316936937824391ed4fd6648cbcf48297b1  $deps" | sha256sum --strict -c
cp "$lock" "$deps" "$out/"
fetch() {
    local url=$1 path=$2 limit=$3 digest=$4
    test ! -e "$path"
    mkdir -p "$(dirname "$path")"
    curl -q -fsS --proto '=https' --connect-timeout 10 --max-time 60 --retry 1 --retry-max-time 85 \
        --max-filesize "$limit" -o "$path" "$url"
    echo "$digest  $path" | sha256sum --strict --quiet -c
}
base=https://raw.githubusercontent.com/promptfoo/modelaudit/86c4ba1f4d9ac33e504f2e057f703c72da41634d
fetch "$base/LICENSE" "$out/LICENSE" 1072 883be3f9d75f3b746d26eae419c112faf79cd17f7ca3bd5c446fd32939ee973c
test "$(git hash-object -- "$out/LICENSE")" = 7f8e353322414cd84875dc45909466ca4fc6488d
echo 'c392dfa9dd5075fab168868b80da7d265a35d683b062b3cd9f2484f2069664e9  upstream/r98-d/modelaudit/LICENSE' | sha256sum --strict -c
python3 -IB - "$out/LICENSE" <<'PY'
from pathlib import Path
import sys
raw = Path(sys.argv[1]).read_bytes()
assert raw.endswith(b" ") and raw[:-1] + b"\n" == Path("upstream/r98-d/modelaudit/LICENSE").read_bytes()
PY
while IFS=$'\t' read -r name blob size digest; do
    [[ "$name" =~ ^(Cargo\.(toml|lock)|pyproject\.toml|README\.md|rust/src/[a-z_]+\.rs|src/modelaudit_picklescan/([a-z_]+\.py|py\.typed))$ ]]
    [[ "$size" =~ ^[1-9][0-9]*$ && "$size" -le 1000000 ]]
    fetch "$base/packages/modelaudit-picklescan/$name" "$src/$name" "$size" "$digest"
    test "$(git hash-object -- "$src/$name")" = "$blob"
done < "$lock"
python3 -IB "$audit" sources "$src" > "$out/source-check.json"
dist=https://static.rust-lang.org/dist
fetch "$dist/channel-rust-1.100.1.toml" "$out/channel-rust-1.100.1.toml" 893976 \
    5b7037aed7436905b9c8ebc5af92554df9e045408a294a8f08f216ff7687d273
package=cargo-1.100.1-x86_64-unknown-linux-gnu
fetch "$dist/2026-11-27/$package.tar.xz" "$out/$package.tar.xz" 25000000 \
    f0a81f7ea2e3238e85fadb3b9f5bc03111ed368697a04dd350567f6ed836d638
python3 -IB - "$out/$package.tar.xz" "$package/cargo/bin/cargo" "$work/bin/cargo" <<'PY'
import sys, tarfile
with tarfile.open(sys.argv[1], "r:xz") as t:
    member, = [m for m in t if m.name == sys.argv[2]]
    assert member.isfile() and 1000000 < member.size < 100000000
    with open(sys.argv[3], "xb") as f:
        assert f.write(t.extractfile(member).read()) == member.size
PY
chmod 0500 "$work/bin/cargo"
"$work/bin/cargo" -Vv > "$out/cargo-version.txt"
grep -Fq 3acc79c0c841844675bc53a605922dbfc441e750 "$out/cargo-version.txt"
sha256sum < "$work/bin/cargo" > "$out/cargo-sha256.txt"
compiler=$(rustup which rustc)
"$compiler" -vV > "$out/fetch-host-compiler.txt"
# Cargo fetch may query the runner's rustc for host capabilities. No build is requested.
cd "$work"
cargo=(env -i HOME="$work/home" CARGO_HOME="$work/cache" PATH=/usr/bin:/bin RUSTC="$compiler"
       CARGO_NET_RETRY=1 CARGO_HTTP_TIMEOUT=30 CARGO_REGISTRIES_CRATES_IO_PROTOCOL=sparse
       "$work/bin/cargo")
rc=0
timeout 180s "${cargo[@]}" fetch --manifest-path "$src/Cargo.toml" --locked \
    > "$out/cargo-fetch.stdout" 2> "$out/cargo-fetch.stderr" || rc=$?
echo "$rc" > "$out/cargo-fetch.exit"
if [[ "$rc" != 0 ]]; then tail -12 "$out/cargo-fetch.stderr"; exit "$rc"; fi
registry=index.crates.io-1949cf8c6b5b557f
cache="$work/cache/registry/cache/$registry"
index="$work/cache/registry/index/$registry"
test "$(find "$cache" -name '*.crate' -type f | wc -l)" = 14
cp "$index/config.json" "$out/index/config.json"
cp -R "$index/.cache" "$out/index/packages"
test "$(find "$out/index/packages" -type f | wc -l)" = 14
test -z "$(find "$out/index" ! -type d ! -type f -print -quit)"
cd "$root"
while IFS=$'\t' read -r name version digest license vcs; do
    file=$name-$version.crate
    test ! -L "$cache/$file"
    echo "$digest  $cache/$file" | sha256sum --strict --quiet -c
    cp "$cache/$file" "$out/crates/$file"
done < "$deps"
python3 -IB "$audit" crates "$src" "$out/crates" > "$out/crate-check.json"
jq -e '.packages == 14 and .edges == 23 and .locked_files == 25 and (.crates | length) == 14 and
    (.crates | all((.notices | length) > 0)) and .admission == false and .execution == false' \
    "$out/crate-check.json"
