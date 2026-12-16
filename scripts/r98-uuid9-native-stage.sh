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
  gh api "repos/$GITHUB_REPOSITORY/actions/runs/49853722750" | jq -e '.status=="completed" and .conclusion=="failure" and .head_sha=="cca7be7231fec40be7b75c4b2b3c5a8bb9dba8ce"'
  gh api "repos/$GITHUB_REPOSITORY/actions/jobs/153619706828" | jq -e '.run_id==49853722750 and .conclusion=="failure" and ([.steps[]|select(.conclusion=="failure")]|length)==1 and ([.steps[]|select(.conclusion=="failure" and .number==77)]|length)==1 and ([.steps[]|select(.conclusion=="success" and .number==76)]|length)==1'
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/17024838863/zip" > r98-uuid9-originals/17024838863.zip
  env -u GH_TOKEN -u GITHUB_TOKEN python3 - <<'PY'
import pathlib,zipfile,hashlib,json,posixpath
p=pathlib.Path("r98-uuid9-originals/17024838863.zip")
assert p.stat().st_size==5408591 and hashlib.sha256(p.read_bytes()).hexdigest()=="cea4abdb39ddee4dd7a9c2c61d588d2fa63b8df63cd2098dd22c14d701b399f6"
z=zipfile.ZipFile(p);ns=set(z.namelist());assert len(ns)==len(z.namelist())==178 and z.testzip() is None
for name,count in (("SHA256SUMS",173),("r98-css-native/SHA256SUMS",20),("r98-uuid8-native/SHA256SUMS",19),("r98-uuid8-frozen-replay/SHA256SUMS",25),("r98-uuid9-native/SHA256SUMS",23)):
    lines=z.read(name).decode().splitlines();assert len(lines)==count
    seen=set()
    for line in lines:
        h,n=line.split(maxsplit=1);assert n.startswith("./") and ".." not in pathlib.PurePosixPath(n).parts
        k=posixpath.normpath(posixpath.join(posixpath.dirname(name),n))
        assert k not in seen and hashlib.sha256(z.read(k)).hexdigest()==h
        seen.add(k)
    prefix=posixpath.dirname(name)
    if prefix:assert seen|{name}=={k for k in ns if k.startswith(prefix+"/")}
    else:assert seen|{k for k in ns if k.endswith("SHA256SUMS")}==ns
root=pathlib.Path("r98-uuid9-originals")
for stage in ("r98-uuid9-native","r98-uuid9-frozen-replay"):
    d=root/stage;d.mkdir()
    for n in ns:
        if n.startswith(stage+"/"):
            q=d/n.removeprefix(stage+"/");assert q.parent==d
            q.write_bytes(z.read(n))
assert json.loads((root/"r98-uuid9-native/summary.json").read_bytes())["native_candidate_gate"]
assert not json.loads((root/"r98-uuid9-frozen-replay/ordinary-verdict.json").read_bytes())["strict_ordinary_topology_gate_passed"]
PY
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
assert not ok and int(sys.argv[4])==0 and len(delta["missing"])==45 and len(delta["extra"])==28 and len(delta["changed"])==2 and len(gd["missing"])==39 and len(gd["extra"])==6 and not gd["changed"],"exact measured ordinary UUID9 topology failure"
PY
  expected="$PWD/r98-uuid9-originals/r98-uuid9-native"
  ordinary="$PWD/r98-uuid9-originals/r98-uuid9-frozen-replay"
  for name in candidate-npm.json candidate-physical.json physical-delta.json logical-delta.json ordinary-verdict.json; do
    cmp "$frozen/$name" "$ordinary/$name"
    cp "$frozen/$name" "$frozen/ordinary-$name"
  done
  for name in candidate-npm.json candidate-physical.json candidate.lock candidate-package.json original-probe.json candidate-probe.json original-uuid8-probe.json candidate-uuid8-probe.json scan-verdict.json; do
    cmp "$native/$name" "$expected/$name"
  done
  offline python3 "$scripts/r98-uuid9-frozen-placement-replay.py" "$replay" "$candidate" "$expected" "$frozen" "$scripts/r98-uuid9-native-candidate.py"
  jq -e '(.ordinary_yarn_only_gate_passed|not) and .explicit_placement_reconstruction and .ordinary_payload_sources_only and .physical_inventory_equal and .all_untouched_payloads_equal and .reference_payloads_unchanged and (.exact_installed_payloads|length)==47 and (.removed_extra|length)==28 and .unchanged_package_payload_count==994 and .uuid_cli_links_verified==9 and .new_dangling_bin_links==0' "$frozen/placement-proof.json"
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$replay" > "$frozen/candidate-npm.json"
  cp "$native/original-probe.json" "$frozen/original-probe.json"
  cp "$native/original-uuid8-probe.json" "$frozen/original-uuid8-probe.json"
  probes "$replay" "$frozen" candidate
  python3 "$scripts/r98-uuid9-native-candidate.py" verify "$replay" "$input" "$frozen"
  cmp "$frozen/candidate-probe.json" "$native/candidate-probe.json"
  cmp "$frozen/candidate-physical.json" "$native/candidate-physical.json"
  scan "$frozen"
  server "$replay" "$frozen"
  cmp "$frozen/candidate-physical.json" "$expected/candidate-physical.json"
  cmp "$frozen/scan-verdict.json" "$expected/scan-verdict.json"
  cmp "$frozen/candidate-uuid8-probe.json" "$expected/candidate-uuid8-probe.json"
  printf '%s\n' '{"ordinary_frozen_candidate_reinstall_verified":false,"explicit_frozen_placement_reconstruction_verified":true,"actual_offline_lifecycle":true,"actual_original_server_passed":true,"actual_full_scan_identities":2281,"actual_remaining_matches":151,"formal_repair":false,"joint_and_independent_acceptance_required":true}' > "$frozen/summary.json"
  (cd "$frozen"; find . -type f ! -path './SHA256SUMS' -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
  ;;
*) exit 2;;
esac
