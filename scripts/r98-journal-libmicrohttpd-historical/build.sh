#!/usr/bin/env bash
# Adapt the audited R98 libffi offline native build. Paths and flags are from
# the exact Launchpad buildinfo of Ubuntu build 27981224.
set -euo pipefail
export LANG=C.UTF-8 LC_ALL=C.UTF-8 HOME=/build
export DEB_BUILD_OPTIONS=parallel=4 DEB_BUILD_PROFILES=noudeb SOURCE_DATE_EPOCH=1711871567
test "$(id -u)" -ne 0
grep -Eq '^NoNewPrivs:[[:space:]]*1$' /proc/self/status
test "$(dpkg --print-architecture)" = amd64
test "$(dpkg-query -W -f='${Version}' gcc-13)" = 13.2.0-23ubuntu3
test "$(dpkg-query -W -f='${Version}' libgnutls28-dev)" = 3.8.3-1.1ubuntu3
umask 022
mkdir /build/libmicrohttpd-XeOg5r
cd /build/libmicrohttpd-XeOg5r
dpkg-source -x /input/source/libmicrohttpd_1.0.0-2.1ubuntu2.dsc libmicrohttpd-1.0.0
cd libmicrohttpd-1.0.0
dpkg-checkbuilddeps
dpkg-buildpackage -us -uc -b -rfakeroot
