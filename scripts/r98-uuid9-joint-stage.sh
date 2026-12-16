#!/usr/bin/env bash
set -euo pipefail
cd "$GITHUB_WORKSPACE"
scripts="$PWD/r98-uuid9-joint-engineering/scripts"
expected="$PWD/r98-uuid9-joint-expected"
ctx="$PWD/r98-uuid9-joint-build"
out="$PWD/r26-source-evidence/r98-uuid9-joint"
prior="$PWD/r26-source-evidence/r98-uuid-joint"
base=lysle-r98/anythingllm:uuid48-joint
new=lysle-r98/anythingllm:uuid49-joint
measure() {
  local image="$1" dir="$2" label="$3"
  docker run --rm --pull=never --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=128m --cap-drop ALL --security-opt no-new-privileges --user 1000:1000 --workdir /app/server --entrypoint sh "$image" -c 'npm_config_cache=/tmp/npm npm ls --all --omit=dev --json' > "$dir/$label-npm.json"
  docker run --rm --pull=never --network none --read-only --cap-drop ALL --security-opt no-new-privileges --user 1000:1000 --mount "type=bind,source=$GITHUB_WORKSPACE/r83-mcp-build/inventory.cjs,target=/tmp/lysle-inventory.cjs,readonly" --entrypoint node "$image" /tmp/lysle-inventory.cjs > "$dir/$label-physical.json"
}
probe() {
  local image="$1" file="$2" dst="$3"
  docker run --rm -i --pull=never --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=128m --cap-drop ALL --security-opt no-new-privileges --user 1000:1000 --workdir /app/server --entrypoint node "$image" --experimental-import-meta-resolve --input-type=module - < "$scripts/$file" > "$dst"
}
scan() {
  local label="$1"
  set +e
  sudo unshare --net -- setpriv --reuid "$(id -u)" --regid "$(id -g)" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME="$RUNNER_TEMP" OSV_SCALIBR_LOCAL_DB_CACHE_DIRECTORY="$PWD/r98-yaml-fresh/db" "$PWD/r98-yaml-scanner/osv-scanner" scan source --offline --all-packages --format=json -L "osv-scanner:$out/$label-scan-input.json" > "$out/$label-osv-result.json" 2> "$out/$label-osv-stderr.txt"
  rc=$?
  set -e
  test "$rc" = 0 || test "$rc" = 1
  if grep -Ei 'could not load db|Error during extraction|failed to load' "$out/$label-osv-stderr.txt"; then exit 1; fi
  python3 "$scripts/r98-uuid9-joint-evidence.py" scan "$expected" "$out/$label-osv-result.json" "$out/$label-scan-verdict.json" "$label"
}
case "$1" in
prepare)
  jq -e '.repair_number==48 and .acceptance.accepted and .new_baseline.accepted_repairs==48 and .new_baseline.cumulative_removed_matches==482 and .new_baseline.remaining_matches==152 and .new_baseline.identities==2282' r98-uuid9-joint-engineering/manifests/r98-uuid8-repair48-accepted-baseline.json
  for pair in 49826600761:153523184764:180 49845206893:153589199971:10 49852210257:153614275037:11 49852863192:153616659611:11 49856499828:153629547472:86; do
    IFS=: read -r run job count <<< "$pair"
    gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run" | jq -e '.status=="completed" and .conclusion=="success"'
    gh api "repos/$GITHUB_REPOSITORY/actions/jobs/$job" | jq -e --argjson run "$run" --argjson count "$count" '.run_id==$run and .conclusion=="success" and ([.steps[]|select(.conclusion=="success")]|length)==$count and ([.steps[]|select(.conclusion=="failure")]|length)==0'
  done
  gh api "repos/$GITHUB_REPOSITORY/actions/runs/49853722750" | jq -e '.status=="completed" and .conclusion=="failure"'
  gh api "repos/$GITHUB_REPOSITORY/actions/jobs/153619706828" | jq -e '([.steps[]|select(.number==76 and .conclusion=="success")]|length)==1 and ([.steps[]|select(.number==77 and .conclusion=="failure")]|length)==1'
  mkdir -m 0700 r98-uuid9-joint-originals
  for id in 17026456160 17028091132 17015474038 17021816739; do
    gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/$id/zip" > "r98-uuid9-joint-originals/$id.zip"
  done
  env -u GH_TOKEN -u GITHUB_TOKEN python3 "$scripts/r98-uuid9-joint-evidence.py" prepare r98-uuid9-joint-originals "$ctx" "$expected"
  ;;
