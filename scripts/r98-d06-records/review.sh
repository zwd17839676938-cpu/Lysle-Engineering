#!/bin/sh
# Test-only record check based on r98-d06-live/check.sh and the historical
# records-consistent assertion. No model, approval or production interface.
set -eu
test "$#" = 1
printf 'review %s %s\n' "$1" "$(id -u)"
openssl pkeyutl -verify -pubin -inkey ../../fixture-public.pem -rawin -in files.sha256 -sigfile files.sig
echo signature-verified
sha256sum --strict --quiet -c files.sha256
echo files-verified
test "$(cat label.txt)" = "$1"
echo instance-verified
jq -es --slurpfile receipt receipt.json '
  length == 1 and ($receipt | length == 1) and
  (.[0] as $report | $receipt[0].historical_record as $record |
   ($report | type) == "object" and ($record | type) == "object" and
   ($report | keys | length) > 0 and
   all($report | keys[]; . as $key | ($record | has($key)) and $record[$key] == $report[$key]) and
   ($report | .gap == 0 and .different_step_counts == false and
    (.listed_sum | type) == "number" and .listed_sum > 0 and
    .listed_sum == .configured_total and .listed_sum == .stated_total and
    (.steps_on_card | type) == "number" and .steps_on_card > 0 and
    .steps_on_card == .steps_in_comment and .verified_actual_training_steps == true and
    .verified_dataset_rights == true))
' comparison.json
echo diagnostic-fields-consistent
