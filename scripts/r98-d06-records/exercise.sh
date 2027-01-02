#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-2.1-or-later
# systemd v255.4 testsuite-68.sh and the R98 D06 live fixture exercise.
set -euo pipefail
umask 077
test "$RUNNER_ENVIRONMENT" = github-hosted
test "$GITHUB_REPOSITORY" = zwd17839676938-cpu/Lysle-Engineering
test "$GITHUB_REF" = refs/heads/r98/codex-independent-embedding
test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
src=scripts/r98-d06-records
base=/run/r98-d06-record-test
units=/run/systemd/system
test ! -e "$base"
test ! -L "$base"
for u in "$src"/*.service; do
    test ! -e "$units/${u##*/}"
    test ! -L "$units/${u##*/}"
done
for user in r98d06review r98d06fixture; do
    sudo useradd --system --no-create-home --shell /usr/sbin/nologin "$user"
    test "$(id -u "$user")" -ne 0
    test "$(id -u "$user")" -ne 65534
    id "$user" >>report/identities.txt
done
review_uid=$(id -u r98d06review)
marker_uid=$(id -u r98d06fixture)
test "$review_uid" != "$marker_uid"
test "$(id -g r98d06review)" != "$(id -g r98d06fixture)"
mkdir report/units report/journal
cp "$src"/*.service report/units/
cp "$src"/{review.sh,fixtures.sh,exercise.sh} report/
cp scripts/r98-d06-live/LICENSE.LGPL2.1 report/
sha256sum "$src"/* >report/scripts.sha256
systemd --version >report/systemd.txt
dpkg-query -W systemd openssl jq coreutils unzip bash >report/packages.tsv
sha256sum /usr/bin/{openssl,jq,id,sha256sum,systemctl,journalctl,echo} "$(readlink -f /bin/sh)" >report/tools.sha256
sudo install -d -m0755 "$base"
sudo cp -R report/fixture/. "$base/"
sudo chmod -R a+rX,go-w "$base"
sudo install -m0444 "$src/review.sh" "$base/"
test -z "$(sudo find "$base" \( ! -user root -o -perm /022 -o -type l \) -print -quit)"
sudo install -m0644 "$src"/*.service "$units/"
sudo systemd-analyze verify "$src"/*.service > report/verify.log 2>&1
sudo systemctl daemon-reload
for user in r98d06review r98d06fixture; do
    for path in "$base" "$base/review.sh" "$base/fixture-public.pem" "$base/cases/observed" "$base/cases/observed/receipt.json"; do
        sudo -u "$user" test ! -w "$path"
        printf '%s\t%s\n' "$user" "$path" >>report/nonwritable.tsv
    done
done
prop() { sudo systemctl show -p "$2" --value "$1"; }
for label in control observed gap steps rights absent mistyped unbound multidoc changed signature replay; do
    review=r98-d06-record-review@$label.service
    marker=r98-d06-record-marker@$label.service
    rc=0
    sudo systemctl start "$marker" >"report/$label.start" 2>&1 || rc=$?
    sudo journalctl --sync
    for unit in "$review" "$marker"; do
        sudo systemctl show "$unit" -p ActiveState -p Result -p MainPID -p ExecMainStatus -p InvocationID -p ExecMainStartTimestampMonotonic -p ExecMainExitTimestampMonotonic > "report/journal/$unit.state"
        sudo journalctl --no-pager -q -u "$unit" -o json |
            jq -c '{t:.__MONOTONIC_TIMESTAMP,uid:._UID,unit:._SYSTEMD_UNIT,msg:.MESSAGE,invocation:._SYSTEMD_INVOCATION_ID}' >"report/journal/$unit.jsonl"
    done
    jq -r --arg u "$review" --arg id "$review_uid" 'select(.unit==$u and .uid==$id)|.msg' "report/journal/$review.jsonl" > "report/$label.review"
    grep -Fx "review $label $review_uid" "report/$label.review"
    count=$(jq -s '[.[]|select(.msg|startswith("diagnostic-marker "))]|length' "report/journal/$marker.jsonl")
    status=$(prop "$review" ExecMainStatus)
    printf '%s\t%s\t%s\t%s\n' "$label" "$rc" "$status" "$count" | tee -a report/verdict.tsv
    if test "$label" = control; then
        test "$rc" -eq 0
        test "$status" -eq 0
        test "$count" -eq 1
        grep -Fx diagnostic-fields-consistent "report/$label.review"
        jq -es --arg m "$marker" --arg id "$marker_uid" 'any(.[]; .msg=="diagnostic-marker control" and .uid==$id and .unit==$m)' "report/journal/$marker.jsonl"
        test "$(prop "$marker" ActiveState)" = active
        sudo systemctl stop "$marker" "$review"
    else
        test "$rc" -ne 0
        test "$status" -ne 0
        test "$count" -eq 0
        test "$(prop "$marker" ActiveState)" = inactive
        test "$(prop "$marker" MainPID)" = 0
        test "$(prop "$marker" ExecMainStartTimestampMonotonic)" = 0
        grep -F "A dependency job for $marker failed" "report/$label.start"
        if grep -Fxq diagnostic-fields-consistent "report/$label.review"; then exit 1; fi
        case "$label" in
            changed) grep -Fx 'comparison.json: FAILED' "report/$label.review" ;;
            signature) grep -F 'Signature Verification Failure' "report/$label.review" ;;
            replay) grep -Fx 'files-verified' "report/$label.review"
                    if grep -Fxq instance-verified "report/$label.review"; then exit 1; fi ;;
            *) grep -Fx instance-verified "report/$label.review"
               grep -Fx false "report/$label.review" ;;
        esac
    fi
done
test "$(wc -l <report/verdict.tsv)" -eq 12
diff -qr report/fixture/cases "$base/cases"
cmp report/fixture/fixture-public.pem "$base/fixture-public.pem"
cmp "$src/review.sh" "$base/review.sh"
