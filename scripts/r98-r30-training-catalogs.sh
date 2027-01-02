#!/usr/bin/env bash
# Read-only D01 inventory check. Only immutable metadata, never dataset contents.
# Reuses jq record comparisons from r98-r30-training-records and HF dataset_info.
set -euo pipefail
umask 077
test "$#" = 3
dir=$1
out=$2
lock=$3
mkdir "$out"
test "$(wc -l < "$lock")" -eq 27
test "$(cut -f1 "$lock" | LC_ALL=C sort -u | wc -l)" -eq 27
echo "32edcb108fc2516b920734a862ae0692bcae1c5d45d5f8d972cb0d53434a4c54  $dir/data_config.json" | sha256sum --strict -c -
while read -r rev count digest; do
    [[ $rev =~ ^[a-f0-9]{40}$ && $digest =~ ^[a-f0-9]{64}$ ]]
    jq -er --arg ref "$rev" --argjson n "$count" '
      select(.sha==$ref and .id=="sentence-transformers/embedding-training-data")
      | .siblings | select(length==$n and (map(.rfilename)|unique|length)==$n)
      | sort_by(.rfilename)[] | [.rfilename,.blobId,.size,(.lfs.sha256//"-")] | @tsv
    ' "$dir/$rev.json" > "$out/$rev.tsv"
    echo "$digest  $out/$rev.tsv" | sha256sum --strict -c -
done < "$lock"
LC_ALL=C sort -u "$out"/*.tsv > "$out/union.tsv"
jq -nSe --rawfile catalog "$out/union.tsv" --slurpfile config "$dir/data_config.json" '
  ($catalog|split("\n")|map(select(.!="")|split("\t"))) as $rows |
  ($rows|map(.[0])|unique) as $paths |
  ($config[0] | map(.name)) as $wanted |
  ($wanted - $paths) as $absent |
  ($wanted - $absent) as $common |
  ($rows|map(select(.[0] as $p | $common|index($p)!=null))) as $matches |
  ($rows|map(select(.[0]=="amazon-qa.jsonl.gz"))) as $amazon |
  if (($wanted|length)==290 and ($wanted|unique|length)==290 and
      ($matches|length)==($common|length) and all($matches[]; .[3]|test("^[0-9a-f]{64}$")) and
      ($amazon|length)==1 and ($absent|index("amazon-qa-train-pairs.jsonl.gz"))!=null)
  then {config_names:($wanted|length), published_paths:($paths|length),
        exact_names:($matches|length), names_not_found:($absent|length),
        absent_groups:($absent|map(split("/")[0])|unique),
        published_amazon_lfs:$amazon[0][3], matched_names:($common|sort),
        historical_config_has_content_hashes:($config[0]|any(.[];has("sha256"))),
        historical_amazon_bytes_confirmed:false, dataset_rights_verified:false}
  else error("unexpected training record or ambiguous match") end
' > "$out/catalog.json"
jq -e '.published_paths==40 and .exact_names==23 and .names_not_found==267 and
       (.absent_groups|length)==10 and .historical_config_has_content_hashes==false and
       .published_amazon_lfs=="e7ea2a1ce59f4fea57f5ae6ca552143ca20f201eacb6ed1e1ced69b51f6ab03e"' "$out/catalog.json"