build)
  mkdir -p "$out"
  docker run --rm --pull=never --network none --read-only --cap-drop ALL --security-opt no-new-privileges --entrypoint cat "$base" /app/server/package.json > "$out/original-joint-package.json"
  python3 "$scripts/r98-uuid9-joint-evidence.py" bind "$ctx" "$expected" "$out/original-joint-package.json"
  cp "$ctx/candidate-joint-package.json" "$out/candidate-joint-package.json"
  cp "$scripts/r98-uuid9-joint-image-patch.cjs" "$ctx/apply.cjs"
  cat > "$ctx/Dockerfile" <<'DOCKER'
FROM lysle-r98/anythingllm:uuid48-joint
RUN --network=none --mount=type=bind,source=.,target=/tmp/r98-uuid9-input,readonly node /tmp/r98-uuid9-input/apply.cjs /app/server /tmp/r98-uuid9-input > /tmp/lysle-uuid9-patch-proof.json
DOCKER
  docker build --network=none --pull=false -f "$ctx/Dockerfile" -t "$new" "$ctx"
  docker run --rm --pull=never --network none --read-only --cap-drop ALL --security-opt no-new-privileges --entrypoint cat "$new" /tmp/lysle-uuid9-patch-proof.json > "$out/patch-proof.json"
  jq -e '.publisher_bytes_verified and .old_target_files==76 and .new_target_files==190 and .target_roots==1 and .local_parent_manifests==5 and .non_target_bytes_and_metadata_equal and .only_root_uuid_selector_changed and .retained_nested_uuid_roots==3 and .verified_uuid_cli_links==9 and (.formal_repair|not)' "$out/patch-proof.json"
  docker image inspect "$new" --format '{{.Id}}' > "$out/image-id.txt"
  docker image inspect "$base" --format '{{.Id}}' | cmp - "$prior/image-id.txt"
  measure "$base" "$out" control
  measure "$new" "$out" candidate
  python3 "$scripts/r98-uuid9-joint-evidence.py" verify "$expected" "$out/control-npm.json" "$out/control-physical.json" "$out/candidate-npm.json" "$out/candidate-physical.json" "$out/strict-image-verdict.json" image
  for label in original candidate; do
    image="$base";if test "$label" = candidate; then image="$new";fi
    probe "$image" r98-uuid9-native-consumer-probe.mjs "$out/$label-probe.json"
    probe "$image" r98-uuid8-joint-consumer-probe.mjs "$out/$label-uuid8-probe.json"
  done
  python3 - <<'PY'
import hashlib,json,pathlib,subprocess
p=pathlib.Path("r26-source-evidence");o=p/"r98-uuid9-joint";ctx=pathlib.Path("r98-uuid9-joint-build");expected=pathlib.Path("r98-uuid9-joint-expected");base="lysle-r98/anythingllm:uuid48-joint";new="lysle-r98/anythingllm:uuid49-joint"
def run(*a):return subprocess.check_output(a)
def cfg(t):return json.loads(run("docker","image","inspect",t))[0]["Config"]
c,d=cfg(base),cfg(new)
for k in ("Entrypoint","Cmd","WorkingDir","Healthcheck","ExposedPorts","Volumes","Labels","StopSignal","User","Env"):assert c.get(k)==d.get(k),k
def oslist(t):return run("docker","run","--rm","--pull=never","--network","none","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges","--entrypoint","dpkg-query",t,"-W")
assert oslist(base)==oslist(new)
def read(t,n):return run("docker","run","--rm","--pull=never","--network","none","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges","--entrypoint","cat",t,"/app/server/"+n)
for n,a,b in (("package.json","original-joint-package.json","candidate-joint-package.json"),("yarn.lock","original.lock","candidate.lock")):
    old=(ctx/a).read_bytes();candidate=(ctx/b).read_bytes()
    assert read(base,n)==old and read(new,n)==candidate
    h1,h2=hashlib.sha256(old).hexdigest(),hashlib.sha256(candidate).hexdigest()
    for file in ("r34-candidate-source-lock.sha256","installed-frozen.sha256"):
        q=p/file;s=q.read_text();before=o/("before-"+file)
        if not before.exists():before.write_text(s)
        assert s.count(h1+"  "+n)==1;q.write_text(s.replace(h1+"  "+n,h2+"  "+n))
