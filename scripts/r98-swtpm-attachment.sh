#!/usr/bin/env bash
# Adapt the native swtpm socket and tpm2-tools NV operations from the verified
# r98-native-tpm-pcr-command-revalidation.yml and provider manuals.
set -euo pipefail
export LC_ALL=C
out=$1
test "$(id -u)" -ne 0
test ! -e /dev/tpm0 && test ! -e /dev/tpmrm0
test "$(ip -json link show | jq -r 'map(.ifname) | join(",")')" = lo
test "$(ip -json route show default | jq length)" = 0
grep -Eq '^NoNewPrivs:[[:space:]]*1$' /proc/self/status

work=$(mktemp -d /tmp/r98-swtpm-attachment.XXXXXXXX)
declare -A pid=()
cleanup() {
    for process in "${pid[@]}"; do
        kill "$process" 2>/dev/null || true
        wait "$process" 2>/dev/null || true
    done
    rm -rf -- "$work"
}
trap cleanup EXIT
mkdir -m 0700 "$work/first" "$work/second"
index=0x1500019
printf 'simulated-device-A\n' > "$work/first-expected"
printf 'simulated-device-B\n' > "$work/second-expected"

tpm() {
    local port=$1
    shift
    TPM2TOOLS_TCTI="swtpm:host=127.0.0.1,port=$port" "$@"
}

start() {
    local device=$1 port=$2 label=$3
    swtpm socket --tpm2 --server "type=tcp,port=$port,bindaddr=127.0.0.1" \
      --ctrl "type=tcp,port=$((port+1)),bindaddr=127.0.0.1" --flags not-need-init \
      --tpmstate "dir=$work/$device,mode=0600" > "$out/$label.log" 2>&1 &
    pid[$device]=$!
    for attempt in 1 2 3 4 5; do
        if tpm "$port" tpm2 startup -c >> "$out/$label-startup.log" 2>&1; then
            grep -Fx 'swtpm (enforce)' "/proc/${pid[$device]}/attr/current" > "$out/$label-apparmor.txt"
            grep -E '^(CapEff|NoNewPrivs|Seccomp):' "/proc/${pid[$device]}/status" > "$out/$label-process.txt"
            grep -Eq '^CapEff:[[:space:]]+0+$' "$out/$label-process.txt"
            grep -Eq '^Seccomp:[[:space:]]+2$' "$out/$label-process.txt"
            return
        fi
        kill -0 "${pid[$device]}"
        sleep 1
    done
    return 1
}

read_marker() {
    local port=$1 device=$2 label=$3
    tpm "$port" tpm2 nvread "$index" -C o -s 19 > "$out/$label.bin"
    cmp "$work/$device-expected" "$out/$label.bin"
}

start first 2321 first
start second 2331 second
for pair in '2321 first' '2331 second'; do
    read -r port device <<< "$pair"
    tpm "$port" tpm2 nvdefine "$index" -C o -s 19 -a 'ownerread|ownerwrite'
    tpm "$port" tpm2 nvwrite "$index" -C o -i "$work/$device-expected"
    read_marker "$port" "$device" "$device-before"
done
if cmp -s "$out/first-before.bin" "$out/second-before.bin"; then exit 31; fi

tpm 2321 tpm2 shutdown -c
kill "${pid[first]}"
wait "${pid[first]}" || true
unset 'pid[first]'
rc=0
timeout 8s env TPM2TOOLS_TCTI=swtpm:host=127.0.0.1,port=2321 \
  tpm2 nvread "$index" -C o -s 19 > "$out/disconnected.bin" 2> "$out/disconnected.log" || rc=$?
printf '%s\n' "$rc" > "$out/disconnected-exit.txt"
test "$rc" -ne 0 && test "$rc" -ne 124 && test ! -s "$out/disconnected.bin"
read_marker 2331 second second-while-first-detached

start first 2321 first-reattached
read_marker 2321 first first-after
read_marker 2331 second second-after
jq -n --argjson exit "$rc" \
  '{simulated:true,physical_tpm_verified:false,separate_state:true,detach_exit:$exit,
    separate_device_read_while_detached:true,first_state_restored:true}' > "$out/result.json"
