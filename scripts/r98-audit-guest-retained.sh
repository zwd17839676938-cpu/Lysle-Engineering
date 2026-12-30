#!/usr/bin/env bash
# R98 invocation recovery + signed Ubuntu publisher comparisons.
# The download step is separate. No credentials, root or package scripts here.
set -euo pipefail
umask 077
export LC_ALL=C
test "$(id -u)" -ne 0
profile=$(realpath integrations/security/r98-audit-guest)
work=$(realpath "$1")
out=$(realpath "$2")/ubuntu
archives=$(realpath "$3")
cache=${4:-}
root="$work/ubuntu"
mkdir "$root" "$work/joint" "$out" "$out/notices" "$work/retained"
cd "$work/retained"
mkdir sources packages keys
export GNUPGHOME=$PWD/keys
(cd "$archives"; sha256sum --strict -c "$profile/retained.sha256") > "$out/archives.txt"
while read -r hash file; do
    id=${file%.zip}
    [[ "$id" =~ ^[0-9]{11}$ ]]
    unzip -q "$archives/$file" -d "$id"
    test -z "$(find "$id" -type l -print -quit)"
    (cd "$id"; sha256sum --strict -c SHA256SUMS) > "$out/$id.checks"
done < "$profile/retained.sha256"
test "$(wc -l < "$out/archives.txt")" = 8
test "$(cat "$out/"*.checks | wc -l)" = 436
for version in systemd-stable-255.4 curl-8.5.0; do
    if [[ "$version" == curl* ]]; then
        tarball=18078793659/source-originals/curl_8.5.0.orig.tar.gz
    else
        tarball=17956447493/source-originals/systemd_255.4.orig.tar.gz
    fi
    awk -v prefix="$version/" 'index($2,prefix)==1 {print $2}' "$profile/retained-source.sha256" > wanted
    test -s wanted
    tar -xf "$tarball" --no-same-owner --no-same-permissions \
        -C sources --no-recursion --verbatim-files-from --files-from=wanted
done
(cd sources; sha256sum --strict -c "$profile/retained-source.sha256") > "$out/source-verification.txt"
test "$(wc -l < "$out/source-verification.txt")" = 18
build=18028966066
cmp "$build/upstream-journal-remote-main.c" sources/systemd-stable-255.4/src/journal-remote/journal-remote-main.c
grep -Fx '#define HAVE_GCRYPT 1' "$build/required-native-feature-flags.txt"
grep -Fx '#define HAVE_GNUTLS 1' "$build/required-native-feature-flags.txt"
grep -w SEALED "$build/sealed-header.txt"
awk -F '\t' '$1=="joint" {if($3!=0 || $5<2 || $6!=0 || $7!=1 || $8!=1) exit 1; n[$2]++}
    END{if(n["single"]!=1 || n["same"]!=1 || n["cross"]!=1) exit 1}' 18029806767/matrix.tsv
cp 18029806767/matrix.tsv "$out/prior-controls.tsv"
grep -Fx $'libc6\t/lib64/ld-linux-x86-64.so.2\t5fc0940888e9d2e1a00e66d6b1a559c36364ee867683652e1074fa576952cc3f' \
    18026610306/installed-byte-comparisons.tsv
cat > "$out/joint.sha256" <<'HASHES'
5ae3412bd6cb489d6ac551800e95ec71cb390178691c7dfc69e8fe569411272a  libsystemd-shared-r98-joint-255.4.so
356a1b9cd6e8d9b7b4b8d442eff0137451a3a913498c2bd00243b43f50178477  systemd-journal-remote
a3d262112660d41915ff1f2166bfa03c405aeed293f651ae70c2e103bcf6d62e  systemd-journal-upload
HASHES
cmp "$out/joint.sha256" "$build/retained-binary-sha256.txt"
while read -r hash name; do
    install -m755 "$build/public-upstream-build/$name" "$work/joint/$name"
done < "$out/joint.sha256"
(cd "$work/joint"; sha256sum --strict -c "$out/joint.sha256")

# Check every reused and additional .deb against the signed archive for
# its exact suite and timestamp. Keep the original release notices.
for pkg in libgcrypt20 libgnutls30t64; do
    awk -v p="$pkg" 'BEGIN{OFS="\t"} /^Version: /{v=$2} /^Filename: /{f=$2} /^SHA256: /{s=$2}
         END{print p,"20261129T120000Z-noble-updates-main",v,f,s,"18076344405"}' \
        "18076344405/$pkg-signed-stanza.txt"
