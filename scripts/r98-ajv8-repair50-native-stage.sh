#!/usr/bin/env bash
set -euo pipefail
cd "$GITHUB_WORKSPACE"
scripts="$PWD/r98-ajv8-engineering/scripts"
old="$PWD/source/anythingllm/server-r98-uuid9-frozen-replay"
candidate="$PWD/source/anythingllm/server-r98-ajv8-candidate"
replay="$PWD/source/anythingllm/server-r98-ajv8-frozen-replay"
input="$PWD/r98-ajv8-input"
native="$PWD/evidence/r98-ajv8-native"
frozen="$PWD/evidence/r98-ajv8-frozen-replay"
offline() { sudo unshare --net -- setpriv --reuid "$(id -u)" --regid "$(id -g)" --clear-groups --no-new-privs --bounding-set=-all env -i PATH="$PATH" HOME="$RUNNER_TEMP/r74-home" "$@"; }
probes() {
  local root="$1" out="$2" label="$3"
  offline bash -c 'set -e; cd "$1"; node --input-type=module -' _ "$root" < "$scripts/r98-ajv8-repair50-consumer-probe.mjs" > "$out/$label-probe.json" 2> "$out/$label-probe-stderr.txt" || { cat "$out/$label-probe-stderr.txt"; return 1; }
  offline bash -c 'set -e; cd "$1"; node --experimental-import-meta-resolve --input-type=module -' _ "$root" < "$PWD/r98-uuid9-engineering/scripts/r98-uuid9-native-consumer-probe.mjs" > "$out/$label-uuid9-probe.json" 2> "$out/$label-uuid9-probe-stderr.txt" || { cat "$out/$label-uuid9-probe-stderr.txt"; return 1; }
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
  python3 "$scripts/r98-ajv8-repair50-native-candidate.py" scan "$input" "$out"
}
server() {
  local root="$1" out="$2"
  sudo unshare --net -- bash -c 'set -e; ip link set lo up; exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --bounding-set=-all env -i PATH="$3" HOME="$4" bash "$5" "$6" "$7"' _ "$(id -u)" "$(id -g)" "$PATH" "$RUNNER_TEMP/r74-home" "$PWD/engineering/scripts/r98-yaml-original-server-test.sh" "$root" "$out"
  jq -e '.original_server_entrypoint and .sqlite_integrity and .disconnected_loopback and .ping and .unauthorized_workspace_403' "$out/original-server-verdict.json"
  cp "$out/candidate-npm.json" "$out/before-server-npm.json"
  cp "$out/candidate-physical.json" "$out/before-server-physical.json"
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$root" > "$out/candidate-npm.json"
  python3 "$scripts/r98-ajv8-repair50-native-candidate.py" verify "$root" "$input" "$out"
  cmp "$out/candidate-npm.json" "$out/before-server-npm.json"
  cmp "$out/candidate-physical.json" "$out/before-server-physical.json"
}
case "$1" in
prepare)
  mkdir -m 0700 r98-ajv8-originals
  jq -e '.repair_number==49 and .acceptance.accepted and .new_baseline.accepted_repairs==49 and .new_baseline.cumulative_removed_matches==483 and .new_baseline.remaining_matches==151 and .new_baseline.identities==2281' r98-ajv8-engineering/manifests/r98-uuid9-repair49-accepted-baseline.json
  for pair in 49863382126:153653917546:184 49871797559:153683672756:10 49856499828:153629547472:86 49874135106:153692005582:11 49884196633:153727582466:11; do
    IFS=: read -r run job count <<< "$pair"
    gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run" | jq -e '.status=="completed" and .conclusion=="success"'
    gh api "repos/$GITHUB_REPOSITORY/actions/jobs/$job" | jq -e --argjson run "$run" --argjson count "$count" '.run_id==$run and .conclusion=="success" and ([.steps[]|select(.conclusion=="success")]|length)==$count and ([.steps[]|select(.conclusion=="failure")]|length)==0'
  done
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/17039282710/zip" > r98-ajv8-originals/17039282710.zip
  gh api "repos/$GITHUB_REPOSITORY/actions/runs/49885029837" | jq -e '.status=="completed" and .conclusion=="failure" and .head_sha=="b35b30328ab6cd724bdb8c7a269d595c620b0284"'
  gh api "repos/$GITHUB_REPOSITORY/actions/jobs/153730577717" | jq -e '.run_id==49885029837 and .conclusion=="failure" and ([.steps[]|select(.conclusion=="failure")]|length)==1 and ([.steps[]|select(.number==80 and .conclusion=="failure")]|length)==1'
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/17040992212/zip" > r98-ajv8-originals/17040992212.zip
  gh api "repos/$GITHUB_REPOSITORY/actions/runs/49891065283" | jq -e '.status=="completed" and .conclusion=="failure" and .head_sha=="938546cbd63e291c477cca315919789775390af6"'
  gh api "repos/$GITHUB_REPOSITORY/actions/jobs/153751908316" | jq -e '.run_id==49891065283 and .conclusion=="failure" and ([.steps[]|select(.conclusion=="failure")]|length)==1 and ([.steps[]|select(.number==80 and .conclusion=="failure")]|length)==1'
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/17041868716/zip" > r98-ajv8-originals/17041868716.zip
  gh api "repos/$GITHUB_REPOSITORY/actions/runs/49894134368" | jq -e '.status=="completed" and .conclusion=="failure" and .head_sha=="812ae6b1a22cbecbf46f489f7b005305fa232230"'
  gh api "repos/$GITHUB_REPOSITORY/actions/jobs/153762716244" | jq -e '.run_id==49894134368 and .conclusion=="failure" and ([.steps[]|select(.conclusion=="failure")]|length)==1 and ([.steps[]|select(.number==80 and .conclusion=="success")]|length)==1 and ([.steps[]|select(.number==81 and .conclusion=="failure")]|length)==1'
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/17044621375/zip" > r98-ajv8-originals/17044621375.zip
  gh api "repos/$GITHUB_REPOSITORY/actions/runs/49897455327" | jq -e '.status=="completed" and .conclusion=="failure" and .head_sha=="2fd34e9c98d3db9f0d40eed6992a881a52ed390c"'
  gh api "repos/$GITHUB_REPOSITORY/actions/jobs/153774696752" | jq -e '.run_id==49897455327 and .conclusion=="failure" and ([.steps[]|select(.conclusion=="failure")]|length)==1 and ([.steps[]|select(.number==80 and .conclusion=="success")]|length)==1 and ([.steps[]|select(.number==81 and .conclusion=="failure")]|length)==1'
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/17046377258/zip" > r98-ajv8-originals/17046377258.zip
  env -u GH_TOKEN -u GITHUB_TOKEN python3 "$scripts/r98-ajv8-repair50-native-candidate.py" prepare r98-ajv8-originals/17039282710.zip "$input" r98-ajv8-originals/17040992212.zip r98-ajv8-originals/17041868716.zip
  python3 - "$PWD/r98-ajv8-originals/17044621375.zip" "$PWD/r98-ajv8-previous" "$PWD/r98-ajv8-originals/17046377258.zip" <<'PY'
