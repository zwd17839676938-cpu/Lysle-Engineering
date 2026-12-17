#!/usr/bin/env bash
set -euo pipefail
cd "$GITHUB_WORKSPACE"
scripts="$PWD/r98-multer51-engineering/scripts"
old="$PWD/source/anythingllm/server-r98-ajv8-frozen-replay"
candidate="$PWD/source/anythingllm/server-r98-multer51-candidate"
input="$PWD/r98-multer51-input"
out="$PWD/evidence/r98-multer51-native"
offline() { sudo unshare --net -- setpriv --reuid "$(id -u)" --regid "$(id -g)" --clear-groups --no-new-privs --bounding-set=-all env -i PATH="$PATH" HOME="$RUNNER_TEMP/r74-home" "$@"; }
loopback() { sudo unshare --net -- bash -c 'set -e; ip link set lo up; cd "$5"; exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --bounding-set=-all env -i PATH="$3" HOME="$4" node "$6"' _ "$(id -u)" "$(id -g)" "$PATH" "$RUNNER_TEMP/r74-home" "$1" "$scripts/r98-multer-repair51-consumer-probe.cjs"; }
case "$1" in
prepare)
  test "$(git -C r98-multer51-engineering hash-object manifests/r98-ajv8-repair50-accepted-baseline.json)" = 56433d14710966e77d6f7c963d7167e9a91727c2
  mkdir -m 0700 r98-multer51-originals
  for pair in 49899731124:153783021795:91 49902670768:153793778807:188 49914864679:153837721527:13 49919398417:153853670787:11 49920248571:153856626718:9; do
    IFS=: read -r run job count <<< "$pair"
    gh api "repos/$GITHUB_REPOSITORY/actions/runs/$run" | jq -e '.status=="completed" and .conclusion=="success"'
    gh api "repos/$GITHUB_REPOSITORY/actions/jobs/$job" | jq -e --argjson run "$run" --argjson count "$count" '.run_id==$run and .conclusion=="success" and ([.steps[]|select(.conclusion=="success")]|length)==$count and ([.steps[]|select(.conclusion=="failure")]|length)==0'
  done
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/17053109756/zip" > r98-multer51-originals/17053109756.zip
  gh api "repos/$GITHUB_REPOSITORY/actions/jobs/153862852854" | jq -e '.run_id==49922012859 and .conclusion=="failure" and ([.steps[]|select(.number==84 and .conclusion=="failure")]|length)==1'
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/17058500718/zip" > r98-multer51-originals/17058500718.zip
  gh api "repos/$GITHUB_REPOSITORY/actions/jobs/153905427546" | jq -e '.run_id==49934230777 and .conclusion=="failure" and ([.steps[]|select(.number==84 and .conclusion=="failure")]|length)==1'
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/17061878583/zip" > r98-multer51-originals/17061878583.zip
  gh api "repos/$GITHUB_REPOSITORY/actions/jobs/153931994704" | jq -e '.run_id==49941955865 and .conclusion=="failure" and ([.steps[]|select(.number==84 and .conclusion=="failure")]|length)==1'
  gh api --method GET "repos/$GITHUB_REPOSITORY/actions/artifacts/17065432158/zip" > r98-multer51-originals/17065432158.zip
  env -u GH_TOKEN -u GITHUB_TOKEN python3 "$scripts/r98-multer-repair51-native-candidate.py" prep r98-multer51-originals/17053109756.zip "$input" r98-multer51-originals/17058500718.zip r98-multer51-originals/17061878583.zip r98-multer51-originals/17065432158.zip
  ;;
