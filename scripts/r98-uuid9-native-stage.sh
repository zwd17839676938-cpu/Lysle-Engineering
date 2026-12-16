#!/usr/bin/env bash
set -euo pipefail
cd "$GITHUB_WORKSPACE"
scripts="$PWD/r98-uuid9-engineering/scripts"
old="$PWD/source/anythingllm/server-r98-uuid8-frozen-replay"
candidate="$PWD/source/anythingllm/server-r98-uuid9-candidate"
replay="$PWD/source/anythingllm/server-r98-uuid9-frozen-replay"
input="$PWD/r98-uuid9-input"
native="$PWD/evidence/r98-uuid9-native"
frozen="$PWD/evidence/r98-uuid9-frozen-replay"
offline() { sudo unshare --net -- setpriv --reuid "$(id -u)" --regid "$(id -g)" --clear-groups --no-new-privs --bounding-set=-all env -i PATH="$PATH" HOME="$RUNNER_TEMP/r74-home" "$@"; }
probes() {
  local root="$1" out="$2" label="$3"
  offline bash -c 'set -e; cd "$1"; node --experimental-import-meta-resolve --input-type=module -' _ "$root" < "$scripts/r98-uuid9-native-consumer-probe.mjs" > "$out/$label-probe.json" 2> "$out/$label-probe-stderr.txt" || { cat "$out/$label-probe-stderr.txt"; return 1; }
  offline bash -c 'set -e; cd "$1"; node --input-type=module -' _ "$root" < "$PWD/r98-uuid-engineering/scripts/r98-uuid8-consumer-probe.mjs" > "$out/$label-uuid8-probe.json" 2> "$out/$label-uuid8-probe-stderr.txt" || { cat "$out/$label-uuid8-probe-stderr.txt"; return 1; }
}
scan() {
  local out="$1"
  test "$(sha256sum osv-scanner | cut -d' ' -f1)" = fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8
  set +e
  sudo unshare --net -- setpriv --reuid "$(id -u)" --regid "$(id -g)" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME="$RUNNER_TEMP" OSV_SCALIBR_LOCAL_DB_CACHE_DIRECTORY="$PWD/fresh/db" "$PWD/osv-scanner" scan source --offline --all-packages --format=json -L "osv-scanner:$out/scan-input.json" > "$out/osv-result.json" 2> "$out/osv-stderr.txt"
  rc=$?
  set -e
  test "$rc" = 0 || test "$rc" = 1
  if grep -Ei 'could not load db|Error during extraction|failed to load' "$out/osv-stderr.txt"; then exit 1; fi
  python3 "$scripts/r98-uuid9-native-candidate.py" scan "$input" "$out"
}
server() {
  local root="$1" out="$2"
  sudo unshare --net -- bash -c 'set -e; ip link set lo up; exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --bounding-set=-all env -i PATH="$3" HOME="$4" bash "$5" "$6" "$7"' _ "$(id -u)" "$(id -g)" "$PATH" "$RUNNER_TEMP/r74-home" "$PWD/engineering/scripts/r98-yaml-original-server-test.sh" "$root" "$out"
  jq -e '.original_server_entrypoint and .sqlite_integrity and .disconnected_loopback and .ping and .unauthorized_workspace_403' "$out/original-server-verdict.json"
  cp "$out/candidate-npm.json" "$out/before-server-npm.json"
  cp "$out/candidate-physical.json" "$out/before-server-physical.json"
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$root" > "$out/candidate-npm.json"
  python3 "$scripts/r98-uuid9-native-candidate.py" verify "$root" "$input" "$out"
  cmp "$out/candidate-npm.json" "$out/before-server-npm.json"
  cmp "$out/candidate-physical.json" "$out/before-server-physical.json"
}
case "$1" in
prepare)
  mkdir -m 0700 r98-uuid9-originals
  jq -e '.repair_number==48 and .acceptance.accepted and .new_baseline.accepted_repairs==48 and .new_baseline.cumulative_removed_matches==482 and .new_baseline.remaining_matches==152 and .new_baseline.identities==2282' r98-uuid9-engineering/manifests/r98-uuid8-repair48-accepted-baseline.json
  for pair in 49826600761:153523184764:180 49845206893:153589199971:10 49813123075:153475171892:81 49852210257:153614275037:11 49852863192:153616659611:11; do
    IFS=: read -r run job count <<< "$pair"
    gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run" | jq -e '.status=="completed" and .conclusion=="success"'
    gh api "repos/$GITHUB_REPOSITORY/actions/jobs/$job" | jq -e --argjson run "$run" --argjson count "$count" '.run_id==$run and .conclusion=="success" and ([.steps[]|select(.conclusion=="success")]|length)==$count and ([.steps[]|select(.conclusion=="failure")]|length)==0'
  done
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/17026456160/zip" > r98-uuid9-originals/17026456160.zip
  env -u GH_TOKEN -u GITHUB_TOKEN python3 "$scripts/r98-uuid9-native-candidate.py" prepare r98-uuid9-originals/17026456160.zip "$input"
  ;;
