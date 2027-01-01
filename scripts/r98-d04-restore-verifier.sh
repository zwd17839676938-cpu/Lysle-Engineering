#!/bin/bash
# D04 private replay of the two retained checker archives. Set WHEELS, SDISTS and TEMP.
set -euo pipefail
umask 077
test "$(id -u)" -ne 0
mkdir -m700 "$TEMP/wheels" "$TEMP/original-sources"
echo "2eb0549a7dc327879297b8aeaa5e7c7b5c9a06739a422e4156b81509d977355f  $WHEELS" | sha256sum --strict -c
echo "a949e5cb1ed1d6c1d537672d609f7f7ffa17d9370898cdd261efbd3f4bc4951a  $SDISTS" | sha256sum --strict -c
python3 -IB - "$WHEELS" "$SDISTS" "$TEMP" <<'PY'
from pathlib import Path
import io,zipfile,hashlib,sys,re,json
paths=list(map(Path,sys.argv[1:]))
dest=paths[2]
req=[]
for path,n in zip(paths[:2],(86,125),strict=True):
 with zipfile.ZipFile(path) as z:
  assert len(z.infolist())==len(set(z.namelist()))==n and z.testzip() is None
  sums={file.removeprefix('./'):digest for line in z.read('SHA256SUMS').decode().splitlines() for digest,file in [line.split(maxsplit=1)]}
  assert set(sums)==set(z.namelist())-{'SHA256SUMS'}
  for name,digest in sums.items():
   data=z.read(name)
   assert hashlib.sha256(data).hexdigest()==digest
   p=Path(name)
   if p.parts[0]=='verifier-wheels' and p.name.endswith('.whl') and not p.name.startswith('patchelf-'):
    project,version=p.name.split('-')[:2]
    assert re.fullmatch(r'[a-zA-Z0-9_]+',project) and re.fullmatch(r'[.0-9]+',version)
    pkg=json.loads(z.read('verifier-pypi/'+project+'-'+version+'.json'))
    entries=[item for item in pkg['urls'] if item['filename']==p.name and not item['yanked']]
    assert len(entries)==1 and entries[0]['digests']['sha256']==digest and entries[0]['size']==len(data)
    with (dest/'wheels'/p.name).open('xb') as f: f.write(data)
    req.append(project+'=='+version+' --hash=sha256:'+digest)
   if p.parts[0]=='sdists' and p.name.startswith(('pypi_attestations-','sigstore-')):
    with (dest/'original-sources'/p.name).open('xb') as f: f.write(data)
  print(n,n-1,'all verified')
assert len(req)==29
with (dest/'requirements.txt').open('x') as f: f.write('\n'.join(sorted(req))+'\n')
PY
