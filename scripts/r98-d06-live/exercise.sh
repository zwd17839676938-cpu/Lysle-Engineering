#!/usr/bin/env bash
# Disposable native systemd integration test. Based on testsuite-68.sh, testsuite-23.Upholds.sh
# and testsuite-07.issue-1981.sh, systemd v255.4 (LGPL-2.1-or-later).
set -euo pipefail
test "$RUNNER_ENVIRONMENT" = github-hosted
test "$GITHUB_REPOSITORY" = zwd17839676938-cpu/Lysle-Engineering
test "$GITHUB_REF" = refs/heads/r98/codex-plan-d-evidence
cd "$GITHUB_WORKSPACE/report"
base=/run/r98-d06-native-gate
watch=r98-d06-review.path
timer=r98-d06-review.timer
checks=(r98-d06-review@{entry,path,timer}.service)
stops=(r98-d06-stop@{entry,path,timer}.service)
worker=r98-d06-worker.service
review_uid=$(id -u r98d06review)
runtime_uid=$(id -u r98d06fixture)
test "$review_uid" != "$runtime_uid"

prop() { sudo systemctl show "$1" -p "$2" --value; }
publish() {
    sudo ln -s "$1" "$base/next"
    sudo mv -Tf "$base/next" "$2/current"
}
# Use the journal of the actual units. Trigger metadata is diagnostic, never an input to policy.
snapshot() {
    sudo journalctl --sync
    sudo journalctl --no-pager -q -o cat "${checks[@]/#/--unit=}" > "$dir/reviews.log"
    sudo journalctl --no-pager -q -o cat "${stops[@]/#/--unit=}" > "$dir/stops.log"
    sudo journalctl --no-pager -q -o cat -u "$worker" > "$dir/workers.log"
}
runtime_unchanged() {
    test "$(prop "$worker" MainPID)" = 0
    test "$(prop "$worker" ActiveState)" = inactive
    test ! -e "/proc/$pid"
    if test -f "$cg/cgroup.events"; then
        grep -Fx 'populated 0' "$cg/cgroup.events"
    fi
    test "$(grep -c '^{"pid":' "$dir/workers.log")" = "$seen"
}
wait_for_stop() {
    local attempt
    for attempt in {1..80}; do
        if test ! -e "/proc/$pid" && test "$(prop "$worker" ActiveState)" = inactive; then return; fi
        sleep 0.2
    done
    return 1
}
review_result() {
    local first=$1 cause=$2 expected=$3 label=$4 attempt check
    case "$cause" in
        manual) check=${checks[0]} ;;
        "$watch") check=${checks[1]} ;;
        "$timer") check=${checks[2]} ;;
        *) return 1 ;;
    esac
    for attempt in {1..30}; do
        snapshot
        tail -n "+$first" "$dir/reviews.log" > "$dir/$label.log"
        if grep -Fxq "$expected" "$dir/$label.log"; then break; fi
        sleep 0.2
    done
    grep -Fx "$expected" "$dir/$label.log"
    grep -Ex "review-start [0-9a-f]{32} $cause $state $review_uid" "$dir/$label.log"
    test "$(grep -c '^review-start ' "$dir/$label.log")" = 1
    if test "$state" != allow; then
        if grep -Fxq 'gate-decision=allow' "$dir/$label.log"; then return 1; fi
        local rid
        rid=$(awk '$1=="review-start" {print $2}' "$dir/$label.log")
        for attempt in {1..30}; do
            snapshot
            if grep -Fq "stop-after $check $rid exit-code " "$dir/stops.log"; then break; fi
            sleep 0.2
        done
        grep -E "^stop-after $check $rid exit-code [1-9][0-9]*$" "$dir/stops.log"
    fi
}
for case_id in revoked no-official wrong-digest invalid-signature engine-error path-lost timer-lost periodic; do
    echo "Test $case_id"
    dir="observations/$case_id"
    mkdir -p "$dir"
    # Keep native service and path rate limits intact between independent cases.
    if test "$case_id" != revoked; then sleep 11; fi
    publish "$base/states/allow" "$base/slots"
    publish "$base/slots/current" "$base/active"
    test "$(prop "$worker" MainPID)" = 0
    snapshot
    before=$((1+$(wc -l < "$dir/reviews.log")))
    sudo systemctl start "$worker"
    pid=$(prop "$worker" MainPID)
    test "$pid" -gt 1
    inv=$(prop "$worker" InvocationID)
    test "${#inv}" = 32
    cg="/sys/fs/cgroup$(prop "$worker" ControlGroup)"
    test "$cg" = "/sys/fs/cgroup/system.slice/$worker"
    for attempt in {1..40}; do
        sudo journalctl -q --no-pager -o cat "_SYSTEMD_INVOCATION_ID=$inv" > "$dir/runtime.jsonl"
        if test "$(wc -l < "$dir/runtime.jsonl")" -ge 2; then break; fi
        sleep 0.2
    done
    jq -es --arg inv "$inv" --argjson pid "$pid" --argjson uid "$runtime_uid" '
        length>=2 and all(.[]; .invocation==$inv and .pid==$pid and .uid==$uid and
        .output==[1,2,3,4,5] and .package_version=="1.14.0" and .runner_node=="v22.23.5" and
        .capabilities_zero and .no_new_privs and .interfaces==["lo"] and .synthetic_fixture_only and
        .r30_executed==false and .production_admission==false) and .[0].iteration==1 and .[1].iteration==2
    ' "$dir/runtime.jsonl"
    sudo systemctl is-active "$worker" "$watch" "$timer"
    for unit in "$worker" "$watch" "$timer"; do test "$(prop "$unit" ActiveState)" = active; done
    sudo systemctl show "$worker" -p User -p Group -p MainPID -p InvocationID -p KillMode -p NRestarts \
        -p BindsTo -p Requires -p ExecStartPre -p ControlGroup -p ExecMainStartTimestampMonotonic > "$dir/running.txt"
    for propfile in memory.max memory.swap.max pids.max cpu.max cgroup.procs; do
        cat "$cg/$propfile" > "$dir/$propfile.txt"
    done
    grep -Fx "$pid" "$dir/cgroup.procs.txt"
    grep -Fx 536870912 "$dir/memory.max.txt"
    grep -Fx 0 "$dir/memory.swap.max.txt"
    grep -Fx 64 "$dir/pids.max.txt"
    awk '$1!="max" && $1>0 && $1*2==$2 {ok=1} END {exit !ok}' "$dir/cpu.max.txt"
    snapshot
    tail -n "+$before" "$dir/reviews.log" > "$dir/before.log"
    grep -E "^review-start [0-9a-f]{32} manual allow $review_uid$" "$dir/before.log"
    grep -Fx 'gate-decision=allow' "$dir/before.log"
    test "$(prop "$worker" MainPID)" = "$pid"
    before=$((1+$(wc -l < "$dir/reviews.log")))
    cause=$watch
    state=$case_id
    expected=gate-decision=deny
    start=$(date +%s%3N)
    case "$case_id" in
        periodic)
            # No change to the watched directory. Only the nested slot is replaced.
            cause=$timer
            state=revoked
            publish "$base/states/$state" "$base/slots" ;;
        path-lost) sudo systemctl stop "$watch" ;;
        timer-lost) sudo systemctl stop "$timer" ;;
        *)
            if test "$case_id" = invalid-signature; then expected='Signature Verification Failure'; fi
            if test "$case_id" = engine-error; then expected=gate-decision=engine-error; fi
            publish "$base/states/$state" "$base/active" ;;
    esac
    wait_for_stop
    elapsed=$(($(date +%s%3N)-start))
    test "$elapsed" -ge 0
    test "$elapsed" -lt 20000
    snapshot
    seen=$(grep -c '^{"pid":' "$dir/workers.log")
    runtime_unchanged
    sudo systemctl show "$worker" -p MainPID -p ActiveState -p NRestarts -p Result -p ExecMainCode \
        -p ExecMainStatus -p ExecMainExitTimestampMonotonic > "$dir/stopped.txt"
    grep -Fx 'NRestarts=0' "$dir/stopped.txt"
    grep -Fx "termination $inv success killed TERM" "$dir/workers.log"
    denied=na
    if [[ "$case_id" = *-lost ]]; then
        lost=$watch
        if test "$case_id" = timer-lost; then lost=$timer; fi
        test "$(prop "$lost" ActiveState)" = inactive
        sudo systemctl show "$watch" "$timer" -p Id -p ActiveState -p Result > "$dir/supervision.txt"
        cause=$case_id
    else
        review_result "$before" "$cause" "$expected" live
        before=$((1+$(wc -l < "$dir/reviews.log")))
        denied=0
        sudo systemctl start "$worker" > "$dir/denied-start.txt" 2>&1 || denied=$?
        test "$denied" -ne 0
        grep -F "A dependency job for $worker failed" "$dir/denied-start.txt"
        review_result "$before" manual "$expected" restart
        runtime_unchanged
        before=$((1+$(wc -l < "$dir/reviews.log")))
        state=allow
        publish "$base/states/allow" "$base/active"
        review_result "$before" "$watch" gate-decision=allow restoration
        sleep 1
        snapshot
        runtime_unchanged
    fi
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$case_id" "$pid" "$inv" "$cause" "$elapsed" "$denied" | tee -a verdict.tsv
    sudo systemctl stop "$watch" "$timer" "${checks[@]}" "${stops[@]}"
done
test "$(wc -l < verdict.tsv)" = 8
sha256sum --strict -c --quiet "$base/fixture-files.sha256"
sha256sum --strict -c --quiet protected.sha256