def load(f):return json.loads(f.read_bytes())
for label in ("original","candidate"):
    actual=load(o/(label+"-probe.json"));exp=load(expected/(label+"-probe.json"))
    assert actual["assertions"]==exp["assertions"]==149 and actual["node"]=="v24.24.0"
    assert {k:v for k,v in actual.items() if k!="node"}=={k:v for k,v in exp.items() if k!="node"}
    nested=load(o/(label+"-uuid8-probe.json"));assert nested==load(expected/"accepted48-joint-probe.json") and nested["assertions"]==54
conf=pathlib.Path("r42-image-tags.yml");t=conf.read_text();assert t.count(base)==1;conf.write_text(t.replace(base,new))
(o/"image-config-proof.json").write_text(json.dumps({"image_config_equal":True,"os_package_inventory_equal":True,"only_expected_root_and_lock_updated":True,"actual_image_node":"v24.24.0","actual_consumer_assertions_each":149,"retained_nested_assertions_each":54,"formal_repair":False},indent=2))
PY
  ;;
restored)
  cd anything-llm/docker
  evidence="$GITHUB_WORKSPACE/r26-source-evidence"
  compose=(docker compose -f docker-compose.yml -f ../../engineering/integrations/intelligence/compose.test-overlay.yml -f ../../engineering/integrations/intelligence/compose.r9-test-only.yml -f ../../engineering/integrations/security/r13-http-test/compose.overlay.yml -f ../../engineering/integrations/security/r17-network-test/compose.overlay.yml -f "$GITHUB_WORKSPACE/r42-image-tags.yml")
  container="$("${compose[@]}" ps -q anything-llm)"
  test -n "$container";docker inspect "$container" --format '{{.Image}}' | cmp - "$out/image-id.txt"
  "${compose[@]}" exec -T anything-llm sh -c 'cd /app/server && npm ls --all --omit=dev --json' > "$out/restored-npm.json"
  "${compose[@]}" exec -T anything-llm node - < "$GITHUB_WORKSPACE/r83-mcp-build/inventory.cjs" > "$out/restored-physical.json"
  python3 "$scripts/r98-uuid9-joint-evidence.py" verify "$expected" "$out/candidate-npm.json" "$out/candidate-physical.json" "$out/restored-npm.json" "$out/restored-physical.json" "$out/restored-topology.json" restored
  "${compose[@]}" exec -T anything-llm sh -c 'cd /app/server && sha256sum package.json yarn.lock utils/vectorDbProviders/astra/index.js utils/telegramBot/index.js jobs/handle-telegram-chat.js utils/vectorDbProviders/chroma/index.js node_modules/combine-errors/License.md' > "$out/restored-frozen.sha256"
  cmp "$out/restored-frozen.sha256" "$evidence/installed-frozen.sha256"
  "${compose[@]}" exec -T anything-llm sh -c 'cd /app/server && node --experimental-import-meta-resolve --input-type=module -' < "$scripts/r98-uuid9-native-consumer-probe.mjs" > "$out/restored-probe.json"
  "${compose[@]}" exec -T anything-llm sh -c 'cd /app/server && node --experimental-import-meta-resolve --input-type=module -' < "$scripts/r98-uuid8-joint-consumer-probe.mjs" > "$out/restored-uuid8-probe.json"
  cmp "$out/candidate-probe.json" "$out/restored-probe.json"
  cmp "$out/candidate-uuid8-probe.json" "$out/restored-uuid8-probe.json"
  jq -e '.original_joint_gates_passed and .same_running_image_after_recovery and .live_native_relink_and_pixels_passed' "$evidence/r86-unified/summary.json"
  cd "$GITHUB_WORKSPACE"
  # Remeasure the retained control separately, not as the restored live image.
  docker image inspect "$base" --format '{{.Id}}' | cmp - "$prior/image-id.txt"
  measure "$base" "$out" retained48
  cmp "$out/control-npm.json" "$out/retained48-npm.json"
  cmp "$out/control-physical.json" "$out/retained48-physical.json"
  probe "$base" r98-uuid8-joint-consumer-probe.mjs "$out/retained48-uuid8-probe.json"
  cmp "$out/retained48-uuid8-probe.json" "$out/original-uuid8-probe.json"
  ;;
