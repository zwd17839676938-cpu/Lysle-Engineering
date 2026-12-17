#!/usr/bin/env bash
set -euo pipefail
cd "$GITHUB_WORKSPACE"
s="$PWD/r98-multer51-joint-engineering/scripts"
expected="$PWD/r98-multer51-joint-expected"
ctx="$PWD/r98-multer51-joint-build"
out="$PWD/r26-source-evidence/r98-multer51-joint"
prior="$PWD/r26-source-evidence/r98-ajv8-joint"
base=lysle-r98/anythingllm:ajv50-joint
new=lysle-r98/anythingllm:multer51-joint
opts=(--rm --pull=never --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=256m --cap-drop ALL --security-opt no-new-privileges --user 1000:1000 --workdir /app/server)
measure() {
  local image="$1" label="$2"
  docker run "${opts[@]}" --entrypoint sh "$image" -c 'npm_config_cache=/tmp/npm npm ls --all --omit=dev --json' > "$out/$label-npm.json"
  docker run "${opts[@]}" --mount "type=bind,source=$GITHUB_WORKSPACE/r83-mcp-build/inventory.cjs,target=/tmp/lysle-inventory.cjs,readonly" --entrypoint node "$image" /tmp/lysle-inventory.cjs > "$out/$label-physical.json"
}
probe() {
  local image="$1" label="$2"
  docker run "${opts[@]}" -i --entrypoint node "$image" - < "$s/r98-multer-repair51-consumer-probe.cjs" > "$out/$label-probe.json"
  docker run "${opts[@]}" -i --entrypoint sh "$image" -c 'node - /app/server /tmp/wrapper.json && cat /tmp/wrapper.json' < "$s/r98-multer-repair51-original-wrapper-probe.cjs" > "$out/$label-wrapper.json"
  for key in ajv uuid9 uuid8; do
    case "$key" in
      ajv) file=r98-ajv8-repair50-consumer-probe.mjs;;
      uuid9) file=r98-uuid9-native-consumer-probe.mjs;;
      uuid8) file=r98-uuid8-joint-consumer-probe.mjs;;
    esac
    docker run "${opts[@]}" -i --entrypoint node "$image" --experimental-import-meta-resolve --input-type=module - < "$PWD/r98-ajv8-joint-engineering/scripts/$file" > "$out/$label-$key-probe.json"
    if test "$key" = ajv; then
      cmp "$out/$label-$key-probe.json" "$expected/retained-candidate-probe.json"
    else
      cmp "$out/$label-$key-probe.json" "$expected/retained-candidate-$key-probe.json"
    fi
  done
}
case "$1" in
prepare)
  test "$(git -C r98-multer51-joint-engineering hash-object manifests/r98-ajv8-repair50-accepted-baseline.json)" = 56433d14710966e77d6f7c963d7167e9a91727c2
  gh api "repos/$GITHUB_REPOSITORY/actions/runs/50065359525" | jq -e '.status=="completed" and .conclusion=="success" and .head_sha=="895071ba009d70abda6a53ef32de4d408cd07ac2"'
  gh api "repos/$GITHUB_REPOSITORY/actions/jobs/154346541716" | jq -e '.run_id==50065359525 and .conclusion=="success" and ([.steps[]|select(.conclusion=="success")]|length)==102 and ([.steps[]|select(.conclusion=="failure")]|length)==0 and ([.steps[]|select(.number==91 and .conclusion=="success")]|length)==1'
  for pair in 49902670768:153793778807:188 49914864679:153837721527:13 50067070529:154352493733:22 50068578963:154357747262:13; do
    IFS=: read -r run job count <<< "$pair"
    gh api "repos/$GITHUB_REPOSITORY/actions/jobs/$job" | jq -e --argjson run "$run" --argjson count "$count" '.run_id==$run and .conclusion=="success" and ([.steps[]|select(.conclusion=="success")]|length)==$count and ([.steps[]|select(.conclusion=="failure")]|length)==0'
  done
  mkdir -m 0700 r98-multer51-joint-originals
  for id in 17123486416 17051460613 17053109756; do
    gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/$id/zip" > "r98-multer51-joint-originals/$id.zip"
  done
  env -u GH_TOKEN -u GITHUB_TOKEN python3 "$s/r98-multer-repair51-joint-evidence.py" prepare r98-multer51-joint-originals "$ctx" "$expected"
  ;;
build)
  mkdir -p "$out"
  cp "$expected/binding.json" "$out/"
  docker image inspect "$base" --format '{{.Id}}' | cmp - "$prior/image-id.txt"
  measure "$base" control
  python3 "$s/r98-multer-repair51-joint-evidence.py" verify "$expected" "$out/control-npm.json" "$out/control-physical.json" "$out/control-topology.json" control
  cmp "$out/control-npm.json" "$expected/control-npm.json"
  cp "$s/r98-multer-repair51-joint-image-patch.cjs" "$ctx/apply.cjs"
  cat > "$ctx/Dockerfile" <<'DOCKER'
