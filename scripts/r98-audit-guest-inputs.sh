#!/usr/bin/env bash
# Adapt R98 signed OpenSSL retrieval and runtime publisher comparisons.
# Only unpack exact Debian files into a new, unprivileged test directory.
set -euo pipefail
export LC_ALL=C
umask 077
test "$(id -u)" -ne 0
profile=$(realpath integrations/security/r98-audit-guest)
work=$(realpath "$1")
out=$(realpath "$2")
cache=${3:-}
test ! -e "$work/runtime"
mkdir "$work/runtime" "$work/input" "$out/notices" "$out/publisher" "$work/keys"
root="$work/runtime"
cd "$work/input"
export GNUPGHOME="$work/keys"
snapshot=https://snapshot.debian.org/archive/debian/20261227T000000Z
fetch() {
    curl --proto '=https' --proto-redir '=https' -fsSL --connect-timeout 12 \
        --retry 2 --retry-max-time 115 --max-time 125 "$1" -o "$2"
}
for key in archive-key-12 archive-key-13 release-13; do
    if [[ -n "$cache" ]]; then
        cp "$cache/$key.asc" .
    else
        fetch "https://ftp-master.debian.org/keys/$key.asc" "$key.asc"
    fi
done
sha256sum --strict -c <<'KEYS'
c2a9a16fde95e037bafd0fa6b7e31f41b4ff1e85851de5558f19a2a2f0e955e2  archive-key-12.asc
6f1d277429dd7ffedcc6f8688a7ad9a458859b1139ffa026d1eeaadcbffb0da7  archive-key-13.asc
4d097bb93f83d731f475c5b92a0c2fcf108cfce1d4932792fca72d00b48d198b  release-13.asc
KEYS
gpg --no-options --batch --no-default-keyring --keyring "$work/keys/debian.gpg" \
    --import archive-key-*.asc release-13.asc > import.log 2>&1
if [[ -n "$cache" ]]; then cp "$cache/InRelease" .; else fetch "$snapshot/dists/trixie/InRelease" InRelease; fi
echo 'bfacad4ca61899ce20d4a0d439f29339f66541561b67506364efb88e27dee870  InRelease' | sha256sum --strict -c
gpg --no-options --no-auto-key-retrieve --batch --no-default-keyring --keyring "$work/keys/debian.gpg" \
    --status-fd 1 --verify InRelease > "$out/publisher/signatures" 2> verify.log
for fpr in 4CB50190207B4758A3F73A796ED0E7B82643E131 B8E5F13176D2A7A75220028078DBA3BC47EF2265 41587F7DB8C774BCCF131416762F67A0B2C39DE4; do
    grep -F "[GNUPG:] VALIDSIG $fpr " "$out/publisher/signatures"
