#!/usr/bin/env bash
# Adapt the isolated native build from R98 D04 zstd at dab6800.
# Build path and options follow Launchpad amd64 build 28037639.
set -euo pipefail
export LANG=C.UTF-8 LC_ALL=C.UTF-8 HOME=/build
export DEB_BUILD_OPTIONS=parallel=4 DEB_BUILD_PROFILES=noudeb SOURCE_DATE_EPOCH=1712592217
test "$(id -u)" -ne 0
grep -Eq '^NoNewPrivs:[[:space:]]*1$' /proc/self/status
test "$(dpkg --print-architecture)" = amd64
test "$(dpkg-query -W -f='${Version}' gcc-13)" = 13.2.0-23ubuntu3
test "$(dpkg-query -W -f='${Version}' pkgbinarymangler)" = 154
umask 022
mkdir /build/libffi-oEu4Vn
cd /build/libffi-oEu4Vn
dpkg-source -x /input/source/libffi_3.4.6-1build1.dsc libffi-3.4.6
cd libffi-3.4.6
dpkg-checkbuilddeps
dpkg-buildpackage -us -uc -b -rfakeroot
