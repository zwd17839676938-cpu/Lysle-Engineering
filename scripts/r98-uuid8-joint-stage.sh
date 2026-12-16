#!/usr/bin/env bash
set -euo pipefail
cd "$GITHUB_WORKSPACE"
scripts="$PWD/r98-uuid-joint-engineering/scripts"
expected="$PWD/r98-uuid-joint-expected"
ctx="$PWD/r98-uuid-joint-build"
out="$PWD/r26-source-evidence/r98-uuid-joint"
base=lysle-r98/anythingllm:css-joint
new=lysle-r98/anythingllm:uuid48-joint
case "$1" in
prepare)
  for pair in 49687859511:153053694925:174 49694196641:153075212347:10 49803750612:153442309988:75 49807521819:153455488056:81 49813123075:153475171892:81; do
    IFS=: read -r run job count <<< "$pair"
    gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run" | jq -e --argjson id "$run" '.id==$id and .status=="completed" and .conclusion=="success"'
    gh api "repos/$GITHUB_REPOSITORY/actions/jobs/$job" | jq -e --argjson run "$run" --argjson count "$count" '.run_id==$run and .conclusion=="success" and ([.steps[]|select(.conclusion=="success")]|length)==$count and ([.steps[]|select(.conclusion=="failure")]|length)==0'
  done
  gh api "repos/$GITHUB_REPOSITORY/actions/runs/49805618192" | jq -e '.status=="completed" and .conclusion=="failure"'
  jq -e '.repair_number==47 and .acceptance.accepted and .new_baseline.remaining_matches==153 and .new_baseline.identities==2282' r98-uuid-joint-engineering/manifests/r98-css-what-repair47-accepted-baseline.json
  mkdir -m 0700 r98-uuid-joint-originals
  for id in 16952848985 16941945850 16952445250 16951223092 17006964093; do
    gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/$id/zip" > "r98-uuid-joint-originals/$id.zip"
  done
  env -u GH_TOKEN -u GITHUB_TOKEN python3 "$scripts/r98-uuid8-joint-evidence.py" prepare r98-uuid-joint-originals "$ctx" "$expected" "$scripts/r98-uuid8-native-candidate.py"
  ;;
build)
  mkdir -p "$out"
  cp "$scripts/r98-uuid8-joint-image-patch.cjs" "$ctx/apply.cjs"
  cat > "$ctx/Dockerfile" <<'DOCKER'
FROM lysle-r98/anythingllm:css-joint
RUN --network=none --mount=type=bind,source=.,target=/tmp/r98-uuid-input,readonly node /tmp/r98-uuid-input/apply.cjs /app/server /tmp/r98-uuid-input > /tmp/lysle-uuid-patch-proof.json
DOCKER
  docker build --network=none --pull=false -f "$ctx/Dockerfile" -t "$new" "$ctx"
  docker run --rm --pull=never --network none --read-only --cap-drop ALL --security-opt no-new-privileges --entrypoint cat "$new" /tmp/lysle-uuid-patch-proof.json > "$out/patch-proof.json"
  jq -e '.publisher_bytes_verified and .old_target_files==66 and .new_target_files==190 and .target_roots==3 and .local_parent_manifests==3 and .non_target_bytes_and_metadata_equal and .original_root_manifest_unchanged and (.formal_repair|not)' "$out/patch-proof.json"
  docker image inspect "$new" --format '{{.Id}}' > "$out/image-id.txt"
  docker image inspect "$base" --format '{{.Id}}' | cmp - r26-source-evidence/r98-css-joint/image-id.txt
  docker run --rm --pull=never --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=128m --cap-drop ALL --security-opt no-new-privileges --user 1000:1000 --workdir /app/server --entrypoint sh "$new" -c 'npm_config_cache=/tmp/npm npm ls --all --omit=dev --json' > "$out/candidate-npm.json"
  docker run --rm --pull=never --network none --read-only --cap-drop ALL --security-opt no-new-privileges --user 1000:1000 --mount "type=bind,source=$PWD/r83-mcp-build/inventory.cjs,target=/tmp/lysle-inventory.cjs,readonly" --entrypoint node "$new" /tmp/lysle-inventory.cjs > "$out/candidate-physical.json"
  python3 "$scripts/r98-uuid8-joint-evidence.py" verify "$expected" r26-source-evidence/r98-css-joint/candidate-npm.json r26-source-evidence/r98-css-joint/candidate-physical.json "$out/candidate-npm.json" "$out/candidate-physical.json" "$out/strict-image-verdict.json" image
  for label in original candidate; do
    image="$base";if test "$label" = candidate; then image="$new";fi
    docker run --rm -i --pull=never --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=128m --cap-drop ALL --security-opt no-new-privileges --user 1000:1000 --workdir /app/server --entrypoint node "$image" --experimental-import-meta-resolve --input-type=module - < "$scripts/r98-uuid8-joint-consumer-probe.mjs" > "$out/$label-probe.json"
  done
  python3 - <<'PY'