native)
  test "$(node --version)" = v24.22.3
  jq -e '.explicit_frozen_placement_reconstruction_verified and .actual_original_server_passed and .actual_remaining_matches==152 and (.ordinary_frozen_candidate_reinstall_verified|not)' "$PWD/evidence/r98-uuid8-frozen-replay/summary.json"
  cmp "$old/package.json" "$input/original-package.json"
  cmp "$old/yarn.lock" "$input/original.lock"
  cmp "$PWD/evidence/r98-uuid8-frozen-replay/candidate-physical.json" "$input/original-physical.json"
  cmp "$PWD/evidence/r98-uuid8-frozen-replay/candidate-npm.json" "$input/original-npm.json"
  test ! -e "$candidate"
  cp -a --reflink=auto "$old" "$candidate"
  offline python3 "$scripts/r98-uuid9-native-candidate.py" apply "$candidate" "$input" "$native"
  probes "$old" "$native" original
  probes "$candidate" "$native" candidate
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$candidate" > "$native/candidate-npm.json"
  python3 "$scripts/r98-uuid9-native-candidate.py" verify "$candidate" "$input" "$native"
  scan "$native"
  server "$candidate" "$native"
  cmp "$old/package.json" "$input/original-package.json"
  cmp "$old/yarn.lock" "$input/original.lock"
  jq -e '.actual_logical_paths==2177 and .actual_physical_roots==1042 and .actual_app_identities==921 and .original_empty_records==159 and .target_logical_changes==6 and .target_physical_manifest_changes_including_root==7 and .non_target_graph_differences==0 and .non_target_manifest_differences==0 and .actual_consumer_assertions_each>=100 and .retained_uuid8_assertions_each==51' "$native/native-verdict.json"
  printf '%s\n' '{"native_candidate_gate":true,"actual_original_server_passed":true,"actual_full_scan_identities":2281,"actual_remaining_matches":151,"formal_repair":false,"frozen_replay_joint_and_independent_acceptance_required":true}' > "$native/summary.json"
  (cd "$native"; find . -type f ! -path './SHA256SUMS' -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
  ;;
frozen)
  mkdir -m 0700 "$frozen"
  test ! -e "$replay"
  cp -a --reflink=auto "$candidate" "$replay"
  rm -rf -- "$replay/node_modules"
  test ! -e "$replay/node_modules"
  env -i PATH="$PATH" HOME="$RUNNER_TEMP/r74-home" CI=true LANG=C.UTF-8 ONNXRUNTIME_NODE_INSTALL_CUDA=skip npm_config_cache="$RUNNER_TEMP/r75-native-npm-cache" SHARP_IGNORE_GLOBAL_LIBVIPS=1 bash -c 'set -e; cd "$1"; yarn install --production --frozen-lockfile --ignore-scripts --non-interactive --network-timeout 100000 --cache-folder "$2"' _ "$replay" "$RUNNER_TEMP/r74-yarn-cache" > "$frozen/acquisition.log" 2>&1 || { tail -n 60 "$frozen/acquisition.log"; exit 1; }
  cmp "$replay/package.json" "$input/candidate-package.json"
  cmp "$replay/yarn.lock" "$input/candidate.lock"
  rm -rf -- "$replay/node_modules"
  test ! -e "$replay/node_modules"
  sudo unshare --net -- setpriv --reuid "$(id -u)" --regid "$(id -g)" --clear-groups --no-new-privs --bounding-set=-all env -i PATH="$PATH" HOME="$RUNNER_TEMP/r74-home" CI=true LANG=C.UTF-8 ONNXRUNTIME_NODE_INSTALL_CUDA=skip npm_config_cache="$RUNNER_TEMP/r75-native-npm-cache" SHARP_IGNORE_GLOBAL_LIBVIPS=1 bash -c 'set -e; cd "$1"; yarn install --offline --production --frozen-lockfile --non-interactive --cache-folder "$2"' _ "$replay" "$RUNNER_TEMP/r74-yarn-cache" > "$frozen/offline-install.log" 2>&1 || { tail -n 60 "$frozen/offline-install.log"; exit 1; }
  cmp "$replay/package.json" "$input/candidate-package.json"
  cmp "$replay/yarn.lock" "$input/candidate.lock"
  set +e
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$replay" > "$frozen/candidate-npm.json" 2> "$frozen/npm-ls-stderr.txt"
  rc=$?
  set -e
  python3 - "$replay" "$input" "$frozen" "$rc" <<'PY'
