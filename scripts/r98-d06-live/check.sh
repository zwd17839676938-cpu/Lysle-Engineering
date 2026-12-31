#!/bin/sh
# R98 17472617348 launcher-condition.sh. Reuse its native commands on each activation.
# One chdir pins the published test directory across signature and policy evaluation.
set -eu
base=/run/r98-d06-native-gate
cd -P "$base/active/current"
printf 'review-start %s %s %s %s\n' "$INVOCATION_ID" "${TRIGGER_UNIT:-manual}" "${PWD##*/}" "$(id -u)"
/usr/bin/openssl pkeyutl -verify -pubin -inkey "$base/fixture-public.pem" \
    -rawin -in request.json -sigfile request.sig
printf 'request-verified\n'
/usr/bin/openssl pkeyutl -verify -pubin -inkey "$base/fixture-public.pem" \
    -rawin -in "$base/fixture-files.sha256" -sigfile "$base/fixture-manifest.sig"
/usr/bin/sha256sum --strict -c --quiet "$base/fixture-files.sha256"
printf 'fixture-verified\n'
"$base/condition.sh" ./request.json