FROM lysle-r98/anythingllm:ajv50-joint
RUN --network=none --mount=type=bind,source=.,target=/tmp/r98-multer51-input,readonly node /tmp/r98-multer51-input/apply.cjs /app/server /tmp/r98-multer51-input > /tmp/lysle-multer51-patch-proof.json
DOCKER
  docker build --network=none --pull=false -f "$ctx/Dockerfile" -t "$new" "$ctx"
  docker run "${opts[@]}" --entrypoint cat "$new" /tmp/lysle-multer51-patch-proof.json > "$out/patch-proof.json"
  jq -e '.publisher_bytes_verified and .publisher_closure_roots==23 and .actual_target_publisher_files==12 and (.removed_physical_roots|length)==7 and .non_target_bytes_and_metadata_equal and .nested_preserved and .actual_root_selector_only_changed and .candidate_lock_exact and (.formal_repair|not)' "$out/patch-proof.json"
  docker image inspect "$new" --format '{{.Id}}' > "$out/image-id.txt"
  measure "$new" candidate
  python3 "$s/r98-multer-repair51-joint-evidence.py" verify "$expected" "$out/candidate-npm.json" "$out/candidate-physical.json" "$out/candidate-topology.json" candidate
  probe "$base" original
  probe "$new" candidate
  for label in original candidate; do
    cmp "$out/$label-probe.json" "$expected/$label-probe.json"
    cmp "$out/$label-wrapper.json" "$expected/$label-wrapper.json"
  done
  python3 - <<'PY'
import hashlib,json,pathlib,subprocess
p=pathlib.Path("r26-source-evidence");o=p/"r98-multer51-joint";ctx=pathlib.Path("r98-multer51-joint-build");base="lysle-r98/anythingllm:ajv50-joint";new="lysle-r98/anythingllm:multer51-joint"
def run(*a):return subprocess.check_output(a)
def cfg(t):return json.loads(run("docker","image","inspect",t))[0]["Config"]
c,d=cfg(base),cfg(new)
for k in ("Entrypoint","Cmd","WorkingDir","Healthcheck","ExposedPorts","Volumes","Labels","StopSignal","User","Env"):assert c.get(k)==d.get(k),k
def oslist(t):return run("docker","run","--rm","--pull=never","--network","none","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges","--entrypoint","dpkg-query",t,"-W")
assert oslist(base)==oslist(new)
def read(t,n):return run("docker","run","--rm","--pull=never","--network","none","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges","--entrypoint","cat",t,"/app/server/"+n)
for n,a,b in (("package.json","original-joint-package.json","candidate-joint-package.json"),("yarn.lock","original.lock","candidate.lock")):
 old=(ctx/a).read_bytes();candidate=(ctx/b).read_bytes();assert read(base,n)==old and read(new,n)==candidate
 h1,h2=hashlib.sha256(old).hexdigest(),hashlib.sha256(candidate).hexdigest()
 for name in ("r34-candidate-source-lock.sha256","installed-frozen.sha256"):
  q=p/name;t=q.read_text();before=o/("before-"+name)
  if not before.exists():before.write_text(t)
  assert t.count(h1+"  "+n)==1;q.write_text(t.replace(h1+"  "+n,h2+"  "+n))
conf=pathlib.Path("r42-image-tags.yml");t=conf.read_text();assert t.count(base)==1;conf.write_text(t.replace(base,new))
(o/"image-config-proof.json").write_text(json.dumps({"image_config_equal":True,"os_package_inventory_equal":True,"only_expected_root_and_lock_updated":True,"actual_joint_multer_consumer_assertions_each":40,"actual_joint_original_middleware_exports":6,"assertions_each":46,"formal_repair":False},indent=2))
PY
  ;;
