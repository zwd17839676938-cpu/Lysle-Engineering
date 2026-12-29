#!/usr/bin/env bash
# Resume the unchanged native recipe, keeping the completed compile products.
set -euo pipefail
export LANG=C.UTF-8 LC_ALL=C.UTF-8 HOME=/build
export DEB_BUILD_OPTIONS=parallel=4 DEB_BUILD_PROFILES=noudeb SOURCE_DATE_EPOCH=1711871567
test "$(id -u)" -ne 0
grep -Eq '^NoNewPrivs:[[:space:]]*1$' /proc/self/status
test "$(dpkg --print-architecture)" = amd64
test "$(dpkg-query -W -f='${Version}' libgnutls28-dev)" = 3.8.3-1.1ubuntu3
if compgen -e | awk 'tolower($0) ~ /(^|_)proxy$/ {found=1} END{exit !found}'; then exit 31; fi
cd /build/libmicrohttpd-XeOg5r/libmicrohttpd-1.0.0
dpkg-checkbuilddeps
dpkg-buildpackage -nc -us -uc -b -rfakeroot
