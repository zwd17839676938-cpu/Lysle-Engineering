#!/usr/bin/env bash
# Test-only. Adapt the existing D06 OpenSSL fixture packaging to two reports.
# The temporary signature covers file integrity only. It conveys no authority.
set -euo pipefail
umask 077
test "$#" = 3
archive=$1
receipt=$2
dest=$3
test ! -e "$dest"
mkdir "$dest"
echo "b9a554d3949d03fa4ef7a233e03cc7b30a16f8c854251e3f2572f06c1956c18a  $archive" | sha256sum --strict -c -
echo "06667668473d967f665fad4af3e2f1144db797780a2bcc38163427d68c301522  $receipt" | sha256sum --strict -c -
test "$(unzip -p "$archive" commit)" = b990fc3eb72dad72da779cbc6569ac849efd5d92
test "$(unzip -p "$archive" records-consistent.exit)" = 1
test "$(unzip -p "$archive" records-consistent.txt)" = false
mkdir "$dest/cases"
keydir=$(mktemp -d)
trap 'rm -f -- "$keydir/fixture.pem"; rmdir "$keydir"' EXIT
openssl genpkey -algorithm ED25519 -out "$keydir/fixture.pem"
openssl pkey -in "$keydir/fixture.pem" -pubout -out "$dest/fixture-public.pem"
for label in control observed gap steps rights absent mistyped unbound multidoc changed signature replay; do
    dir="$dest/cases/$label"
    mkdir "$dir"
    printf '%s\n' "$label" > "$dir/label.txt"
    if test "$label" = observed; then
        unzip -p "$archive" comparison.json > "$dir/comparison.json"
        echo "20631aab9f803af2be5b038016a15777d3d59af36b65ddb21abd54bd65263ec4  $dir/comparison.json" | sha256sum --strict -c -
        cp "$receipt" "$dir/receipt.json"
    elif test "$label" = control; then
        jq -n '{synthetic:true,listed_sum:6,configured_total:6,stated_total:6,gap:0,
           different_step_counts:false,steps_on_card:2,steps_in_comment:2,
           verified_actual_training_steps:true,verified_dataset_rights:true}' > "$dir/comparison.json"
        jq '{historical_record:.}' "$dir/comparison.json" > "$dir/receipt.json"
    else
        source="$dest/cases/control"
        case "$label" in
            gap) jq '.listed_sum=5 | .gap=1' "$source/comparison.json" ;;
            steps) jq '.steps_in_comment=3' "$source/comparison.json" ;;
            rights) jq '.verified_dataset_rights=false' "$source/comparison.json" ;;
            absent) jq 'del(.verified_actual_training_steps)' "$source/comparison.json" ;;
            mistyped) jq '.verified_dataset_rights="true"' "$source/comparison.json" ;;
            multidoc) cat "$dest/cases/rights/comparison.json" "$source/comparison.json" ;;
            *) cat "$source/comparison.json" ;;
        esac > "$dir/comparison.json"
        if test "$label" = unbound; then
            cp "$dest/cases/rights/receipt.json" "$dir/receipt.json"
        elif test "$label" = multidoc; then
            cp "$source/receipt.json" "$dir/receipt.json"
        else
            jq '{historical_record:.}' "$dir/comparison.json" > "$dir/receipt.json"
        fi
    fi
    if test "$label" = replay; then
        cp "$dest/cases/control/"{files.sha256,files.sig,label.txt} "$dir/"
    else
        (cd "$dir"; sha256sum label.txt comparison.json receipt.json > files.sha256)
        openssl pkeyutl -sign -inkey "$keydir/fixture.pem" -rawin -in "$dir/files.sha256" -out "$dir/files.sig"
    fi
    case "$label" in
        changed) printf '\n' >> "$dir/comparison.json" ;;
        signature) cp "$dest/cases/control/files.sig" "$dir/files.sig" ;;
    esac
done
