#!/usr/bin/env bash
# Full upstream test suite against installed, official publisher candidate.
# Test-only dependencies are separate from the application dependency tree.
set -euo pipefail
mode="$1"; upstream="$(realpath "$2")"; harness="$(realpath "$3")"; root="$(realpath "$4")"; out="$(realpath "$5")"
test "$(git -C "$upstream" rev-parse HEAD)" = a64f1404e256b3f0e3ce633e081a7593fe482203
if test "$mode" = prepare; then
  node - "$upstream" "$harness" <<'JS'
const fs=require('fs'),path=require('path'),assert=require('assert/strict');
const [up,h]=process.argv.slice(2),m=require(path.join(up,'package.json'));
assert.equal(m.version,'1.20.9');
const deps=m.devDependencies;
assert(Object.values(deps).every(v=>/^\d+\.\d+\.\d+$/.test(v)));
fs.writeFileSync(path.join(h,'package.json'),JSON.stringify({name:'lysle-r98-test-harness',version:'1.0.0',private:true,dependencies:deps},null,2));
JS
  (cd "$harness"; npm install --ignore-scripts --no-audit --no-fund --package-lock-only; npm ci --ignore-scripts --no-audit --no-fund)
  cp "$harness/package-lock.json" "$out/upstream-test-harness-lock.json"
  exit 0
fi
test "$mode" = run
test "$(id -u)" != 0
test "$(ip -json link show | jq 'length')" = 1
test "$(ip -json link show | jq -r '.[0].ifname')" = lo
target="$root/node_modules/body-parser"
test -d "$target"
node -e 'const p=require(process.argv[1]);require("node:assert/strict").equal(p.version,"1.20.9")' "$target/package.json"
test ! -e "$target/test"
trap 'rm -rf -- "$target/test"' EXIT
# The upstream tests require the parent package via relative imports.
# Copy only the test tree into the disposable installed package, never replace lib or manifest.
cp -a "$upstream/test" "$target/test"
diff -qr "$upstream/test" "$target/test"
cd "$target"
set +e
NODE_PATH="$harness/node_modules" NO_DEPRECATION=body-parser timeout 180s node "$harness/node_modules/mocha/bin/mocha.js" --require test/support/env --reporter json --check-leaks test/ > "$out/upstream-suite.json" 2> "$out/upstream-suite-stderr.txt"
rc=$?
set -e
printf '%s\n' "$rc" > "$out/upstream-suite-exit.txt"
python3 - "$out" <<'PY'
import json,pathlib,sys
p=pathlib.Path(sys.argv[1])
r=json.loads((p/"upstream-suite.json").read_text())
s=r["stats"];rc=int((p/"upstream-suite-exit.txt").read_text())
assert s["tests"]>0 and s["tests"]==s["passes"]+s["failures"]+s["pending"]
v={"upstream_commit":"a64f1404e256b3f0e3ce633e081a7593fe482203","official_publisher_version":"1.20.9","tests":s["tests"],"passes":s["passes"],"failures":s["failures"],"pending":s["pending"],"exit":rc,"full_suite_passed":rc==0 and s["failures"]==0,"formal_repair":False}
(p/"upstream-suite-summary.json").write_text(json.dumps(v,indent=2))
print(json.dumps(v))
PY
test "$rc" = 0
