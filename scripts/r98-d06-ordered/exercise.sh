#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-2.1-or-later
# systemd v255.4 testsuite-23.Upholds.sh, testsuite-68.sh and the retained live exercise.
set -euo pipefail
source "$FIXTURE/support.sh"

start_session() {
    local tag=$1 attempt first
    snapshot
    first=$((1+$(wc -l < "$dir/reviews.log")))
    sudo systemctl start "$worker"
    pid=$(prop "$worker" MainPID)
    inv=$(prop "$worker" InvocationID)
    test "$pid" -gt 1
    test "${#inv}" = 32
    cg="/sys/fs/cgroup$(prop "$worker" ControlGroup)"
    test "$cg" = "/sys/fs/cgroup/system.slice/$worker"
    for attempt in {1..40}; do
        sudo journalctl -q --no-pager -o cat "_SYSTEMD_INVOCATION_ID=$inv" > "$dir/$tag.jsonl"
        if test "$(wc -l < "$dir/$tag.jsonl")" -ge 2; then break; fi
        sleep 0.2
    done
    jq -es --arg inv "$inv" --argjson pid "$pid" --argjson uid "$runtime_uid" '
        length>=2 and all(.[]; .invocation==$inv and .pid==$pid and .uid==$uid and
        .output==[1,2,3,4,5] and .package_version=="1.14.0" and .runner_node=="v22.23.5" and
        .capabilities_zero and .no_new_privs and .interfaces==["lo"] and .synthetic_fixture_only and
        .r30_executed==false and .production_admission==false) and .[0].iteration==1 and .[1].iteration==2
    ' "$dir/$tag.jsonl"
    for unit in "$worker" "$watch" "$timer"; do test "$(prop "$unit" ActiveState)" = active; done
    grep -Fx "$pid" "$cg/cgroup.procs"
    grep -Fx 536870912 "$cg/memory.max"
    grep -Fx 0 "$cg/memory.swap.max"
    grep -Fx 64 "$cg/pids.max"
    awk '$1!="max" && $1>0 && $1*2==$2 {ok=1} END {exit !ok}' "$cg/cpu.max"
    snapshot
    tail -n "+$first" "$dir/reviews.log" > "$dir/$tag-review.log"
    grep -E '^review-start [0-9a-f]{32} manual allow ' "$dir/$tag-review.log"
    grep -Fx 'gate-decision=allow' "$dir/$tag-review.log"
    test "$(prop "$worker" MainPID)" = "$pid"
}

absent_review() {
    local first=$1 trigger=$2 unit=$3 tag=$4 attempt rid
    for attempt in {1..30}; do
        snapshot
        tail -n "+$first" "$dir/reviews.log" > "$dir/$tag.log"
        rid=$(awk -v t="$trigger" '$1=="opening" && $3==t {print $2}' "$dir/$tag.log")
        if test "${#rid}" = 32 && grep -Fq "stop-after $unit $rid exit-code 2" "$dir/stops.log"; then break; fi
        sleep 0.2
    done
    test "${#rid}" = 32
    grep -Fx "stop-after $unit $rid exit-code 2" "$dir/stops.log"
    grep -F "can't cd to $base/active/current" "$dir/$tag.log"
    if grep -q 'gate-decision=' "$dir/$tag.log"; then return 1; fi
}

for label in revoke digest nested direct-slot withdrawal; do
    echo "Ordered case $label"
    if test "$label" != revoke; then sleep 11; fi
    dir="observations/$label"
    mkdir -p "$dir"
    publish "$base/states/allow" "$base/slots"
    publish "$base/slots/current" "$base/active"
    state=revoked
    op=publish
    destination=active
    case "$label" in
        digest) state=wrong-digest ;;
        nested) op=nested; destination=slots ;;
        withdrawal) op=withdraw ;;
    esac
    if test "$label" != direct-slot && test "$op" != withdraw; then
        sudo ln -s "$base/states/$state" "$base/$destination/.next"
    fi
    start_session before
    before=$((1+$(wc -l < "$dir/reviews.log")))
    sha256sum "$base/active/current/request.json" > "$dir/previous.sha256"
    start=$(date +%s%3N)
    if test "$label" = direct-slot; then
        # Distinct asynchronous control. No publication service, no parent directory change.
        publish "$base/states/$state" "$base/slots"
    else
        sudo systemctl start "r98-d06-$op.service"
    fi
    wait_for_stop
    elapsed=$(($(date +%s%3N)-start))
    test "$elapsed" -ge 0
    test "$elapsed" -lt 20000
    snapshot
    seen=$(grep -c '^{"pid":' "$dir/workers.log")
    runtime_unchanged
    grep -Fx "termination $inv success killed TERM" "$dir/workers.log"
    if test "$op" = withdraw; then
        absent_review "$before" "$watch" "${checks[1]}" live
        test ! -L "$base/active/current"
        test ! -e "$base/active/current"
        test -L "$base/active/.retained"
        cmp "$base/active/.retained/request.json" "$base/states/allow/request.json"
        # Simulate missing handoff after withdrawal. A failed move must leave the pointer absent.
        rc=0
        sudo systemctl start r98-d06-publish.service > "$dir/incomplete-move.txt" 2>&1 || rc=$?
        test "$rc" -ne 0
        test "$(prop r98-d06-publish.service Result)" = exit-code
        test ! -L "$base/active/current"
        test ! -e "$base/active/current"
        echo "$rc" > "$dir/incomplete-move.exit"
    else
        review_result "$before" "$watch" gate-decision=deny live
        cmp "$base/active/current/request.json" "$base/states/$state/request.json"
        sha256sum "$base/active/current/request.json" > "$dir/published.sha256"
    fi
    before=$((1+$(wc -l < "$dir/reviews.log")))
    denied=0
    sudo systemctl start "$worker" > "$dir/denied-start.txt" 2>&1 || denied=$?
    test "$denied" -ne 0
    grep -F "A dependency job for $worker failed" "$dir/denied-start.txt"
    if test "$op" = withdraw; then
        absent_review "$before" manual "${checks[0]}" restart
    else
        review_result "$before" manual gate-decision=deny restart
    fi
    runtime_unchanged
    printf '%s\t%s\t%s\t%s\t%s\n' "$label" "$pid" "$inv" "$elapsed" "$denied" | tee -a verdict.tsv
    if test "$op" = withdraw; then
        # Stage a signed positive fixture only while the worker is absent. Do not move the retired copy.
        sudo systemctl stop "$watch" "$timer" "${checks[@]}" "${stops[@]}"
        sudo ln -s "$base/states/allow" "$base/active/.next"
        sudo systemctl start "$watch" "$timer"
        snapshot
        before=$((1+$(wc -l < "$dir/reviews.log")))
        sudo systemctl start r98-d06-publish.service
        state=allow
        review_result "$before" "$watch" gate-decision=allow restored
        sleep 1
        snapshot
        runtime_unchanged
        old=$inv
        start_session recovered
        test "$old" != "$inv"
        sudo systemctl stop "$worker"
        wait_for_stop
        snapshot
        grep -Fx "termination $inv success killed TERM" "$dir/workers.log"
        cmp "$base/active/.retained/request.json" "$base/states/allow/request.json"
    fi
    sudo systemctl stop "$watch" "$timer" "${checks[@]}" "${stops[@]}"
done
test "$(wc -l < verdict.tsv)" = 5
sha256sum --strict -c --quiet "$base/fixture-files.sha256"
sha256sum --strict -c --quiet protected.sha256