import importlib.util,pathlib,json,sys
root,ctx,out=map(pathlib.Path,sys.argv[1:4])
sp=importlib.util.spec_from_file_location("native49",pathlib.Path("r98-uuid9-engineering/scripts/r98-uuid9-native-candidate.py"))
p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p);m=p.m
actual=m.inventory(root);m.write(out/"candidate-physical.json",actual)
a=m.rows(m.read(ctx/"expected-physical.json"));b=m.rows(actual)
delta={"npm_ls_exit":int(sys.argv[4]),"expected_physical":len(a),"actual_physical":len(b),"missing":sorted(a.keys()-b.keys()),"extra":sorted(b.keys()-a.keys()),"changed":[{"path":k,"expected":a[k],"actual":b[k]} for k in sorted(a.keys()&b.keys()) if a[k]!=b[k]]}
m.write(out/"physical-delta.json",delta)
print(json.dumps({k:len(v) if isinstance(v,list) else v for k,v in delta.items()}))
g={tuple(k):v for k,v in m.read(ctx/"expected-graph.json")}
try:
    h=m.graph((out/"candidate-npm.json").read_bytes());gd={"missing":[list(k) for k in sorted(g.keys()-h.keys())],"extra":[list(k) for k in sorted(h.keys()-g.keys())],"changed":[{"path":list(k),"expected":g[k],"actual":h[k]} for k in sorted(g.keys()&h.keys()) if g[k]!=h[k]]}
except Exception as e:
    gd={"graph_parse_error":str(e)}
m.write(out/"logical-delta.json",gd)
ok=int(sys.argv[4])==0 and a==b and gd=={"missing":[],"extra":[],"changed":[]}
m.write(out/"ordinary-verdict.json",{"ordinary_frozen_candidate_reinstall_verified":ok,"actual_ordinary_offline_lifecycle":True,"strict_ordinary_topology_gate_passed":ok,"explicit_reconstruction_verified":False,"formal_repair":False})
assert ok,"ordinary UUID9 frozen reinstall strict physical and logical topology gate"
PY
  cp "$native/original-probe.json" "$frozen/original-probe.json"
  cp "$native/original-uuid8-probe.json" "$frozen/original-uuid8-probe.json"
  probes "$replay" "$frozen" candidate
  python3 "$scripts/r98-uuid9-native-candidate.py" verify "$replay" "$input" "$frozen"
  cmp "$frozen/candidate-probe.json" "$native/candidate-probe.json"
  cmp "$frozen/candidate-physical.json" "$native/candidate-physical.json"
  scan "$frozen"
  server "$replay" "$frozen"
  printf '%s\n' '{"ordinary_frozen_candidate_reinstall_verified":true,"actual_original_server_passed":true,"actual_full_scan_identities":2281,"actual_remaining_matches":151,"formal_repair":false,"joint_and_independent_acceptance_required":true}' > "$frozen/summary.json"
  (cd "$frozen"; find . -type f ! -path './SHA256SUMS' -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
  ;;
*) exit 2;;
esac