import importlib.util,pathlib,sys
sp=importlib.util.spec_from_file_location("native50",pathlib.Path("r98-ajv8-engineering/scripts/r98-ajv8-repair50-native-candidate.py"))
p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p);m=p.m
z=m.prior.verify_archive(pathlib.Path(sys.argv[1]),6707246,"079cb6a93ab5c9da3ba6e7ae6b1b95e147f25c2f0f06f7b7b7d772b49bdbf2d0",242,None)
p.p.verify_sums(z,"SHA256SUMS",235)
for name,num in (("r98-css-native/SHA256SUMS",20),("r98-uuid8-frozen-replay/SHA256SUMS",25),("r98-uuid8-native/SHA256SUMS",19),("r98-uuid9-frozen-replay/SHA256SUMS",32),("r98-uuid9-native/SHA256SUMS",23),("r98-ajv8-native/SHA256SUMS",30)):
    p.p.verify_sums(z,name,num)
out=pathlib.Path(sys.argv[2]);out.mkdir(mode=0o700)
for name in z.namelist():
    if name.startswith(("r98-ajv8-native/","r98-ajv8-frozen-replay/")):
        dest=out/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(z.read(name))
v=m.read(out/"r98-ajv8-native/summary.json");p.R(v["native_candidate_gate"] and v["actual_original_server_passed"] and v["actual_full_scan_identities"]==2280 and v["actual_remaining_matches"]==150,"actual prior native success")
v=m.read(out/"r98-ajv8-frozen-replay/ordinary-verdict.json");p.R(v["actual_ordinary_offline_lifecycle"] and not v["strict_ordinary_topology_gate_passed"],"actual prior ordinary failure")
retry=m.prior.verify_archive(pathlib.Path(sys.argv[3]),6707212,"ee80c36b0896a780c3fc07dbae34b0c8f0916ac05745b77fbde943ed6679656e",242,None)
p.p.verify_sums(retry,"SHA256SUMS",235)
for name,num in (("r98-css-native/SHA256SUMS",20),("r98-uuid8-frozen-replay/SHA256SUMS",25),("r98-uuid8-native/SHA256SUMS",19),("r98-uuid9-frozen-replay/SHA256SUMS",32),("r98-uuid9-native/SHA256SUMS",23),("r98-ajv8-native/SHA256SUMS",30)):
    p.p.verify_sums(retry,name,num)
