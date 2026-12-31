#!/usr/bin/env bash
# Derived from the retained launcher's setup and systemd test/units/testsuite-68.sh.
# Generate literal unit commands only. No instance argument or caller-supplied path.
set -euo pipefail
test "$RUNNER_ENVIRONMENT" = github-hosted
test "$GITHUB_REPOSITORY" = zwd17839676938-cpu/Lysle-Engineering
test "$GITHUB_REF" = refs/heads/r98/codex-plan-d-evidence
old=scripts/r98-d06-live
new=scripts/r98-d06-ordered
jq -r '.adapted[] | .sha256+"  "+.path' manifests/r98-d06-live-review-origins.json > report/parent-files.sha256
test "$(wc -l < report/parent-files.sha256)" = 12
sha256sum --strict -c report/parent-files.sha256
cd "$GITHUB_WORKSPACE"
mkdir "$FIXTURE/controls"
cp "$old"/{r98-d06-*,test.cjs,check.sh} "$FIXTURE/controls/"
cat "$old/NOTICES.txt" > report/NOTICES.txt
cp "$old/LICENSE.LGPL2.1" report/
sed '/^PathChanged=/a PathChanged=/run/r98-d06-native-gate/slots' \
    "$old/r98-d06-review.path" > "$FIXTURE/controls/r98-d06-review.path"
test "$(grep -c '^PathChanged=' "$FIXTURE/controls/r98-d06-review.path")" = 2
# Record an invocation even when the withdrawn directory cannot be opened.
sed '/^cd -P /i printf "opening %s %s\\n" "$INVOCATION_ID" "${TRIGGER_UNIT:-manual}"' \
    "$old/check.sh" > "$FIXTURE/controls/check.sh"
grep -F 'opening %s %s' "$FIXTURE/controls/check.sh"
for op in publish nested withdraw; do
    directory=active
    from=.next
    to=current
    case "$op" in
        nested) directory=slots ;;
        withdraw) from=current; to=.retained ;;
    esac
    sed -e "s/@DIRECTORY@/$directory/g" -e "s/@FROM@/$from/g" -e "s/@TO@/$to/g" \
        "$new/publisher.service.in" > "$FIXTURE/controls/r98-d06-$op.service"
done
sed 's!^src=.*!src="$FIXTURE/controls"!' "$old/prepare.sh" > "$FIXTURE/prepare.sh"
sed '/^for case_id in /,$d' "$old/exercise.sh" > "$FIXTURE/support.sh"
grep -Fx 'src="$FIXTURE/controls"' "$FIXTURE/prepare.sh"
grep -Fx 'review_result() {' "$FIXTURE/support.sh"
cp "$FIXTURE"/{support.sh,prepare.sh} report/
bash -n "$FIXTURE/support.sh"
bash -n "$FIXTURE/prepare.sh"
sh -n "$FIXTURE/controls/check.sh"
bash "$FIXTURE/prepare.sh"