done
if grep -Eq 'BADSIG|ERRSIG|EXPKEYSIG|EXPSIG|REVKEYSIG|KEYEXPIRED' "$out/publisher/signatures"; then exit 1; fi
cp InRelease "$out/publisher/"
for path in main/binary-amd64/Packages.xz main/source/Sources.xz; do
    file=${path##*/}
    read -r sum bytes <<< "$(awk -v p="$path" 'length($1)==64 && $3==p {print $1" "$2}' InRelease)"
    if [[ -n "$cache" ]]; then cp "$cache/$file" .; else fetch "$snapshot/dists/trixie/$path" "$file"; fi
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
grep -F 'Built-Using: linux (= 6.12.117-1)' "$out/publisher/Packages"
grep -Fxq 'Version: 257.13-1~deb13u1' "$out/publisher/Sources"
test "$(wc -l < actual.packages)" = 66
test "$(wc -l < actual.files)" = 22
# The fallback mirror may only supply the very same signed length and SHA256.
{ cut -f4-6 actual.packages; cut -f3-5 actual.files; } > signed-downloads.tsv
export cache snapshot
fetch_package() {
    local sum=$1 bytes=$2 path=$3 file=${3##*/} sub
    [[ "$path" =~ ^pool/main/[a-z0-9]+/[a-zA-Z0-9_.+-]+/[a-zA-Z0-9_.+~-]+$ ]]
    test ! -e "$file"
    if [[ -n "$cache" ]]; then
        sub=source
        if [[ "$file" == *.deb ]]; then sub=debs; fi
        cp "$cache/$sub/$file" .
    else
        fetch "$snapshot/$path" "$file" || fetch "https://deb.debian.org/debian/$path" "$file"
    fi
    test "$(stat -c %s "$file")" = "$bytes"
    echo "$sum  $file" | sha256sum --strict -c
}
export -f fetch fetch_package
xargs -P 4 -n 3 bash -euc 'fetch_package "$@"' -- < signed-downloads.tsv
cp signed-downloads.tsv "$out/publisher/"
while IFS=$'\t' read -r pkg ver arch hash bytes path src srcver notice; do
    file=${path##*/}
    test "$(dpkg-deb --field "$file" Package)" = "$pkg"
    test "$(dpkg-deb --field "$file" Version)" = "$ver"
    test "$(dpkg-deb --field "$file" Architecture)" = "$arch"
    dpkg-deb -x "$file" "$root"
done < "$profile/packages.tsv"
while IFS=$'\t' read -r pkg ver arch hash bytes path src srcver notice; do
    original="$root/usr/share/doc/$pkg/copyright"
    [[ "$(realpath "$original")" == "$root/usr/share/doc/"* ]]
    echo "$notice  $original" | sha256sum --strict -c
    cp "$original" "$out/notices/$pkg.txt"
done < "$profile/packages.tsv"
# Verify the actual test, boot and license files inside the publisher archives.
mkdir upstream
for pkg in acl busybox libgcrypt20 libgpg-error openssl systemd; do
    # The Debian source libgcrypt20 contains the upstream libgcrypt directory.
    prefix=$pkg
    if [[ "$pkg" == libgcrypt20 ]]; then prefix=libgcrypt; fi
    awk -v prefix="$prefix-" 'index($2,prefix)==1 {print $2}' "$profile/originals.sha256" > wanted
    test -s wanted
    tarball=$(awk -v pkg="$pkg" '$1==pkg && $5~/[.]orig[.]tar[.](xz|gz|bz2)$/ {print $5}' actual.files)
    tar -xf "${tarball##*/}" --no-same-owner --no-same-permissions \
        -C upstream --no-recursion --verbatim-files-from --files-from=wanted
done
(cd upstream && sha256sum --strict -c "$profile/originals.sha256") > "$out/publisher/source-verification.txt"
test "$(wc -l < "$out/publisher/source-verification.txt")" = 31
cp "$profile/"{originals.sha256,packages.tsv,sources.tsv} "$out/publisher/"
(
    cd "$root"
    lib="$PWD/usr/lib/x86_64-linux-gnu"
    for file in usr/bin/{qemu-system-x86_64,cpio,openssl,journalctl}; do
        echo "$file"
        "$lib/ld-linux-x86-64.so.2" --inhibit-cache --library-path "$lib:$lib/systemd" --list "$file" | \
            awk -v base="$lib/" '$2=="=>" {if(index($3,base)!=1) exit 1;print $1,substr($3,length(base)+1)}'
    done > "$out/publisher/loaded-libraries.txt"
    { awk 'NF==2 {print "usr/lib/x86_64-linux-gnu/"$2} NF==1 {print}' "$out/publisher/loaded-libraries.txt"
      printf '%s\n' boot/vmlinuz-* boot/config-* usr/share/seabios/bios-256k.bin usr/share/qemu/linuxboot*.bin usr/bin/busybox usr/lib/x86_64-linux-gnu/{libgcrypt.so.20,libgpg-error.so.0,liblz4.so.1,liblzma.so.5} etc/ssl/openssl.cnf
    } | sort -u | xargs sha256sum > "$out/publisher/runtime.sha256"
    sha256sum --strict -c "$out/publisher/runtime.sha256"
)