scan)
  jq -e '.original_joint_gates_passed and .actual_dual_node_red_running_after_recovery and .actual_protected_renovate_extraction_after_recovery and .intelligence_inventory_retained_control_only and .same_snapshot_matches==153' r98-dual-work/summary.json
  jq -e '.stage=="restored" and .logical_paths==2177 and .physical_roots==1045 and .identities==921 and .non_target_graph_differences==0 and .non_target_manifest_differences==0' "$out/restored-topology.json"
  # Derive retained48 scope from the actual restored dual services and the
  # independently remeasured, separate UUID48 image, then the live UUID49.
  python3 "$scripts/r98-uuid8-joint-evidence.py" scope r98-uuid-joint-expected "$out/retained48-physical.json" r98-dual-work/scope.json "$out/control-scan-input.json"
  python3 - "$out" r98-dual-work/scope.json <<'PY'
import pathlib,sys,json
o=pathlib.Path(sys.argv[1]);s=json.loads(pathlib.Path(sys.argv[2]).read_bytes());a=json.loads((o/"retained48-physical.json").read_bytes());assert not a["gaps"]
s["merged-intelligence"]=sorted({("npm",r["name"],r["version"]) for r in a["rows"]})
(o/"actual-retained48-scope.json").write_text(json.dumps(s,sort_keys=True,indent=2))
PY
  python3 "$scripts/r98-uuid9-joint-evidence.py" scope "$expected" "$out/restored-physical.json" "$out/actual-retained48-scope.json" "$out/candidate-scan-input.json" candidate
  for p in r98-yaml-fresh r98-yaml-scanner; do (cd "$p"; sha256sum --strict --check SHA256SUMS); done
  test "$(sha256sum r98-yaml-scanner/osv-scanner | cut -d' ' -f1)" = fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8
  scan control
  scan candidate
  cp "$out/candidate-osv-result.json" "$out/osv-result.json"
  cp "$out/candidate-scan-verdict.json" "$out/scan-verdict.json"
  jq -e '.identities==2281 and .remaining_matches==151 and (.removed|length)==1 and (.introduced|length)==0' "$out/scan-verdict.json"
  printf '%s\n' '{"original_joint_gates_passed":true,"actual_uuid49_candidate_used_for_joint_runtime_and_recovery":true,"retained_uuid48_separate_control_only":true,"actual_restored_root_consumer_assertions":149,"actual_restored_nested_consumer_assertions":54,"actual_post_recovery_full_scan":true,"actual_dual_node_red_running_after_recovery":true,"actual_protected_renovate_extraction_after_recovery":true,"same_snapshot_matches":151,"identities":2281,"ordinary_yarn_only_gate_passed":false,"explicit_frozen_placement_reconstruction_verified":true,"independent_acceptance_required":true,"formal_repair":false,"production_clearance":false,"distribution_clearance":false}' > "$out/summary.json"
  (cd "$out"; find . -type f ! -path './SHA256SUMS' -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS)
  ;;
*) exit 2;;
esac
