#!/usr/bin/env bash
# Resume the original Debian packaging target after the completed native tests.
set -euo pipefail
export LANG=C.UTF-8 LC_ALL=C.UTF-8 HOME=/build
export DEB_BUILD_OPTIONS=parallel=4 DEB_BUILD_PROFILES=noudeb SOURCE_DATE_EPOCH=1712592217
test "$(id -u)" -ne 0
grep -Eq '^NoNewPrivs:[[:space:]]*1$' /proc/self/status
test "$(dpkg --print-architecture)" = amd64
test "$(dpkg-query -W -f='${Version}' gcc-13)" = 13.2.0-23ubuntu3
test "$(dpkg-query -W -f='${Version}' pkgbinarymangler)" = 154
umask 022
cd /build/libffi-oEu4Vn/libffi-3.4.6
test -f stamp-check
grep -E '^# of expected passes[[:space:]]+2426$' build/testsuite/libffi.sum
if grep -E '^(FAIL|ERROR|UNRESOLVED|XPASS):' build/testsuite/libffi.sum; then exit 31; fi
dpkg-checkbuilddeps
dpkg-buildpackage -nc -us -uc -b -rfakeroot
