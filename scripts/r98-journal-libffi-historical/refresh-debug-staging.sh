#!/usr/bin/env bash
# Preserve generated state from the resumed packaging transaction before replay.
set -euo pipefail
test "$(id -u)" -ne 0
grep -Eq '^NoNewPrivs:[[:space:]]*1$' /proc/self/status
cd /build/libffi-oEu4Vn/libffi-3.4.6
test -f stamp-check
summary=build/testsuite/libffi.sum
grep -E '^# of expected passes[[:space:]]+2426$' "$summary"
if grep -E '^(FAIL|ERROR|UNRESOLVED|XPASS):' "$summary"; then exit 31; fi
state=debian/.debhelper/libffi8
saved=/build/retained-libffi8-debug-staging
test -f "$state/dbgsym-root/DEBIAN/control"
test ! -e "$saved"
find "$state" -printf '%y\t%s\t%P\n' | LC_ALL=C sort
mv "$state" "$saved"
exec /bin/bash /input/resume-packaging.sh
