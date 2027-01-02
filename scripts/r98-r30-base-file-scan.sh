#!/bin/bash
# R98 D02: extend the earlier single-file scan to the seven embedding inputs.
set -euo pipefail
umask 022
test "$#" = 2
test "$RUNNER_ENVIRONMENT" = github-hosted
lock=$(realpath "$1")
root=$(realpath "$2")
cd "$root"
mkdir -p evidence/source package db quarantine certs
base=https://raw.githubusercontent.com/Cisco-Talos/clamav/fef3d620025bbf4342535157fe553bd37c5fa801
curl -fsSL --max-time 40 "$base/COPYING.txt" -o evidence/source/COPYING.txt
curl -fsSL --max-time 40 "$base/docs/man/clamscan.1.in" -o evidence/source/clamscan.1.in
curl -fsSL --max-time 40 "$base/docs/man/sigtool.1.in" -o evidence/source/sigtool.1.in
curl -fsSL --max-time 40 "$base/etc/freshclam.conf.sample" -o evidence/source/freshclam.conf.sample
test "$(git hash-object evidence/source/COPYING.txt)" = dd64af39b2201563b04baafb15fc389aa85e2ec8
test "$(git hash-object evidence/source/clamscan.1.in)" = 4069d9b51dec49a53016d112393a2d6b4ae2825a
test "$(git hash-object evidence/source/sigtool.1.in)" = a28e2b6ce7dbcd47c3bcbae403700a70d425fddd
test "$(git hash-object evidence/source/freshclam.conf.sample)" = cc437ebf4a97884cfb7d3395ec213181a14e0de3
curl -fsSL --max-time 40 "$base/certs/clamav.crt" -o certs/clamav.crt
test "$(git hash-object certs/clamav.crt)" = e15e461f5931f1001b3096aa35e1748b7509346c
cp certs/clamav.crt evidence/source/clamav.crt
openssl x509 -in certs/clamav.crt -noout -subject -issuer -dates -fingerprint -sha256 > evidence/ca-certificate.txt
sha256sum certs/clamav.crt > evidence/ca.sha256
curl -fsSL --max-time 40 "$base/docs/man/freshclam.1.in" -o evidence/source/freshclam.1.in
test "$(git hash-object evidence/source/freshclam.1.in)" = a8a7c65e6c95f3dbf5e11d6b2cefac470a41dd04
curl -fsSL --retry 1 --max-time 180 --max-filesize 120000000 https://github.com/Cisco-Talos/clamav/releases/download/clamav-1.5.5/clamav-1.5.5.linux.x86_64.deb -o clamav.deb
echo 'fff17fb1f8917d1ea1308c9736dabe376077458aba000a5dadcce7193a8c538c  clamav.deb' | sha256sum --strict -c | tee evidence/release-check.txt
dpkg-deb -I clamav.deb > evidence/deb-control.txt
dpkg-deb -x clamav.deb package
find package -name 'libclamav.so*' -o -name 'libfreshclam.so*' > evidence/library-paths.txt
bin="$(dirname "$(find "$root/package" -type f -name clamscan -print -quit)")"
test -x "$bin/clamscan"
test -x "$bin/freshclam"
test -x "$bin/sigtool"
libs="$(find "$root/package" -name 'libclamav.so*' -printf '%h\n' | sort -u | paste -sd:)"
printf '%s\n' "$bin" > bin.path
printf '%s\n' "$libs" > libs.path
export LD_LIBRARY_PATH="$libs"
ldd "$bin/clamscan" > evidence/clamscan-ldd.txt
if grep -q 'not found' evidence/clamscan-ldd.txt; then cat evidence/clamscan-ldd.txt; exit 1; fi
"$bin/clamscan" --version | tee evidence/scanner-version.txt
grep -q 'ClamAV 1.5.5' evidence/scanner-version.txt
sha256sum "$bin/clamscan" "$bin/freshclam" "$bin/sigtool" > evidence/scanner-binaries.sha256
printf '%s\n' 'Research diagnostic. Release digest pinned, detached release signature and binary/source equivalence not verified. No production admission.' > evidence/scope.txt

bin="$(cat bin.path)"
export LD_LIBRARY_PATH="$(cat libs.path)"
export CVD_CERTS_DIR="$root/certs"
sha256sum --strict -c evidence/ca.sha256
printf '%s\n' "DatabaseDirectory $root/db" "CVDCertsDirectory $root/certs" "DatabaseOwner $(id -un)" 'DatabaseMirror database.clamav.net' 'TestDatabases yes' 'Bytecode yes' 'MaxAttempts 1' > evidence/freshclam.conf
timeout 300s "$bin/freshclam" --config-file="$root/evidence/freshclam.conf" --stdout > evidence/freshclam.txt 2>&1 || { cat evidence/freshclam.txt; exit 1; }
cat evidence/freshclam.txt
for name in main daily bytecode; do
  test -s "db/$name.cvd"
  "$bin/sigtool" --info "db/$name.cvd" > "evidence/$name-info.txt" 2>&1
  cat "evidence/$name-info.txt"
  grep -Ei 'verification OK|signature.*(valid|verified)' "evidence/$name-info.txt"
