#!/bin/bash
# Adapted from the R98 Debian guest and signed OpenSSL client scripts.
# Historical snapshots only. Do not install these packages or treat them as current.
set -euo pipefail
test "$(id -u)" -ne 0
export LC_ALL=C
umask 077
case "$1" in
    stable)
        suite=trixie
        snapshot=https://snapshot.debian.org/archive/debian/20261227T000000Z
        release=bfacad4ca61899ce20d4a0d439f29339f66541561b67506364efb88e27dee870
        keys=(archive-key-12 archive-key-13 release-13)
        signers=(4CB50190207B4758A3F73A796ED0E7B82643E131 B8E5F13176D2A7A75220028078DBA3BC47EF2265 41587F7DB8C774BCCF131416762F67A0B2C39DE4)
        binaries=17; materials=58; sources=17 ;;
    security)
        suite=trixie-security
        snapshot=https://snapshot.debian.org/archive/debian-security/20261003T000000Z
        release=9f9c5cc05760f1db55fc5e44fede3cb864f995ea98a71ad853ce334e24112430
        keys=(archive-key-12-security archive-key-13-security)
        signers=(B0CAB9266E8C3929798B3EEEBDE6D2B9216EC7A8 89C87ACEA5DD6B8E6A7068808E9F831205B4BA95)
        binaries=2; materials=4; sources=1 ;;
    *) exit 2 ;;
esac
profile=$(realpath manifests/r98-d04-offline-tools/"$1")
work=$(realpath "$2")
out=$(realpath "$3")
cache=${4:-}
if [[ -n "$cache" ]]; then cache=$(realpath "$cache"); fi
mkdir "$work/input" "$work/keys" "$out/publisher"
cd "$work/input"
export GNUPGHOME="$work/keys"
fetch() {
    curl --proto '=https' --proto-redir '=https' -fsSL --connect-timeout 12 \
        --retry 2 --retry-max-time 115 --max-time 125 --max-filesize 14000000 "$1" -o "$2"
}
for key in "${keys[@]}"; do
    if [[ -n "$cache" ]]; then
        cp "$cache/$key.asc" .
    else
        fetch "https://ftp-master.debian.org/keys/$key.asc" "$key.asc"
    fi
done
if test "$1" = stable; then
sha256sum --strict -c <<'KEYS'
c2a9a16fde95e037bafd0fa6b7e31f41b4ff1e85851de5558f19a2a2f0e955e2  archive-key-12.asc
6f1d277429dd7ffedcc6f8688a7ad9a458859b1139ffa026d1eeaadcbffb0da7  archive-key-13.asc
4d097bb93f83d731f475c5b92a0c2fcf108cfce1d4932792fca72d00b48d198b  release-13.asc
KEYS
else
sha256sum --strict -c <<'KEYS'
74f81645b4e3156d1e9a88c8dd9259271b89c7099d64af89a2a6996b592faa1f  archive-key-12-security.asc
844c07d242db37f283afab9d5531270a0550841e90f9f1a9c3bd599722b808b7  archive-key-13-security.asc
KEYS
fi
gpg --no-options --batch --no-default-keyring --keyring "$work/keys/debian.gpg" \
    --import *.asc > import.log 2>&1
if [[ -n "$cache" ]]; then cp "$cache/InRelease" .; else fetch "$snapshot/dists/$suite/InRelease" InRelease; fi
echo "$release  InRelease" | sha256sum --strict -c
gpg --no-options --no-auto-key-retrieve --batch --no-default-keyring --keyring "$work/keys/debian.gpg" \
    --status-fd 1 --verify InRelease > "$out/publisher/signatures" 2> verify.log
for fpr in "${signers[@]}"; do
    grep -F "[GNUPG:] VALIDSIG $fpr " "$out/publisher/signatures"