prefix="r98-ajv8-native/"
a=m.prior.load(z,prefix+"patch-proof.json");b=m.prior.load(retry,prefix+"patch-proof.json")
p.R(a["non_target_tree"]=={"entries":67688,"sha256":"c56776e3d38867f7ffece51018c0724b56e07e414fdfbafedfcd5e210f582002"} and b["non_target_tree"]=={"entries":67688,"sha256":"9d3ff74e7bd5468cd42d2399c7c986cd06b928672efca0ee69c1617830a2d77c"} and a["non_target_tree_equal"] and b["non_target_tree_equal"],"actual two distinct within-run equal tree measurements")
p.R({k:v for k,v in a.items() if k!="non_target_tree"}=={k:v for k,v in b.items() if k!="non_target_tree"},"only observed cross-run patch proof variation")
p.R(set(z.namelist())==set(retry.namelist()),"actual repeat archive member coverage")
for name in z.namelist():
    if name.startswith(prefix) and name not in {prefix+"SHA256SUMS",prefix+"osv-stderr.txt",prefix+"patch-proof.json"}:
        p.R(z.read(name)==retry.read(name),"exact native deterministic evidence "+name)
for name in ("candidate-npm.json","candidate-physical.json","physical-delta.json","logical-delta.json","ordinary-verdict.json","npm-ls-stderr.txt"):
    n="r98-ajv8-frozen-replay/"+name;p.R(z.read(n)==retry.read(n),"exact ordinary repeat evidence "+n)
m.write(out/"cross-run-tree-proof.json",{"original_run":49894134368,"repeat_run":49897455327,"original_tree":a["non_target_tree"],"repeat_tree":b["non_target_tree"],"each_within_run_equal":True,"all_other_patch_fields_equal":True,"deterministic_native_evidence_equal":True,"ordinary_topology_evidence_equal":True,"cross_run_tree_bytes_equal":False,"formal_repair":False})
PY
  ;;