native)
  test "$(node --version)" = v24.22.3
  jq -e '.explicit_frozen_placement_reconstruction_verified and .actual_original_server_passed and .actual_full_scan_identities==2280 and .actual_remaining_matches==150 and (.ordinary_frozen_candidate_reinstall_verified|not)' "$PWD/evidence/r98-ajv8-frozen-replay/summary.json"
  cmp "$old/package.json" "$input/original-package.json"
  cmp "$old/yarn.lock" "$input/original.lock"
  cmp "$PWD/evidence/r98-ajv8-frozen-replay/candidate-physical.json" "$input/original-physical.json"
  test ! -e "$candidate"
  cp -a --reflink=auto "$old" "$candidate"
  offline python3 "$scripts/r98-multer-repair51-native-candidate.py" apply "$candidate" "$input" "$out"
  offline python3 "$scripts/r98-multer-repair51-native-candidate.py" edge_proof "$old" "$input" "$out" original
  offline python3 "$scripts/r98-multer-repair51-native-candidate.py" edge_proof "$candidate" "$input" "$out" candidate
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$old" > "$out/original-full-npm.json"
  loopback "$old" > "$out/original-probe.json"
  loopback "$candidate" > "$out/candidate-probe.json"
  offline bash -c 'set -e; cd "$1"; node --input-type=module -' _ "$candidate" < "$PWD/r98-ajv8-engineering/scripts/r98-ajv8-repair50-consumer-probe.mjs" > "$out/candidate-ajv-probe.json"
  offline bash -c 'set -e; cd "$1"; node --experimental-import-meta-resolve --input-type=module -' _ "$candidate" < "$PWD/r98-uuid9-engineering/scripts/r98-uuid9-native-consumer-probe.mjs" > "$out/candidate-uuid9-probe.json"
  offline bash -c 'set -e; cd "$1"; node --input-type=module -' _ "$candidate" < "$PWD/r98-uuid-engineering/scripts/r98-uuid8-consumer-probe.mjs" > "$out/candidate-uuid8-probe.json"
  set +e
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$candidate" > "$out/candidate-npm.json" 2> "$out/npm-ls-stderr.txt"
  rc=$?
  set -e
  printf '%s\n' "$rc" > "$out/npm-ls-exit.txt"
  test "$rc" = 0
  python3 "$scripts/r98-multer-repair51-native-candidate.py" verify "$candidate" "$input" "$out"
  test "$(sha256sum osv-scanner | cut -d' ' -f1)" = fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8
  set +e
  sudo unshare --net -- setpriv --reuid "$(id -u)" --regid "$(id -g)" --clear-groups --no-new-privs --bounding-set=-all env -i PATH=/usr/bin:/bin HOME="$RUNNER_TEMP" OSV_SCALIBR_LOCAL_DB_CACHE_DIRECTORY="$PWD/fresh/db" "$PWD/osv-scanner" scan source --offline --all-packages --format=json -L "osv-scanner:$out/scan-input.json" > "$out/osv-result.json" 2> "$out/osv-stderr.txt"
  rc=$?
  set -e
  test "$rc" = 0 || test "$rc" = 1
  if grep -Ei 'could not load db|Error during extraction|failed to load' "$out/osv-stderr.txt"; then exit 1; fi
  python3 "$scripts/r98-multer-repair51-native-candidate.py" scan "$input" "$out"
  sudo unshare --net -- bash -c 'set -e; ip link set lo up; exec setpriv --reuid "$1" --regid "$2" --clear-groups --no-new-privs --bounding-set=-all env -i PATH="$3" HOME="$4" bash "$5" "$6" "$7"' _ "$(id -u)" "$(id -g)" "$PATH" "$RUNNER_TEMP/r74-home" "$PWD/engineering/scripts/r98-yaml-original-server-test.sh" "$candidate" "$out"
  jq -e '.original_server_entrypoint and .sqlite_integrity and .disconnected_loopback and .ping and .unauthorized_workspace_403' "$out/original-server-verdict.json"
  cp "$out/candidate-npm.json" "$out/before-server-npm.json"
  cp "$out/candidate-physical.json" "$out/before-server-physical.json"
  cp "$out/candidate-resolution-proof.json" "$out/before-server-resolution-proof.json"
  offline python3 "$scripts/r98-multer-repair51-native-candidate.py" edge_proof "$candidate" "$input" "$out" candidate
  cmp "$out/candidate-resolution-proof.json" "$out/before-server-resolution-proof.json"
  offline bash -c 'cd "$1"; npm ls --all --omit=dev --json' _ "$candidate" > "$out/candidate-npm.json"
  python3 "$scripts/r98-multer-repair51-native-candidate.py" verify "$candidate" "$input" "$out"
  cmp "$out/candidate-npm.json" "$out/before-server-npm.json"
  cmp "$out/candidate-physical.json" "$out/before-server-physical.json"
  cmp "$old/package.json" "$input/original-package.json"
  cmp "$old/yarn.lock" "$input/original.lock"
  printf '%s\n' '{"native_candidate_gate":true,"actual_original_server_passed":true,"actual_full_scan_identities":2278,"actual_remaining_matches":139,"ordinary_yarn_only_gate_passed":false,"formal_repair":false,"frozen_replay_joint_and_independent_acceptance_required":true}' > "$out/summary.json"
  (cd "$out"; find . -type f ! -path './SHA256SUMS' -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)
  ;;
*) exit 2;;
esac
