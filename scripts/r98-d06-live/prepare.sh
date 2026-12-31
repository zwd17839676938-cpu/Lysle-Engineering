#!/usr/bin/env bash
# Adapted from the protected launcher in 09ed199 and upstream references in
# manifests/r98-d06-live-review-origins.json. Disposable GitHub runner only.
set -euo pipefail
test "$RUNNER_ENVIRONMENT" = github-hosted
test "$GITHUB_REPOSITORY" = zwd17839676938-cpu/Lysle-Engineering
test "$GITHUB_REF" = refs/heads/r98/codex-plan-d-evidence
src="$GITHUB_WORKSPACE/scripts/r98-d06-live"
root=/opt/r98-d05-systemd
base=/run/r98-d06-native-gate
units=/run/systemd/system
test ! -e "$root" && test ! -L "$root" || exit 1
test ! -e "$base" && test ! -L "$base" || exit 1
for unit in "$src"/r98-d06-*; do
    test ! -e "$units/$(basename "$unit")"
    test ! -L "$units/$(basename "$unit")"
done
cd "$FIXTURE"
report="$GITHUB_WORKSPACE/report"
mkdir component component/node_modules "$report/units" "$report/states"
cp "$src"/r98-d06-* "$report/units/"
cp "$src"/check.sh "$src"/test.cjs "$report/"
cp original/launch/{condition.sh,fixture-policy.rego,fixture-graph.json,native-binary-sha256.txt,publisher-payloads.sha256} "$report/"
cp original/d04/publisher-package-integrities.tsv "$report/"
cp original/launch/adapter.cjs "$report/earlier.cjs"
rc=0
diff -u original/launch/adapter.cjs "$src/test.cjs" > "$report/adapter.diff" || rc=$?
test "$rc" = 1
jq -e '.synthetic_fixture_only and .initializers==0 and .external_data==false and
       .ops==["Constant","Constant","Constant","Slice"]' "$report/fixture-graph.json"
node --check "$src/test.cjs"
test "$(readlink -f "$(command -v node)")" = /usr/local/bin/node
test "$(node -v)" = v22.23.5
sha256sum --strict -c original/launch/node-binary.sha256
{
    uname -srmo
    node -v
    systemd --version
    dpkg-query -W systemd coreutils openssl jq iproute2 bash tar unzip curl
    sha256sum /usr/local/bin/node /usr/bin/{id,jq,openssl,sha256sum,mv,ln,systemctl,journalctl} \
        "$(readlink -f /usr/sbin/ip)" "$(readlink -f /bin/sh)"
} > "$report/runner.txt"
baseurl=https://raw.githubusercontent.com/microsoft/onnxruntime/6ccaeddefa65ccac402a47fa4d9cad8229794bb2
curl -fsSL --retry 1 --max-time 40 --max-filesize 226 "$baseurl/js/node/test/testdata/test_types_float.onnx" -o component/test_types_float.onnx
test "$(git hash-object component/test_types_float.onnx)" = 91bdef98910ecf54690719f9c01bfb960e63493b
test "$(stat -c %s component/test_types_float.onnx)" = 226
while read -r name expected manifest prior; do
    case "$name" in onnxruntime-common|onnxruntime-node) ;; *) exit 1;; esac
    curl -fsSL --retry 1 --max-time 160 --max-filesize 150000000 \
        "https://registry.npmjs.org/$name/-/$name-1.14.0.tgz" -o "original/$name.tgz"
    test "$(openssl dgst -sha512 -binary "original/$name.tgz" | openssl base64 -A)" = "$expected"
    echo "$prior  original/$name.tgz" | sha256sum --strict -c
    mkdir "component/node_modules/$name"
    tar -xzf "original/$name.tgz" --strip-components=1 -C "component/node_modules/$name"
    echo "$manifest  component/node_modules/$name/package.json" | sha256sum --strict -c
done < "$report/publisher-package-integrities.tsv"
sha256sum --strict -c "$report/publisher-payloads.sha256"
sha256sum --strict -c "$report/native-binary-sha256.txt"
test -z "$(find component ! -type f ! -type d -print -quit)"
cp "$src/test.cjs" component/test.cjs
curl -fsSL --retry 1 --max-time 160 --max-filesize 150000000 \
    https://github.com/open-policy-agent/opa/releases/download/v1.23.3/opa_linux_amd64_static -o opa