done > expected.tsv
awk -F '\t' 'BEGIN{OFS=FS} NR>1{print $1,$3,$2,$4,$5,"18079407154"}' 18079407154/publisher-packages.tsv >> expected.tsv
awk -F '\t' 'BEGIN{OFS=FS} NR>1{print $1,$4,$2,$5,$6,"18096976502"}' 18096976502/publisher-packages.tsv >> expected.tsv
awk -F '\t' 'BEGIN{OFS=FS} {print $1,$2,$3,$4,$6,"snapshot"}' "$profile/ubuntu.tsv" >> expected.tsv
test "$(wc -l < expected.tsv)" = 47
test "$(cut -f1 expected.tsv | sort -u | wc -l)" = 47
key=/usr/share/keyrings/ubuntu-archive-keyring.gpg
if [[ -n "$cache" ]]; then key="$cache/archive-keyring.gpg"; fi
echo "80a36b0a6de2f69f49d2df75ef473ccde121e9e190b9ea01d20a4f63778d5c31  $key" | sha256sum --strict -c
indexdir=18079407154/signed-index
for release in "$indexdir/"*.InRelease; do
    label=$(basename "$release" .InRelease)
    gpg --no-options --no-auto-key-retrieve --batch --no-default-keyring --keyring "$key" \
        --status-fd 1 --verify "$release" > "$out/$label.signatures" 2> "$label.log"
    grep -F '[GNUPG:] VALIDSIG F6ECB3762474EDA9D21B7022871920D1991BC93C ' "$out/$label.signatures"
    if grep -Eq 'BADSIG|ERRSIG|EXPKEYSIG|EXPSIG|REVKEYSIG|KEYEXPIRED' "$out/$label.signatures"; then exit 1; fi
    index="$indexdir/$label.Packages.xz"
    read -r sha size <<< "$(awk -v p="${label##*-}/binary-amd64/Packages.xz" 'length($1)==64 && $3==p {print $1" "$2}' "$release")"
    test "$(stat -c %s "$index")" = "$size"
    echo "$sha  $index" | sha256sum --strict -c
    sha256sum "$release" "$index" >> "$out/index.sha256"
    xzcat "$index" | awk -v label="$label" '
        BEGIN{OFS="\t"; while((getline <"expected.tsv")>0) if ($2==label) wanted[$4]=1; close("expected.tsv");RS="";FS="\n"}
        {name=version=file=hash=size=arch=""
         for(i=1;i<=NF;i++) {
            if($i~/^Package: /) name=substr($i,10)
            if($i~/^Version: /) version=substr($i,10)
            if($i~/^Architecture: /) arch=substr($i,15)
            if($i~/^Filename: /) file=substr($i,11)
            if($i~/^SHA256: /) hash=substr($i,9)
            if($i~/^Size: /) size=substr($i,7)
         }
         if(file in wanted && arch=="amd64") print name,label,version,file,hash,size
        }' >> "$out/signed.tsv"
done
test "$(wc -l < "$out/index.sha256")" = 10
cmp <(cut -f1-5 expected.tsv | sort) <(cut -f1-5 "$out/signed.tsv" | sort)
while IFS=$'\t' read -r pkg label version path hash origin; do
    name=${path##*/}
    [[ "$name" =~ ^[a-zA-Z0-9_.+~-]+_amd64.deb$ ]]
    bytes=$(awk -v p="$pkg" '$1==p {print $6}' "$out/signed.tsv")
    file="packages/$name"
    case "$origin" in
        18076344405) cp "$origin/$name" "$file" ;;
        18079407154|18096976502) cp "$origin/packages/$name" "$file" ;;
        snapshot)
            test "$bytes" = "$(awk -v p="$pkg" '$1==p {print $5}' "$profile/ubuntu.tsv")"
            if [[ -n "$cache" ]]; then
                if [[ "$pkg" == curl ]]; then cp "$cache/curl.deb" "$file"; else cp "$cache/controls/$name" "$file"; fi
            else
                curl --proto '=https' --proto-redir '=https' -fsSL --connect-timeout 12 \
                    --retry 2 --retry-max-time 90 --max-time 60 \
                    "https://snapshot.ubuntu.com/ubuntu/${label:0:16}/$path" -o "$file"
            fi ;;
        *) exit 1 ;;
    esac
    test "$(stat -c %s "$file")" = "$bytes"
    echo "$hash  $file" | sha256sum --strict -c
    test "$(dpkg-deb --field "$file" Package)" = "$pkg"
    test "$(dpkg-deb --field "$file" Version)" = "$version"
    test "$(dpkg-deb --field "$file" Architecture)" = amd64
    dpkg-deb -x "$file" "$root"
done < expected.tsv
while IFS=$'\t' read -r pkg label version path hash origin; do
    original="$root/usr/share/doc/$pkg/copyright"
    [[ "$(realpath "$original")" == "$root/usr/share/doc/"* ]]
    case "$origin" in
        18076344405) cmp "$origin/$pkg-copyright" "$original" ;;
        18079407154|18096976502) cmp "$origin/notices/$pkg-copyright" "$original" ;;
        snapshot)
            notice=$(awk -v p="$pkg" '$1==p {print $7}' "$profile/ubuntu.tsv")
            echo "$notice  $original" | sha256sum --strict -c ;;
        *) exit 1 ;;
    esac
    cp "$original" "$out/notices/$pkg.txt"
done < expected.tsv
awk -F '\t' 'NR>1{if($4!=$5)exit 1; print $4"  "$3}' 18076344405/library-elf-identities.tsv > "$out/elf.sha256"
awk -F '\t' 'NR>1{if($3!=$4)exit 1; print $3"  "$2}' 18079407154/publisher-elf-identities.tsv >> "$out/elf.sha256"
awk -F '\t' 'NR>1{if($5!=$6)exit 1; print $5"  "$2}' 18096976502/publisher-elf-identities.tsv >> "$out/elf.sha256"
test "$(wc -l < "$out/elf.sha256")" = 44
(cd "$root/usr/lib/x86_64-linux-gnu"; sha256sum --strict -c "$out/elf.sha256")
cat > "$out/control.sha256" <<'HASHES'
171765f34dd563eb8d27c5139bcb49a3c938c5a13399fb7dcaa9cdd078ca53e3  usr/bin/curl
aeb3dd73eaf2565cb44c16d14c754d0137f60d8d53c41a4677c05eea15984640  usr/bin/journalctl
ca3e4300337aae298c8f131abd04b8de4bd79b7efef0c13580ae8ac252220eb2  usr/lib/x86_64-linux-gnu/systemd/libsystemd-shared-255.so
HASHES
(cd "$root"; sha256sum --strict -c "$out/control.sha256")
cp "$profile/"{retained.sha256,retained-source.sha256,ubuntu.tsv} "$out/"
echo 'Verified 8 original artifacts, 436 inner checks, 47 signed packages, 44 retained library identities.'