done
sha256sum db/*.cvd > evidence/databases.sha256
sha256sum --strict -c evidence/databases.sha256

revision=751bff37182d3f1213fa05d7196b954e230abad9
test "$(wc -l < "$lock")" = 7
while IFS=$'\t' read -r name bytes digest blob; do
    case "$name" in
        README.md|config.json|onnx/model_quantized.onnx|special_tokens_map.json|tokenizer.json|tokenizer_config.json|vocab.txt) ;;
        *) exit 2 ;;
    esac
    [[ "$bytes" =~ ^[0-9]+$ && "$digest" =~ ^[0-9a-f]{64}$ && "$blob" =~ ^[0-9a-f]{40}$ ]]
    test ! -e "quarantine/$name"
    mkdir -p "quarantine/$(dirname "$name")"
    # A redirect can advertise its own response size. The final payload must
    # still match the exact historical length and digest before scanning.
    printf 'Downloading %s (expect %s bytes)\n' "$name" "$bytes"
    curl -fsSL --proto '=https' --retry 1 --max-time 95 --max-filesize "$((bytes + 65536))" \
      -H 'Accept-Encoding: identity' \
      "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/$revision/$name" -o "quarantine/$name"
    test "$(stat -c '%s' "quarantine/$name")" = "$bytes"
    printf '%s  quarantine/%s\n' "$digest" "$name" >> evidence/public-inputs.sha256
    if [[ "$name" != onnx/model_quantized.onnx ]]; then
        test "$(git hash-object "quarantine/$name")" = "$blob"
    fi
done < "$lock"
sha256sum --strict -c evidence/public-inputs.sha256
curl -fsSL --proto '=https' --max-time 30 --max-filesize 128 https://secure.eicar.org/eicar.com.txt -o quarantine/eicar-test.txt
test "$(wc -c < quarantine/eicar-test.txt)" -eq 68
echo '275a021bbfb6489e54d471899f7db9d1663fc695ec2fe2a2c4538aabf651fd0f  quarantine/eicar-test.txt' | sha256sum --strict -c
printf '%s\n' 'Ordinary harmless text control for file scanning.' > quarantine/clean.txt
chmod -R a+rX,go-w package db certs quarantine
find quarantine -type f -exec chmod 0444 {} +
readlink /proc/self/ns/net > evidence/host-netns.txt
scan() {
    local label=$1 file=$2 expected=$3 rc=0
    sudo unshare --net --fork setpriv --reuid=65534 --regid=65534 --clear-groups --no-new-privs --bounding-set=-all \
      env -i PATH=/usr/bin:/bin LD_LIBRARY_PATH="$libs" CVD_CERTS_DIR="$root/certs" \
      timeout --kill-after=5s 75s bash -euc '
        ulimit -v 3145728
        ulimit -n 128
        ulimit -c 0
        id
        readlink /proc/self/ns/net
        ip -o link show
        grep -E "^(Cap|NoNewPrivs:)" /proc/self/status
        test ! -w "$2"
        test ! -w "$3"
        exec "$1" --database="$2" --official-db-only=yes --bytecode-unsigned=no --alert-exceeds-max=yes \
          --max-filesize=64M --max-scansize=128M --max-scantime=45000 --fail-if-cvd-older-than=7 "$3"
      ' _ "$bin/clamscan" "$root/db" "$root/quarantine/$file" > "evidence/$label.txt" 2>&1 || rc=$?
    printf '%s\t%s\t%s\n' "$label" "$file" "$rc" >> evidence/scan-exits.tsv
    test "$rc" = "$expected"
    grep -q '^uid=65534' "evidence/$label.txt"
    test "$(grep -Ec "^Cap(Inh|Prm|Eff|Bnd|Amb):[[:space:]]+0+$" "evidence/$label.txt")" = 5
    grep -Eq '^NoNewPrivs:[[:space:]]+1$' "evidence/$label.txt"
    grep -Eq '^1: lo: .*state DOWN' "evidence/$label.txt"
    test "$(grep -Ec '^[0-9]+: ' "evidence/$label.txt")" -eq 1
    test "$(grep -E '^net:\[[0-9]+\]$' "evidence/$label.txt")" != "$(cat evidence/host-netns.txt)"
}
scan clean clean.txt 0
grep -Eq 'Scanned files: *1' evidence/clean.txt
scan eicar eicar-test.txt 1
grep -Ei 'Eicar.*FOUND' evidence/eicar.txt
scan absent absent.txt 2
index=0
while IFS=$'\t' read -r name bytes digest blob; do
    index=$((index + 1))
    scan "input-$index" "$name" 0
    grep -Eq 'Scanned files: *1' "evidence/input-$index.txt"
    grep -Eq 'Infected files: *0' "evidence/input-$index.txt"
done < "$lock"
test "$index" = 7
sha256sum --strict -c evidence/public-inputs.sha256
sha256sum --strict -c evidence/databases.sha256
printf '%s\n' 'scoped_known_signature_check=true' 'model_loaded=false' 'independent_admission_approved=false' > evidence/result.txt