import hashlib,json,pathlib,subprocess
p=pathlib.Path("r26-source-evidence");o=p/"r98-uuid-joint";ctx=pathlib.Path("r98-uuid-joint-build");expected=pathlib.Path("r98-uuid-joint-expected");base="lysle-r98/anythingllm:css-joint";new="lysle-r98/anythingllm:uuid48-joint"
def run(*a):return subprocess.check_output(a)
def cfg(t):return json.loads(run("docker","image","inspect",t))[0]["Config"]
c,d=cfg(base),cfg(new)
for k in ("Entrypoint","Cmd","WorkingDir","Healthcheck","ExposedPorts","Volumes","Labels","StopSignal","User","Env"):assert c.get(k)==d.get(k),k
def oslist(t):return run("docker","run","--rm","--pull=never","--network","none","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges","--entrypoint","dpkg-query",t,"-W")
assert oslist(base)==oslist(new)
def read(t,n):return run("docker","run","--rm","--pull=never","--network","none","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges","--entrypoint","cat",t,"/app/server/"+n)
assert read(base,"package.json")==read(new,"package.json")
old=(ctx/"original.lock").read_bytes();candidate=(ctx/"candidate.lock").read_bytes()
assert read(base,"yarn.lock")==old and read(new,"yarn.lock")==candidate
a,b=hashlib.sha256(old).hexdigest(),hashlib.sha256(candidate).hexdigest()
for n in ("r34-candidate-source-lock.sha256","installed-frozen.sha256"):
    q=p/n;s=q.read_text();(o/("before-"+n)).write_text(s);assert s.count(a+"  yarn.lock")==1;q.write_text(s.replace(a+"  yarn.lock",b+"  yarn.lock"))
probes=[json.loads((o/(label+"-probe.json")).read_bytes()) for label in ("original","candidate")]
assert probes[0]["node"]==probes[1]["node"]
for label,actual in zip(("original","candidate"),probes):
    exp=json.loads((expected/(label+"-probe.json")).read_bytes())
    assert actual["assertions"]==54 and exp["assertions"]==51
    assert {k:v for k,v in actual.items() if k not in ("node","assertions")}=={k:v for k,v in exp.items() if k not in ("node","assertions")}