echo 'eb9f15fa31dcef64b0becae753dbd3e27ec6fe7641748614d4ea7903af50bd1c  opa' | sha256sum --strict -c
chmod 0555 opa
./opa version > "$report/opa-version.txt"
grep -Fx 'Build Commit: 709b0ad609bf523d997db014361069a2e2ba56c2' "$report/opa-version.txt"

for user in r98d06fixture r98d06review; do
    sudo useradd --system --no-create-home --shell /usr/sbin/nologin "$user"
    test "$(id -u "$user")" -ne 0
    test "$(id -u "$user")" -ne 65534
    id "$user" >> "$report/identities.txt"
done
test "$(id -u r98d06fixture)" -ne "$(id -u r98d06review)"
test "$(id -g r98d06fixture)" -ne "$(id -g r98d06review)"
sudo install -d -m 0755 "$root" "$base" "$base/active" "$base/slots" "$base/states"
sudo cp -R component "$root/"
sudo chmod -R a+rX,go-w "$root/component"
sudo install -m 0555 opa "$base/opa"
sudo install -m 0444 "$report/fixture-policy.rego" "$base/policy.rego"
sudo install -m 0555 "$report/condition.sh" "$report/check.sh" "$base/"
sudo install -m 0644 "$report"/units/* "$units/"
sudo systemd-analyze verify "$report"/units/* > "$report/unit-check.txt" 2>&1
# The signed list is also the OPA payload. data.json is derived from this list.
{
    find "$root/component" -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum
    sha256sum /usr/local/bin/node "$base"/{opa,condition.sh,check.sh,policy.rego}
    for unit in "$report"/units/*; do sha256sum "$units/$(basename "$unit")"; done
} > "$report/fixture-files.sha256"
digest=$(sha256sum "$report/fixture-files.sha256" | cut -d' ' -f1)
jq --arg d "$digest" '.fixture.expected_digest=$d' original/launch/fixture-data.json > "$report/data.json"
keydir=$(mktemp -d "$RUNNER_TEMP/r98-d06-secret.XXXXXXXX")
trap 'rm -f "$keydir/fixture.pem"; rmdir "$keydir"' EXIT
(umask 077; openssl genpkey -algorithm ED25519 -out "$keydir/fixture.pem")
openssl pkey -in "$keydir/fixture.pem" -pubout -out "$report/fixture-public.pem"
openssl pkeyutl -sign -inkey "$keydir/fixture.pem" -rawin -in "$report/fixture-files.sha256" -out "$report/fixture-manifest.sig"
for state in allow revoked no-official invalid-signature engine-error wrong-digest; do
    dir="$report/states/$state"
    mkdir "$dir"
    case "$state" in
        allow) jq --arg d "$digest" --rawfile p "$report/fixture-files.sha256" \
            '.payload=$p | .approved_digest=$d' original/launch/positive.json > "$dir/request.json" ;;
        revoked) jq '.revoked=true' "$report/states/allow/request.json" > "$dir/request.json" ;;
        no-official) jq '.official_scan=false' "$report/states/allow/request.json" > "$dir/request.json" ;;
        wrong-digest) jq '.payload="different-test-input"' "$report/states/allow/request.json" > "$dir/request.json" ;;
        invalid-signature) cp "$report/states/allow/request.json" "$dir/request.json" ;;
        engine-error) printf '{\n' > "$dir/request.json" ;;
    esac
    if test "$state" = invalid-signature; then
        cp "$report/states/revoked/request.sig" "$dir/request.sig"
    else
        openssl pkeyutl -sign -inkey "$keydir/fixture.pem" -rawin -in "$dir/request.json" -out "$dir/request.sig"
    fi
    sudo install -d -m 0755 "$base/states/$state"
    sudo install -m 0444 "$dir"/request.* "$base/states/$state/"
done
rm "$keydir/fixture.pem"
rmdir "$keydir"
trap - EXIT
sudo install -m 0444 "$report"/{fixture-files.sha256,fixture-public.pem,fixture-manifest.sig,data.json} "$base/"
test -z "$(find "$root/component" "$base" \( ! -user root -o -perm /022 \) -print -quit)"
sha256sum "$base"/{fixture-files.sha256,fixture-public.pem,fixture-manifest.sig,data.json,states/*/*} > "$report/protected.sha256"
sha256sum --strict --quiet -c "$base/fixture-files.sha256"
sudo systemctl daemon-reload
