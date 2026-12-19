#!/usr/bin/env python3
"""Private historical byte restoration only. Never grants model runtime admission."""
import hashlib, json, os, pathlib, re, shutil, stat, sys, zipfile

ORIGINAL = 'd633ffe20ce0df23dbd3680bebd4a5741a9eff577ee0c466dfb95d7ae7b93f64'
CHECKPOINT = '5924eccad537b4b5bbea4c2b76beb8cf04d4747b27a4071e3014ea45d90e80bc'
MANIFEST = '7e9f3702b43b3e960b6527311610e02d296cf914d7a02c9b04272ed13f96200d'
REVISIONS = {
    '751bff37182d3f1213fa05d7196b954e230abad9': '998ceab2e6e612038392e8fda9b5192bc3eb513af2722d61f4d6c75f0e829b13',
    'cb3d680149bf9a3209564e1b27ab3bb355b65707': 'faa330de674439db844c1b5089308ea5c6ef160b4d67671e66f68183f4522a1f',
}

def require(ok, label):
    if not ok:
        raise ValueError(label)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def filehash(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def verified_zip(f, size, expected):
    require(os.fstat(f.fileno()).st_size == size, 'archive size')
    require(hashlib.file_digest(f, 'sha256').hexdigest() == expected, 'archive hash')
    f.seek(0)
    return zipfile.ZipFile(f)

def rows(z, count):
    manifest = z.read('SHA256SUMS')
    result = {}
    for line in manifest.decode('ascii').splitlines():
        match = re.fullmatch(r'([0-9a-f]{64})  \./([A-Za-z0-9_./-]+)', line)
        require(match is not None, 'manifest syntax')
        h, name = match.groups()
        p = pathlib.PurePosixPath(name)
        require(p.as_posix() == name and not p.is_absolute() and '..' not in p.parts and name not in result, 'manifest path')
        result[name] = h
    require(len(result) == count and len(z.infolist()) == count + 1 and set(z.namelist()) == set(result) | {'SHA256SUMS'}, 'exact member set')
    require(all(not i.is_dir() and stat.S_IFMT(i.external_attr >> 16) in (0, stat.S_IFREG) for i in z.infolist()), 'regular files only')
    return manifest, result

def stage(original, checkpoint, dest):
    parent = dest.parent
    st = parent.stat()
    require(parent.is_dir() and st.st_uid == os.getuid() and st.st_mode & 0o077 == 0, 'private destination parent required')
    require(not dest.exists() and not dest.is_symlink(), 'destination must not exist')
    with original.open('rb') as a, checkpoint.open('rb') as b:
        with verified_zip(a, 454818049, ORIGINAL) as z, verified_zip(b, 11497, CHECKPOINT) as proof:
            manifest, entries = rows(z, 28)
            _, evidence = rows(proof, 9)
            require(sha(manifest) == MANIFEST and proof.read('actual-manifest.sha256') == manifest, 'exact historical manifest')
            require(all(sha(proof.read(n)) == h for n,h in evidence.items()), 'historical checkpoint integrity')
            for rev,h in REVISIONS.items():
                raw = z.read('provenance/' + rev + '/onnx-tree.json')
                require(sha(raw) == h and raw == proof.read(rev + '-historical-onnx-tree.json'), 'historical raw response')
            dest.mkdir(mode=0o700)
            try:
                for name,h in entries.items():
                    p = dest / name
                    p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    with z.open(name) as src, p.open('xb') as out:
                        shutil.copyfileobj(src, out, length=1024*1024)
                    require(filehash(p) == h, 'payload integrity: ' + name)
                    p.chmod(0o400)
                (dest/'SHA256SUMS').write_bytes(manifest)
                (dest/'SHA256SUMS').chmod(0o400)
                require(all(filehash(dest/n) == h for n,h in entries.items()), 'post-stage integrity')
            except BaseException:
                shutil.rmtree(dest)
                raise
    return {'historical_files_verified': 28, 'historical_responses_verified': 2, 'historical_manifest_sha256': MANIFEST, 'private_stage_verified': True, 'fresh_live_metadata_verified': False, 'current_security_scan_verified': False, 'runtime_admission': False, 'formal_repair': False}

if __name__ == '__main__':
    os.umask(0o077)
    print(json.dumps(stage(*map(pathlib.Path, sys.argv[1:])), sort_keys=True))