conf=pathlib.Path("r42-image-tags.yml");t=conf.read_text();assert t.count(base)==1;conf.write_text(t.replace(base,new))
(o/"image-config-proof.json").write_text(json.dumps({"image_config_equal":True,"os_package_inventory_equal":True,"only_expected_lock_updated":True,"actual_image_node":probes[0]["node"],"actual_consumer_assertions_each":54,"formal_repair":False},indent=2))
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
  python3 "$scripts/r98-uuid8-joint-evidence.py" verify "$expected" "$out/candidate-npm.json" "$out/candidate-physical.json" "$out/restored-npm.json" "$out/restored-physical.json" "$out/restored-topology.json" restored
  "${compose[@]}" exec -T anything-llm sh -c 'cd /app/server && sha256sum package.json yarn.lock utils/vectorDbProviders/astra/index.js utils/telegramBot/index.js jobs/handle-telegram-chat.js utils/vectorDbProviders/chroma/index.js node_modules/combine-errors/License.md' > "$out/restored-frozen.sha256"
  cmp "$out/restored-frozen.sha256" "$evidence/installed-frozen.sha256"
  "${compose[@]}" exec -T anything-llm sh -c 'cd /app/server && node --experimental-import-meta-resolve --input-type=module -' < "$scripts/r98-uuid8-joint-consumer-probe.mjs" > "$out/restored-probe.json"
  cmp "$out/candidate-probe.json" "$out/restored-probe.json"
  jq -e '.original_joint_gates_passed and .same_running_image_after_recovery and .live_native_relink_and_pixels_passed' "$evidence/r86-unified/summary.json"
  ;;
scan)
  jq -e '.original_joint_gates_passed and .actual_dual_node_red_running_after_recovery and .actual_protected_renovate_extraction_after_recovery and .intelligence_inventory_retained_control_only and .same_snapshot_matches==153' r98-dual-work/summary.json
  jq -e '.stage=="restored" and .logical_paths==2177 and .physical_roots==1045 and .identities==922 and .non_target_graph_differences==0 and .non_target_manifest_differences==0' "$out/restored-topology.json"
  python3 "$scripts/r98-uuid8-joint-evidence.py" scope "$expected" "$out/restored-physical.json" r98-dual-work/scope.json "$out/scan-input.json"
  for p in r98-yaml-fresh r98-yaml-scanner; do (cd "$p"; sha256sum --strict --check SHA256SUMS); done
  test "$(sha256sum r98-yaml-scanner/osv-scanner | cut -d' ' -f1)" = fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8
  set +e
  sudo unshare --net -- setpriv --reuid "$(id -u)" --regid "$(id -g)" --clear-groups --no-new-privs env -i PATH=/usr/bin:/bin HOME="$RUNNER_TEMP" OSV_SCALIBR_LOCAL_DB_CACHE_DIRECTORY="$PWD/r98-yaml-fresh/db" "$PWD/r98-yaml-scanner/osv-scanner" scan source --offline --all-packages --format=json -L "osv-scanner:$out/scan-input.json" > "$out/osv-result.json" 2> "$out/osv-stderr.txt"
  rc=$?
  set -e
  test "$rc" = 0 || test "$rc" = 1
  if grep -Ei 'could not load db|Error during extraction|failed to load' "$out/osv-stderr.txt"; then exit 1; fi
  python3 "$scripts/r98-uuid8-joint-evidence.py" scan "$expected" "$out/osv-result.json" "$out/scan-verdict.json" "$scripts/r98-uuid8-native-candidate.py"
  jq -e '.identities==2282 and .remaining_matches==152 and (.removed|length)==1 and (.introduced|length)==0' "$out/scan-verdict.json"
  printf '%s\n' '{"original_joint_gates_passed":true,"actual_uuid_candidate_used_for_joint_runtime_and_recovery":true,"actual_restored_uuid_consumer_assertions":54,"actual_post_recovery_full_scan":true,"actual_dual_node_red_running_after_recovery":true,"actual_protected_renovate_extraction_after_recovery":true,"same_snapshot_matches":152,"identities":2282,"ordinary_yarn_only_gate_passed":false,"explicit_frozen_placement_reconstruction_verified":true,"independent_acceptance_required":true,"formal_repair":false,"production_clearance":false,"distribution_clearance":false}' > "$out/summary.json"
  (cd "$out"; find . -type f ! -path './SHA256SUMS' -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS)
  ;;
*) exit 2;;
esac