done
if grep -Eq 'BADSIG|ERRSIG|EXPKEYSIG|EXPSIG|REVKEYSIG|KEYEXPIRED' "$out/publisher/signatures"; then exit 1; fi
cp InRelease "$out/publisher/"
for path in main/binary-amd64/Packages.xz main/source/Sources.xz; do
    file=${path##*/}
    read -r sum bytes <<< "$(awk -v p="$path" 'length($1)==64 && $3==p {print $1" "$2}' InRelease)"
    if [[ -n "$cache" ]]; then cp "$cache/$file" .; else fetch "$snapshot/dists/$suite/$path" "$file"; fi
    test "$(stat -c %s "$file")" = "$bytes"
    echo "$sum  $file" | sha256sum --strict -c
done
sha256sum *.asc InRelease Packages.xz Sources.xz > "$out/publisher/index.sha256"
# Keep complete signed-index records for each binary and its corresponding source.
cut -f1,2 "$profile/packages.tsv" > binary.names
{ cut -f7,8 "$profile/packages.tsv"; cut -f1,2 "$profile/sources.tsv"; } | sort -u > source.names
for index in binary source; do
    if [[ "$index" == binary ]]; then file=Packages; else file=Sources; fi
    xzcat "$file.xz" | awk -v names="$index.names" '
      BEGIN {while((getline n < names)>0) {split(n,a,"\t");wanted["Package: "a[1]]="Version: "a[2]}
             close(names);RS=""; FS="\n";ORS="\n\n"}
      ($1 in wanted){for(i=2;i<=NF;i++) if($i==wanted[$1]){print;got[$1]++;break}}
      END {for(n in wanted) if(got[n]!=1){print n, wanted[n] > "/dev/stderr";exit 1}}
    ' > "$out/publisher/$file"
done
awk 'BEGIN{RS=""; FS="\n"; OFS="\t"}
    {p=v=a=s=h=b=f=sv="";for(i=1;i<=NF;i++){
        if($i~/^Package: /) p=substr($i,10)
        if($i~/^Version: /) v=substr($i,10)
        if($i~/^Architecture: /) a=substr($i,15)
        if($i~/^Filename: /) f=substr($i,11)
        if($i~/^SHA256: /) h=substr($i,9)
        if($i~/^Size: /) b=substr($i,7)
        if($i~/^Source: /){split($i,t," ");s=t[2];sv=t[3];gsub(/[()]/,"",sv)}
    } print p,v,a,h,b,f,(s?s:p),(sv?sv:v)}
' "$out/publisher/Packages" | sort > actual.packages
cut -f1-8 "$profile/packages.tsv" | sort > expected.packages
cmp expected.packages actual.packages
awk '/^Package: /{p=$2} /^Version: /{print p"\t"$2}' "$out/publisher/Sources" | sort -u > actual.sources
{ cut -f7,8 "$profile/packages.tsv"; cut -f1,2 "$profile/sources.tsv"; } | sort -u > expected.sources
cmp expected.sources actual.sources
awk 'BEGIN{RS="";FS="\n"; OFS="\t"}
    {p=v=d=""; for(i=1;i<=NF;i++){
        if($i~/^Package: /) p=substr($i,10)
        if($i~/^Version: /) v=substr($i,10)
        if($i~/^Directory: /) d=substr($i,12)
    }
    for(i=1;i<=NF;i++) if($i=="Checksums-Sha256:"){
        for(j=i+1;j<=NF&&$j~/^ /;j++){
            split($j,t," ");print p,v,t[1],t[2],d"/"t[3]
        }
    }}' "$out/publisher/Sources" > signed-files
cut -f1 "$profile/sources.tsv" | sort -u > selected.names
awk 'NR==FNR {n[$1]=1;next} $1 in n' selected.names signed-files | sort > actual.files
sort "$profile/sources.tsv" > expected.files
cmp expected.files actual.files
grep -Fx "Codename: $suite" InRelease
test "$(wc -l < actual.packages)" = "$binaries"
test "$(wc -l < actual.sources)" = "$sources"
test "$(wc -l < actual.files)" = "$materials"
cp actual.packages actual.files actual.sources "$out/publisher/"
{ cut -f4-6 actual.packages; cut -f3-5 actual.files; } > signed-downloads.tsv
cp signed-downloads.tsv "$out/publisher/"
# Fail an independent comparison if the recorded length, digest or package set changes.
cut -f4-6 "$profile/packages.tsv" > comparison
cut -f3-5 "$profile/sources.tsv" >> comparison
cmp signed-downloads.tsv comparison
sed '1s/^[[:xdigit:]]/x/' comparison > changed
sed '$d' comparison > missing
for label in changed missing; do
    rc=0
    cmp signed-downloads.tsv "$label" > "$out/publisher/$label.txt" 2>&1 || rc=$?
    test "$rc" = 1
    echo "$rc" > "$out/publisher/$label.exit"
done
printf '%s\t%s\t%s\t%s\t%s\n' "$suite" "${#signers[@]}" "$binaries" "$sources" "$materials" > "$out/result.tsv"
