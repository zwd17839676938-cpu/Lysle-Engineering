#!/bin/bash
# Offline follow-up to Actions 53318667633. Run in a read-only directory
# with the two pinned checkpoint variants and the downloaded report ZIP.
# Adapted from the D01 independent unzip/cmp run and Safetensors format.
set -euo pipefail
export LC_ALL=C
umask 077
for file in checkpoint.bin named.safetensors evidence.zip; do
    test -f "$file"
    test ! -L "$file"
    test ! -w "$file"
done
sha256sum --strict --check - <<'PINS'
c3a85f238711653950f6a79ece63eb0ea93d76f6a6284be04019c53733baf256  checkpoint.bin
53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db  named.safetensors
d4fc4e05bfc5f5e4ddf34cd3f3d9a5bd64f6ed055cbddd900127b9302d09f881  evidence.zip
PINS
test "$(unzip -p evidence.zip commit)" = 20fc71ede262721b1ab956eb5cc8f0af1781a3c0
test "$(unzip -p evidence.zip compare.exit)" = 0

# Derive offsets separately using the named header and the returned labels.
length=$(od -An --endian=little -tu8 -N8 named.safetensors | tr -d ' ')
test "$length" -eq 11408
header=$(dd if=named.safetensors bs=1 skip=8 count="$length" status=none)
rows=$(unzip -p evidence.zip compare.json | jq -er --argjson h "$header" '
  [.matched[] | [.storage,.checkpoint_name]] + [.omitted|to_entries[]|[.key,.value[0]]] |
  if length == 104 and (map(.[0])|unique|length)==104 and (map(.[1])|unique|length)==104
  then .[] | [.[0], .[1], $h[.[1]].data_offsets[]] | @tsv
  else error("incomplete mapping") end')
count=0
bytes=0
while IFS=$'\t' read -r member label start stop; do
    [[ $member =~ ^archive/data/[0-9]+$ && $start =~ ^[0-9]+$ && $stop =~ ^[0-9]+$ ]]
    size=$((stop-start))
    offset=$((8+length+start))
    test "$size" -gt 0
    test "$((offset+size))" -le 90868376
    listing=$(unzip -Z -l checkpoint.bin "$member")
    read -r _ _ _ declared _ <<< "$listing"
    test "$declared" = "$size"
    unzip -p checkpoint.bin "$member" | cmp -n "$size" -i "0:$offset" - named.safetensors
    printf '%s\t%s\t%s\t%s\n' "$member" "$label" "$offset" "$size"
    count=$((count+1))
    bytes=$((bytes+size))
done <<< "$rows"
test "$count" -eq 104
test "$bytes" -eq 90856960
# Same-size unrelated member must fail on a byte difference, not a read error.
status=(0 0)
unzip -p checkpoint.bin archive/data/5 | cmp -n 1536 -i "0:90277016" - named.safetensors || status=("${PIPESTATUS[@]}")
test "${status[0]}" -eq 0
result=${status[1]}
test "$result" -eq 1
printf 'matched=%d bytes=%d wrong_member_exit=%d\n' "$count" "$bytes" "$result"