native)
  test "$(node --version)" = v24.22.3
  jq -e '.explicit_frozen_placement_reconstruction_verified and .actual_original_server_passed and .actual_remaining_matches==151 and (.ordinary_frozen_candidate_reinstall_verified|not)' "$PWD/evidence/r98-uuid9-frozen-replay/summary.json"
  cmp "$old/package.json" "$input/original-package.json"
  cmp "$old/yarn.lock" "$input/original.lock"
  cmp "$PWD/evidence/r98-uuid9-frozen-replay/candidate-physical.json" "$input/original-physical.json"
  test ! -e "$candidate"
  cp -a --reflink=auto "$old" "$candidate"
  offline python3 "$scripts/r98-ajv8-repair50-native-candidate.py" apply "$candidate" "$input" "$native"
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$old" > "$native/original-full-npm.json"
  probes "$old" "$native" original
  probes "$candidate" "$native" candidate
  cmp "$native/original-uuid9-probe.json" "$PWD/evidence/r98-uuid9-frozen-replay/candidate-probe.json"
  cmp "$native/original-uuid8-probe.json" "$PWD/evidence/r98-uuid9-frozen-replay/candidate-uuid8-probe.json"
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$candidate" > "$native/candidate-npm.json"
  python3 "$scripts/r98-ajv8-repair50-native-candidate.py" verify "$candidate" "$input" "$native"
  scan "$native"
  server "$candidate" "$native"
  cmp "$old/package.json" "$input/original-package.json"
  cmp "$old/yarn.lock" "$input/original.lock"
  cp "$input/orphan-correction-proof.json" "$native/orphan-correction-plan.json"
  jq -e '.actual_logical_paths==2176 and .actual_physical_roots==1041 and .actual_app_identities==919 and .original_empty_records==159 and .target_version_changes==1 and .target_removed_logical_paths==2 and .target_added_logical_paths==1 and .target_physical_manifest_changes==1 and .target_physical_roots_removed==1 and .actual_orphan_removed=="node_modules/uri-js" and .non_target_graph_differences==0 and .non_target_manifest_differences==0 and .actual_consumer_assertions_each==67 and .retained_uuid9_assertions_each==149 and .retained_uuid8_assertions_each==51' "$native/native-verdict.json"
  printf '%s\n' '{"native_candidate_gate":true,"actual_original_server_passed":true,"actual_full_scan_identities":2280,"actual_remaining_matches":150,"formal_repair":false,"frozen_replay_joint_and_independent_acceptance_required":true}' > "$native/summary.json"
  (cd "$native"; find . -type f ! -path './SHA256SUMS' -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
  ;;
frozen)
  mkdir -m 0700 "$frozen"
  test ! -e "$replay"
  cp -a --reflink=auto "$candidate" "$replay"
  rm -rf -- "$replay/node_modules"
  test ! -e "$replay/node_modules"
  env -i PATH="$PATH" HOME="$RUNNER_TEMP/r74-home" CI=true LANG=C.UTF-8 ONNXRUNTIME_NODE_INSTALL_CUDA=skip npm_config_cache="$RUNNER_TEMP/r75-native-npm-cache" SHARP_IGNORE_GLOBAL_LIBVIPS=1 bash -c 'set -e; cd "$1"; yarn install --production --frozen-lockfile --ignore-scripts --non-interactive --network-timeout 100000 --cache-folder "$2"' _ "$replay" "$RUNNER_TEMP/r74-yarn-cache" > "$frozen/acquisition.log" 2>&1 || { tail -n 60 "$frozen/acquisition.log"; exit 1; }
  cmp "$replay/package.json" "$input/original-package.json"
  cmp "$replay/yarn.lock" "$input/candidate.lock"
  rm -rf -- "$replay/node_modules"
  test ! -e "$replay/node_modules"
  sudo unshare --net -- setpriv --reuid "$(id -u)" --regid "$(id -g)" --clear-groups --no-new-privs --bounding-set=-all env -i PATH="$PATH" HOME="$RUNNER_TEMP/r74-home" CI=true LANG=C.UTF-8 ONNXRUNTIME_NODE_INSTALL_CUDA=skip npm_config_cache="$RUNNER_TEMP/r75-native-npm-cache" SHARP_IGNORE_GLOBAL_LIBVIPS=1 bash -c 'set -e; cd "$1"; yarn install --offline --production --frozen-lockfile --non-interactive --cache-folder "$2"' _ "$replay" "$RUNNER_TEMP/r74-yarn-cache" > "$frozen/offline-install.log" 2>&1 || { tail -n 60 "$frozen/offline-install.log"; exit 1; }
  cmp "$replay/package.json" "$input/original-package.json"
  cmp "$replay/yarn.lock" "$input/candidate.lock"
  set +e
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$replay" > "$frozen/candidate-npm.json" 2> "$frozen/npm-ls-stderr.txt"
  rc=$?
  set -e
  python3 - "$replay" "$input" "$frozen" "$rc" <<'PY'
import importlib.util,pathlib,json,sys
root,ctx,out=map(pathlib.Path,sys.argv[1:4])
sp=importlib.util.spec_from_file_location("native50",pathlib.Path("r98-ajv8-engineering/scripts/r98-ajv8-repair50-native-candidate.py"))
p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p);m=p.m
actual=m.inventory(root);m.write(out/"candidate-physical.json",actual)
a=m.rows(m.read(ctx/"corrected-physical.json"));b=m.rows(actual)
delta={"npm_ls_exit":int(sys.argv[4]),"expected_physical":len(a),"actual_physical":len(b),"missing":sorted(a.keys()-b.keys()),"extra":sorted(b.keys()-a.keys()),"changed":[{"path":k,"expected":a[k],"actual":b[k]} for k in sorted(a.keys()&b.keys()) if a[k]!=b[k]]}
m.write(out/"physical-delta.json",delta)
print(json.dumps({k:len(v) if isinstance(v,list) else v for k,v in delta.items()}))
_,g=p.expected(ctx)
try:
    h=m.graph((out/"candidate-npm.json").read_bytes());gd={"missing":[list(k) for k in sorted(g.keys()-h.keys())],"extra":[list(k) for k in sorted(h.keys()-g.keys())],"changed":[{"path":list(k),"expected":g[k],"actual":h[k]} for k in sorted(g.keys()&h.keys()) if g[k]!=h[k]]}
except Exception as e:
    gd={"graph_parse_error":str(e)}