restored)
  cd anything-llm/docker
  compose=(docker compose -f docker-compose.yml -f ../../engineering/integrations/intelligence/compose.test-overlay.yml -f ../../engineering/integrations/intelligence/compose.r9-test-only.yml -f ../../engineering/integrations/security/r13-http-test/compose.overlay.yml -f ../../engineering/integrations/security/r17-network-test/compose.overlay.yml -f "$GITHUB_WORKSPACE/r42-image-tags.yml")
  container="$("${compose[@]}" ps -q anything-llm)";test -n "$container";docker inspect "$container" --format '{{.Image}}' | cmp - "$out/image-id.txt"
  "${compose[@]}" exec -T anything-llm sh -c 'cd /app/server && npm ls --all --omit=dev --json' > "$out/restored-npm.json"
  "${compose[@]}" exec -T anything-llm node - < "$GITHUB_WORKSPACE/r83-mcp-build/inventory.cjs" > "$out/restored-physical.json"
  cmp "$out/candidate-npm.json" "$out/restored-npm.json"
  cmp "$out/candidate-physical.json" "$out/restored-physical.json"
  python3 "$s/r98-multer-repair51-joint-evidence.py" verify "$expected" "$out/restored-npm.json" "$out/restored-physical.json" "$out/restored-topology.json" candidate
  "${compose[@]}" exec -T anything-llm sh -c 'cd /app/server && sha256sum package.json yarn.lock utils/vectorDbProviders/astra/index.js utils/telegramBot/index.js jobs/handle-telegram-chat.js utils/vectorDbProviders/chroma/index.js node_modules/combine-errors/License.md' > "$out/restored-frozen.sha256"
  cmp "$out/restored-frozen.sha256" "$GITHUB_WORKSPACE/r26-source-evidence/installed-frozen.sha256"
  for key in ajv uuid9 uuid8; do
    case "$key" in ajv) f=r98-ajv8-repair50-consumer-probe.mjs;; uuid9) f=r98-uuid9-native-consumer-probe.mjs;; uuid8) f=r98-uuid8-joint-consumer-probe.mjs;; esac
    "${compose[@]}" exec -T anything-llm sh -c 'cd /app/server && node --experimental-import-meta-resolve --input-type=module -' < "$GITHUB_WORKSPACE/r98-ajv8-joint-engineering/scripts/$f" > "$out/live-restored-$key-probe.json"
    cmp "$out/candidate-$key-probe.json" "$out/live-restored-$key-probe.json"
  done
  cd "$GITHUB_WORKSPACE"
  probe "$new" restored
  for k in probe wrapper ajv-probe uuid9-probe uuid8-probe;do cmp "$out/candidate-$k.json" "$out/restored-$k.json";done
  docker image inspect "$base" --format '{{.Id}}' | cmp - "$prior/image-id.txt"
  measure "$base" retained50
  cmp "$out/control-npm.json" "$out/retained50-npm.json";cmp "$out/control-physical.json" "$out/retained50-physical.json"
  probe "$base" retained50
  for k in probe wrapper ajv-probe uuid9-probe uuid8-probe;do cmp "$out/original-$k.json" "$out/retained50-$k.json";done
  ;;
scan)
  jq -e '.original_joint_gates_passed and .actual_dual_node_red_running_after_recovery and .actual_protected_renovate_extraction_after_recovery and .intelligence_inventory_retained_control_only and .same_snapshot_matches==153' r98-dual-work/summary.json
  jq -e '.original_joint_gates_passed and .same_running_image_after_recovery and .live_native_relink_and_pixels_passed' r26-source-evidence/r86-unified/summary.json
  python3 "$s/r98-multer-repair51-joint-evidence.py" make_scope "$expected" "$out/retained50-physical.json" r98-dual-work/scope.json "$out/control-scan-input.json" control
  python3 "$s/r98-multer-repair51-joint-evidence.py" make_scope "$expected" "$out/restored-physical.json" r98-dual-work/scope.json "$out/candidate-scan-input.json" candidate
  for p in r98-yaml-fresh r98-yaml-scanner; do (cd "$p"; sha256sum --strict --check SHA256SUMS); done
  test "$(sha256sum r98-yaml-scanner/osv-scanner | cut -d' ' -f1)" = fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8
  for l in control candidate;do
    set +e
    sudo unshare --net -- setpriv --reuid "$(id -u)" --regid "$(id -g)" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME="$RUNNER_TEMP" OSV_SCALIBR_LOCAL_DB_CACHE_DIRECTORY="$PWD/r98-yaml-fresh/db" "$PWD/r98-yaml-scanner/osv-scanner" scan source --offline --all-packages --format=json -L "osv-scanner:$out/$l-scan-input.json" > "$out/$l-osv-result.json" 2> "$out/$l-osv-stderr.txt"
    rc=$?
    set -e
    test "$rc" = 0 || test "$rc" = 1
    if grep -Ei 'could not load db|Error during extraction|failed to load' "$out/$l-osv-stderr.txt";then exit 1;fi
    python3 "$s/r98-multer-repair51-joint-evidence.py" scan "$expected" "$out/$l-osv-result.json" "$out/$l-scan-verdict.json" "$l"
  done
  jq -e '.actual_identities==2280 and .remaining_matches==150' "$out/control-scan-verdict.json"
  jq -e '.actual_identities==2278 and .remaining_matches==139' "$out/candidate-scan-verdict.json"
  cp "$out/candidate-osv-result.json" "$out/osv-result.json"
  printf '%s\n' '{"original_joint_gates_passed":true,"actual_multer51_candidate_used_for_joint_runtime_and_recovery":true,"retained_ajv50_separate_control_only":true,"actual_original_middleware_exports":6,"assertions_each":46,"actual_post_recovery_full_scan":true,"actual_dual_node_red_running_after_recovery":true,"actual_protected_renovate_extraction_after_recovery":true,"same_snapshot_matches":139,"identities":2278,"independent_acceptance_required":true,"formal_repair":false,"production_clearance":false,"distribution_clearance":false}' > "$out/summary.json"
  (cd "$out"; find . -type f ! -path './SHA256SUMS' -print0 | sort -z | xargs -0 -r sha256sum > SHA256SUMS)
  ;;
*) exit 2;;
esac
