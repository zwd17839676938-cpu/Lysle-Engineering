#!/usr/bin/env python3
"""Fail-closed exact native restic snapshot membership, without exposing paths."""
import json, os, pathlib, stat, sys

def require(ok, message):
    if not ok:
        raise ValueError(message)

def canonical(raw):
    require(isinstance(raw, str) and raw.startswith('/'), 'absolute path required')
    p = pathlib.PurePosixPath(raw)
    require(str(p) == raw and '..' not in p.parts and not raw.startswith('//'), 'noncanonical path')
    return p

def member(p, root):
    return p == root or root in p.parents

def verify(snapshot, roots, excluded):
    roots = [canonical(str(p)) for p in roots]
    excluded = canonical(str(excluded))
    require(len(roots) == len(set(roots)) and len(roots) > 0, 'duplicate or missing roots')
    require(all(p != pathlib.PurePosixPath('/') and not member(p, excluded) and not member(excluded, p) for p in roots), 'overlapping exclusion')
    expected = {}
    def add(p, kind):
        require(not member(p, excluded), 'excluded member')
        require(p not in expected or expected[p] == kind, 'conflicting member type')
        expected[p] = kind
    def visit(p):
        st = os.lstat(p)
        require(not stat.S_ISLNK(st.st_mode), 'source symlink requires independent review')
        if stat.S_ISDIR(st.st_mode):
            add(p, 'dir')
            for n in sorted(os.listdir(p)):
                visit(p / n)
        elif stat.S_ISREG(st.st_mode):
            add(p, 'file')
        else:
            raise ValueError('unsupported source node')
    for r in roots:
        require(pathlib.Path(r).resolve() == pathlib.Path(r), 'source root symlink')
        for p in r.parents:
            if str(p) != '/': add(p, 'dir')
        visit(r)
    seen = {}
    header = False
    for line in snapshot:
        row = json.loads(line)
        require(isinstance(row, dict), 'invalid snapshot record')
        if row.get('struct_type') == 'snapshot':
            require(not header and not seen, 'invalid snapshot header order')
            paths = [canonical(p) for p in row['paths']]
            require(len(paths) == len(roots) and set(paths) == set(roots), 'snapshot roots differ')
            header = True
            continue
        require(header and row.get('struct_type') == 'node', 'invalid snapshot row')
        p = canonical(row['path'])
        require(not member(p, excluded), 'excluded member')
        require(p in expected and p not in seen and row['type'] == expected[p], 'unexpected, duplicate or wrong-type member')
        seen[p] = row['type']
    require(header and seen == expected, 'snapshot member set incomplete')
    return {'exact_snapshot_roots': True, 'exact_snapshot_members': True, 'client_directory_and_descendants_absent': True, 'source_symlinks_rejected': True, 'roots': len(roots), 'members': len(seen), 'files': sum(v == 'file' for v in seen.values()), 'directories': sum(v == 'dir' for v in seen.values())}

if __name__ == '__main__':
    try:
        source, excluded, *roots = sys.argv[1:]
        with open(source, encoding='utf-8') as f:
            print(json.dumps(verify(f, roots, excluded)))
    except (ValueError, KeyError, TypeError, OSError, AttributeError):
        print('Snapshot scope verification rejected; no private paths exported', file=sys.stderr)
        sys.exit(1)
