#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-2.1-or-later
# Disposable R98 fixed-price call fixture adapted from systemd-stable v255.4
# testsuite-23.oneshot-restart.sh, testsuite-54.sh, and testsuite-55.sh.
set -euo pipefail
test "$EUID" = 0
private=$1
mode=$2
[[ "$private" =~ ^/run/r98-call\.[[:alnum:]]{8}$ ]]
[[ "$mode" == limited || "$mode" == deadline ]]
test ! -L "$private"
test ! -L "$private/authorization"
test "$(stat -c '%u:%g:%a' "$private")" = 0:0:700
test "$(stat -c '%u:%g:%a' "$private/authorization")" = 0:0:400
ip -json link show | jq -e 'length==1 and .[0].ifname=="lo"' >/dev/null
ip -json route show default | jq -e 'length==0' >/dev/null
unit="r98-call-${private##*.}-$mode.service"
test "$(systemctl show -P LoadState "$unit")" = not-found
# The pre-start delay is confined to the timeout control. Both units use
# the same resource limits, fixed payload, and no curl or service retries.
timing=(-p TimeoutStartSec=10s)
if [[ "$mode" == deadline ]]; then
    timing=(--no-block -p TimeoutStartSec=5s -p "ExecStartPre=/usr/bin/sleep 60")
fi
# Keep the parent's isolated network namespace alive through all starts.
systemd-run --quiet --unit="$unit" --service-type=oneshot --expand-environment=yes \
    --uid=r98call --gid=r98call -p RemainAfterExit=yes -p Restart=no \
    -p StartLimitIntervalSec=120s -p StartLimitBurst=2 -p StartLimitAction=none \
    -p CPUQuota=25% -p TasksMax=8 -p MemoryMax=64M -p MemorySwapMax=0 \
    -p NoNewPrivileges=yes -p CapabilityBoundingSet= -p AmbientCapabilities= \
    -p ProtectSystem=strict -p ProtectHome=yes -p ProtectProc=invisible \
    -p PrivateDevices=yes -p PrivateTmp=yes -p LockPersonality=yes \
    -p RestrictNamespaces=yes -p RestrictSUIDSGID=yes -p RestrictRealtime=yes \
    -p RestrictAddressFamilies=AF_INET -p "NetworkNamespacePath=/proc/$PPID/ns/net" \
    -p "LoadCredential=authorization:$private/authorization" \
    -p StandardOutput=null -p StandardError=null "${timing[@]}" -- \
    /usr/bin/curl --disable --noproxy '*' --proto '=http' --fail --silent --retry 0 \
    --connect-timeout 2 --max-time 6 --output /dev/null --header '@${CREDENTIALS_DIRECTORY}/authorization' \
    --header 'Content-Type: application/json' --data-binary '{"title":"R98 fixed unit call"}' \
    http://127.0.0.1:3002/api/v1/repos/fixture/tasks/issues
