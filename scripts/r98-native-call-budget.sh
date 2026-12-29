#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-2.1-or-later
# Synthetic isolated adaptation of systemd-stable v255.4 test/units/testsuite-23.oneshot-restart.sh,
# testsuite-54.sh and testsuite-55.sh, plus the R98 Gitea online fixture.
set -Eeuo pipefail
trap 'printf "Budget fixture failed at line %s, exit %s\n" "$LINENO" "$?" >&2' ERR
umask 077
test "$EUID" = 0
uid=$1
gid=$2
gitea=$3
work=$4
out="$PWD/evidence"
test "$uid" -gt 0
test -d "$work"
test "$(stat -c '%u:%a' "$work")" = "$uid:700"
private=$(mktemp -d /run/r98-call.XXXXXXXX)
unit="r98-call-${private##*.}-limited.service"
deadline="r98-call-${private##*.}-deadline.service"
controller=integrations/security/r98-budget-test/call.sh
app=
cleanup() {
    local name
    for name in "$unit" "$deadline"; do
        if systemctl is-active --quiet "$name"; then
            systemctl stop "$name"
        fi
    done
    if [[ -n "$app" ]] && kill -0 "$app" 2>/dev/null; then
        kill "$app"
        wait "$app" || true
    fi
    rm -rf "$private"
}
trap cleanup EXIT
ip link set lo up
ip -json link show | jq -e 'length==1 and .[0].ifname=="lo"'
ip -json route show default | jq -e 'length==0'
useradd --system --no-create-home --shell /usr/sbin/nologin r98call

coproc PROJECT {
    exec setpriv --reuid "$uid" --regid "$gid" --clear-groups --no-new-privs --bounding-set=-all \
        env -i PATH=/usr/bin:/bin LC_ALL=C python3 -IB scripts/r98-budget-gitea-counter.py \
        "$gitea" integrations/project/r13-test/app.ini "$work"
}
app=$PROJECT_PID
exec {from_project}<&"${PROJECT[0]}"
exec {to_project}>&"${PROJECT[1]}"
read -r -t 80 reply <&"$from_project"
test "$reply" = ready
test -f "$work/authorization"
test ! -L "$work/authorization"
test "$(stat -c '%u:%a' "$work/authorization")" = "$uid:600"
install -m 0400 -o root -g root "$work/authorization" "$private/authorization"
if setpriv --reuid "$(id -u r98call)" --regid "$(id -g r98call)" --clear-groups --no-new-privs --bounding-set=-all \
    test -r "$private/authorization"; then exit 1; fi
printf 'direct-file-read\tdenied\n' > "$out/call-credential.tsv"

check_count() {
    local phase=$1 expected=$2 value
    printf 'check\n' >&"$to_project"
    read -r -t 20 value <&"$from_project"
    test "$value" = "$expected"
    printf '%s\t%s\n' "$phase" "$value" >> "$out/observed-counts.tsv"
}

check_count initial 0
bash "$controller" "$private" deadline
for _ in $(seq 1 50); do
    control=$(systemctl show -P ControlPID "$deadline")
    if [[ "$control" =~ ^[1-9][0-9]+$ ]]; then break; fi
    sleep .03
done
test "$control" -gt 0
cgroup=$(systemctl show -P ControlGroup "$deadline")
test "$cgroup" = "/system.slice/$deadline"
test "$(readlink "/proc/$control/ns/net")" = "$(readlink /proc/self/ns/net)"
for file in cpu.max memory.max memory.swap.max pids.max; do
    cat "/sys/fs/cgroup$cgroup/$file" > "$out/$file"
done
awk '$1>0 && $1*4==$2 {ok=1} END {exit !ok}' "$out/cpu.max"
test "$(cat "$out/memory.max")" = 67108864
test "$(cat "$out/memory.swap.max")" = 0
test "$(cat "$out/pids.max")" = 8
for _ in $(seq 1 100); do
    if systemctl is-failed --quiet "$deadline"; then break; fi
    sleep .1
done
test ! -e "/proc/$control"
systemctl show -p ActiveState -p SubState -p Result -p TimeoutStartUSec "$deadline" > "$out/deadline-result.txt"
grep -Fx 'Result=timeout' "$out/deadline-result.txt"
grep -Fx 'ActiveState=failed' "$out/deadline-result.txt"
check_count after_deadline 0

bash "$controller" "$private" limited
for number in 1 2; do
    if test "$number" = 2; then systemctl restart "$unit"; fi
    systemctl is-active --quiet "$unit"
    systemctl show -p ActiveState -p SubState -p Result -p ExecMainStatus -p InvocationID \
        -p RemainAfterExit -p Restart -p StartLimitBurst -p StartLimitIntervalUSec \
        -p MemoryMax -p MemorySwapMax -p CPUQuotaPerSecUSec -p TasksMax -p NoNewPrivileges \
        "$unit" > "$out/accepted-$number.txt"
    for line in 'Result=success' 'ExecMainStatus=0' 'SubState=exited' 'Restart=no' 'RemainAfterExit=yes' \
                'StartLimitBurst=2' 'NoNewPrivileges=yes' 'MemoryMax=67108864' 'MemorySwapMax=0' 'TasksMax=8'; do
        grep -Fxq "$line" "$out/accepted-$number.txt"
    done
    check_count "permitted_$number" "$number"
done
test "$(grep '^InvocationID=' "$out/accepted-1.txt")" != "$(grep '^InvocationID=' "$out/accepted-2.txt")"
for attempt in 3 4; do
    rc=0
    systemctl restart "$unit" > "$private/restart-$attempt.log" 2>&1 || rc=$?
    result=$(systemctl show -P Result "$unit")
    printf '%s\t%s\t%s\n' "$attempt" "$rc" "$result" >> "$out/refusals.tsv"
    test "$rc" != 0
    test "$result" = start-limit-hit
    systemctl is-failed --quiet "$unit"
    check_count "refused_$attempt" 2
done
read -r -t 45 reply <&"$from_project"
test "$reply" = reopened=2
wait "$app"
app=
printf '%s\n' "$reply" > "$out/reopened.txt"
jq -n '{synthetic_fixed_cost_units:2,window_seconds:120,accepted_calls:2,refused_calls:2,
    stored_issues_after_restart:2,pre_start_timeout_prevented_call:true,live_resource_limits_observed:true,
    production_billing:false,monetary_ledger:false,persistent_across_unit_unload:false,formal_acceptance:false}' > "$out/result.json"
