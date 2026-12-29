#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-2.1-or-later
# Lab-only adaptation of systemd-stable v255.4 systemd-journal-remote.service.in,
# testsuite-07.private-network.sh and man/systemd-run.xml (INVOCATION_ID).
set -Eeuo pipefail
trap 'printf "Native audit fixture refused at %s line %s (exit %s)\\n" "${0##*/}" "$LINENO" "$?" >&2' ERR
test "$EUID" = 0
root=$1
scope=$2
[[ "$root" =~ ^/run/r98-journal-lab\.[[:alnum:]]{8}$ ]]
[[ "$scope" = a || "$scope" = b ]]
test ! -L "$root"
test "$(stat -c '%u:%g:%a' "$root")" = 0:0:711
home="$root/$scope"
runtime=/opt/r98-journal-joint-runtime
unit="r98-journal-${root##*.}-$scope.service"
test "$(systemctl show -P LoadState "$unit")" = not-found
test "$(stat -c '%u:%g:%a' "$home/trust/allowed-leaf.crt")" = 0:0:444
test -s "$home/state/$(cat /etc/machine-id)/fss"
test "$(stat -c '%u:%g:%a' "$runtime")" = 0:0:755
test "$(stat -c '%u:%g:%a' "$runtime/systemd-journal-remote")" = 0:0:555
# Let the service manager bind the output to each new invocation. The
# sender-supplied hostname and subject DN never select an output path.
systemd-run --quiet --unit="$unit" --service-type=exec --expand-environment=yes \
    --uid="r98collector-$scope" --gid="r98collector-$scope" \
    -p NoNewPrivileges=yes -p CapabilityBoundingSet= -p AmbientCapabilities= \
    -p LockPersonality=yes -p MemoryDenyWriteExecute=yes \
    -p PrivateDevices=yes -p PrivateNetwork=yes -p PrivateTmp=yes \
    -p ProtectProc=invisible -p ProtectClock=yes -p ProtectControlGroups=yes \
    -p ProtectHome=yes -p ProtectHostname=yes -p ProtectKernelLogs=yes \
    -p ProtectKernelModules=yes -p ProtectKernelTunables=yes -p ProtectSystem=strict \
    -p 'RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6' -p RestrictNamespaces=yes \
    -p RestrictRealtime=yes -p RestrictSUIDSGID=yes -p SystemCallArchitectures=native \
    -p "BindPaths=$home/state:/var/log/journal" -p ReadWritePaths=/var/log/journal \
    -p "ReadWritePaths=$home/output" -p UMask=0077 \
    -p RuntimeMaxSec=120s -p TimeoutStopSec=15s -p TasksMax=64 -p MemoryMax=256M \
    -p "StandardError=append:$home/native.log" -p StandardOutput=null \
    --setenv="LD_LIBRARY_PATH=$runtime" --setenv=SYSTEMD_LOG_TARGET=console \
    --setenv=SYSTEMD_LOG_LEVEL=debug --setenv=SYSTEMD_LOG_COLOR=0 \
    -- "$runtime/systemd-journal-remote" --listen-https=127.0.0.1:19532 \
    --key="$home/collector/server.key" --cert="$home/collector/server.crt" \
    --trust="$home/trust/allowed-leaf.crt" --seal=yes --split-mode=none \
    --output="$home/output/remote-"'${INVOCATION_ID}.journal'
