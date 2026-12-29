#!/usr/bin/env bash
# Adapt the licensed SDK and disposable emulator workflow from
# r31-android-archive-runtime.yml. No project APK or model is loaded.
set -euo pipefail
export LC_ALL=C
out=$1
phase=$2
test "$(id -u)" -ne 0
test "$(ip -json link show | jq -r 'map(.ifname) | join(",")')" = lo
test "$(ip -json route show default | jq length)" = 0
grep -Eq '^NoNewPrivs:[[:space:]]*1$' /proc/self/status

adb="$ANDROID_HOME/platform-tools/adb"
emulator="$ANDROID_HOME/emulator/emulator"
serial=emulator-5556
marker=/data/local/tmp/r98-device-attachment.txt
pid=
cleanup() {
    if test -n "$pid"; then
        "$adb" -s "$serial" emu kill >/dev/null 2>&1 || kill "$pid" 2>/dev/null || true
        wait "$pid" 2>/dev/null || true
    fi
    "$adb" kill-server >/dev/null 2>&1 || true
}
trap cleanup EXIT
"$adb" start-server

boot() {
    local label=$1
    "$emulator" -avd r98-attachment -port 5556 -accel on -gpu swiftshader_indirect \
      -no-window -no-audio -no-snapshot -no-boot-anim > "$out/$label.log" 2>&1 &
    pid=$!
    for attempt in $(seq 1 80); do
        kill -0 "$pid"
        state=$(timeout 4s "$adb" -s "$serial" get-state 2>/dev/null || true)
        if test "$state" = device && test "$("$adb" -s "$serial" shell getprop sys.boot_completed | tr -d '\r')" = 1; then
            "$adb" devices -l > "$out/$label-devices.txt"
            test "$("$adb" devices | awk 'NR>1 && NF{print $1" "$2}')" = "$serial device"
            test "$("$adb" -s "$serial" shell getprop ro.kernel.qemu | tr -d '\r')" = 1
            test "$("$adb" -s "$serial" shell getprop ro.build.version.sdk | tr -d '\r')" = 33
            return
        fi
        sleep 2
    done
    return 1
}

case "$phase" in
    detach)
        boot first
        printf 'R98 Android attachment test\n' > "$out/expected-marker.txt"
        "$adb" -s "$serial" push "$out/expected-marker.txt" "$marker"
        "$adb" -s "$serial" shell cat "$marker" > "$out/first-marker.txt"
        cmp "$out/expected-marker.txt" "$out/first-marker.txt"
        "$adb" -s "$serial" shell sync
        "$adb" -s "$serial" emu kill
        wait "$pid" || true
        pid=
        "$adb" devices -l > "$out/immediate-devices-after-exit.txt"
        # ADB may retain the offline transport after the emulator has exited.
        for attempt in $(seq 1 20); do
            "$adb" devices -l > "$out/disconnected-devices.txt"
            devices=$(awk 'NR>1 && NF{print $1" "$2}' "$out/disconnected-devices.txt")
            if test -z "$devices"; then break; fi
            test "$devices" = "$serial offline"
            "$adb" reconnect offline >> "$out/offline-transport-cleanup.log" 2>&1
            sleep 1
        done
        test -z "$devices"
        rc=0
        timeout 8s "$adb" -s "$serial" get-state > "$out/disconnected-state.txt" 2> "$out/disconnected.log" || rc=$?
        printf '%s\n' "$rc" > "$out/disconnected-exit.txt"
        (( rc != 0 && rc != 124 ))
        ;;
    reattach)
        rc=$(cat "$out/disconnected-exit.txt")
        [[ "$rc" =~ ^[0-9]+$ ]]
        (( rc != 0 && rc != 124 ))
        boot reattached
        "$adb" -s "$serial" shell cat "$marker" > "$out/reattached-marker.txt"
        cmp "$out/expected-marker.txt" "$out/reattached-marker.txt"
        jq -n --argjson exit "$rc" \
          '{simulated:true,physical_android_verified:false,owner_identity_verified:false,
            android_api:33,adb_detach_exit:$exit,adb_reattached:true,marker_persisted:true}' > "$out/result.json"
        ;;
    *) exit 2 ;;
esac
