#!/usr/bin/env bash
# R98 public synthetic tests only. Reuse R46 Gitea without downloading
# unrelated release assets or rebuilding the retained native executable.
set -euo pipefail
test "$RUNNER_ENVIRONMENT" = github-hosted
test "$GITHUB_REPOSITORY" = zwd17839676938-cpu/Lysle-Engineering
test "$(git hash-object integrations/project/r13-test/app.ini)" = c84cc0cd139aadc341d5d5e3ab70bda2dedd1817
test "$(git hash-object scripts/r98-gitea-coherent-restic-recovery.py)" = 775e933fe111a206dc74200d515f4fcd6618bfe1
test "$(git hash-object scripts/r98-gitea-online-restic-recovery.py)" = f9808747f5efe0f16493c14c95d11e73e304414d
test "$(git hash-object scripts/r98-gitea-online-fenced-recovery.py)" = 249f5b15ebeb979e0c2ffc1416e16cafc4eff445
test "$(git hash-object manifests/r98-owner-r46-repaired-binary-originals.json)" = 2a7a0c99360d43a8f9f19d623918ceb6aacc5744
mkdir -p evidence
base="$RUNNER_TEMP/r98-project"
mkdir -m 0700 "$base"
row=$(jq -ce '.assets[] | select(.binary=="gitea" and .id==16474359402)' manifests/r98-owner-r46-repaired-binary-originals.json)
gh api "repos/$GITHUB_REPOSITORY/actions/artifacts/16474359402/zip" > "$base/gitea.zip"
test "$(stat -c %s "$base/gitea.zip")" = "$(jq -r .bytes <<< "$row")"
echo "$(jq -r .sha256 <<< "$row")  $base/gitea.zip" | sha256sum --strict -c
unzip -tq "$base/gitea.zip"
unzip -q "$base/gitea.zip" -d "$base/native"
(cd "$base/native"; sha256sum --strict -c SHA256SUMS)
echo "$(jq -r .binary_sha256 <<< "$row")  $base/native/gitea" | sha256sum --strict -c
jq -e '.same_snapshot and .native_binary_rebuilt and .remaining_matches==0 and (.full_system_clearance|not)' "$base/native/rescan-summary.json"
chmod 0500 "$base/native/gitea"
cp "$base/native/actual-go-build-info.txt" evidence/gitea-build-info.txt
cp "$base/native/net-LICENSE" evidence/gitea-net-LICENSE
"$base/native/gitea" --version > evidence/gitea-version.txt