m.write(out/"logical-delta.json",gd)
ok=int(sys.argv[4])==0 and a==b and gd=={"missing":[],"extra":[],"changed":[]}
m.write(out/"ordinary-verdict.json",{"ordinary_frozen_candidate_reinstall_verified":ok,"actual_ordinary_offline_lifecycle":True,"strict_ordinary_topology_gate_passed":ok,"explicit_reconstruction_verified":False,"formal_repair":False})
assert not ok and int(sys.argv[4])==0 and len(a)==1041 and len(b)==1023 and len(delta["missing"])==46 and len(delta["extra"])==28 and len(delta["changed"])==2 and len(gd["missing"])==43 and len(gd["extra"])==6 and not gd["changed"],"exact measured ordinary AJV50 topology failure"
PY
  previous="$PWD/r98-ajv8-previous"
  for name in candidate-npm.json candidate-physical.json physical-delta.json logical-delta.json ordinary-verdict.json; do
    cmp "$frozen/$name" "$previous/r98-ajv8-frozen-replay/$name"
  done
  for name in candidate-npm.json candidate-physical.json candidate.lock candidate-package.json original-probe.json candidate-probe.json original-uuid9-probe.json candidate-uuid9-probe.json original-uuid8-probe.json candidate-uuid8-probe.json scan-verdict.json native-verdict.json benchmark-reference-proof.json original-server-verdict.json summary.json scope.json scan-input.json osv-result.json; do
    cmp "$native/$name" "$previous/r98-ajv8-native/$name"
  done
  python3 - "$native/patch-proof.json" "$previous/r98-ajv8-native/patch-proof.json" "$previous/cross-run-tree-proof.json" "$frozen/cross-run-tree-proof.json" <<'PY'
import json,pathlib,re,sys
live,prior,record,dest=map(pathlib.Path,sys.argv[1:])
a=json.loads(live.read_bytes());b=json.loads(prior.read_bytes());r=json.loads(record.read_bytes())
assert a["non_target_tree_equal"] is True and b["non_target_tree_equal"] is True
assert a["non_target_tree"]["entries"]==b["non_target_tree"]["entries"]==67688
assert re.fullmatch(r"[a-f0-9]{64}",a["non_target_tree"]["sha256"])
assert {k:v for k,v in a.items() if k!="non_target_tree"}=={k:v for k,v in b.items() if k!="non_target_tree"}
r.update({"fresh_tree":a["non_target_tree"],"fresh_within_run_equal":True,"fresh_other_patch_fields_equal":True,"fresh_cross_run_tree_hash_equal":a["non_target_tree"]==b["non_target_tree"]})
dest.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
PY
  for name in candidate-npm.json candidate-physical.json physical-delta.json logical-delta.json ordinary-verdict.json; do cp "$frozen/$name" "$frozen/ordinary-$name"; done
  offline python3 "$scripts/r98-ajv8-repair50-frozen-placement-replay.py" "$replay" "$candidate" "$native" "$frozen" "$scripts/r98-ajv8-repair50-native-candidate.py"
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$replay" > "$frozen/candidate-npm.json"
  cp "$native/original-full-npm.json" "$frozen/original-full-npm.json"
  for label in probe uuid9-probe uuid8-probe; do cp "$native/original-$label.json" "$frozen/original-$label.json"; done
  probes "$replay" "$frozen" candidate
  python3 "$scripts/r98-ajv8-repair50-native-candidate.py" verify "$replay" "$input" "$frozen"
  cmp "$frozen/candidate-probe.json" "$native/candidate-probe.json"
  cmp "$frozen/candidate-physical.json" "$native/candidate-physical.json"
  scan "$frozen"
  server "$replay" "$frozen"
  cmp "$frozen/scan-verdict.json" "$native/scan-verdict.json"
  cmp "$replay/yarn.lock" "$input/candidate.lock"
  cmp "$candidate/yarn.lock" "$input/candidate.lock"
  jq -e '.explicit_placement_reconstruction and (.ordinary_yarn_only_gate_passed|not) and (.exact_installed_payloads|length)==48 and (.removed_extra|length)==28 and .unchanged_package_payload_count==992 and .all_untouched_payloads_equal and .reference_payloads_unchanged and .ordinary_payload_sources_only and .physical_inventory_equal and .new_dangling_bin_links==0 and .uuid_cli_links_verified==9' "$frozen/placement-proof.json"
  printf '%s\n' '{"ordinary_frozen_candidate_reinstall_verified":false,"explicit_frozen_placement_reconstruction_verified":true,"actual_offline_lifecycle":true,"actual_original_server_passed":true,"actual_full_scan_identities":2280,"actual_remaining_matches":150,"formal_repair":false,"joint_and_independent_acceptance_required":true}' > "$frozen/summary.json"
  (cd "$frozen"; find . -type f ! -path './SHA256SUMS' -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
  ;;
*) exit 2;;
esac
