#!/usr/bin/env python3
"""Re-run retained scanner and exact historical DB against measured inventories.
Linux x86_64, Python 3, libseccomp; no network, no package install, no promotion.
"""
import ctypes, errno, hashlib, json, os, pathlib, platform, re, shutil, socket, stat, subprocess, sys, tempfile, zipfile

ASSETS = {
    'scanner': ('16473215176-r45-public-osv-db.zip', 295676808, '149717791ad60f13461dc5c1809e9c641e178719395eff01e3c53aa470e8fe78'),
    'fresh': ('16691555607-r68-fresh-advisory-npm-go-evidence.zip', 2256128, 'd40432285c8576932cba8941122cb29395696fc9f104469790ecbabf8f745572'),
    'baseline': ('16789026500-r82-mcp-strict-combined-topology-evidence.zip', 867770, 'd0f1ab0afd7892126121809e4da35584f56c9c9a9aade5981013c89da430c0e8'),
    'local': ('16830879040-r98-latest-scope-parser-transplant.zip', 1295581, 'f6af0f5321a37c89817b6562aa7f4faea2cc1056cf5f0f0bd67dc9840c1a4e12'),
    'publisher': ('16832533307-r98-latest-publisher-parser.zip', 1723620, '2ebbfd88e03bb90188844c8e00e62a9c04fa641e60477f21c1bf3994d1b738e6'),
}

def require(ok, message):
    if not ok: raise RuntimeError(message)

def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()

def extract_verified(src, dst, size, digest):
    require(src.is_file() and src.stat().st_size == size and sha(src) == digest, 'outer digest/size: '+src.name)
    dst.mkdir(mode=0o700)
    with zipfile.ZipFile(src) as z:
        names=z.namelist(); require(len(names)==len(set(names)), 'duplicate ZIP members')
        require(sum(x.file_size for x in z.infolist()) < 2_000_000_000, 'archive too large')
        for x in z.infolist():
            p=pathlib.PurePosixPath(x.filename); require(not p.is_absolute() and '..' not in p.parts and '\\' not in x.filename, 'unsafe ZIP path')
            require(not stat.S_ISLNK(x.external_attr>>16), 'ZIP symlink')
            if x.is_dir(): continue
            q=dst.joinpath(*p.parts); q.parent.mkdir(parents=True,exist_ok=True)
            with z.open(x) as i,q.open('xb') as o: shutil.copyfileobj(i,o)
        checked={}
        for line in (dst/'SHA256SUMS').read_text().splitlines():
            m=re.fullmatch(r'([a-f0-9]{64}) [ *](.+)',line); require(m is not None,'malformed manifest')
            h,n=m.groups();p=pathlib.PurePosixPath(n);require(not p.is_absolute() and '..' not in p.parts,'unsafe manifest path')
            key=p.as_posix();require(key not in checked and key!='SHA256SUMS','duplicate/self manifest')
            require(sha(dst/key)==h,'inner digest '+key);checked[key]=h
        files={p.relative_to(dst).as_posix() for p in dst.rglob('*') if p.is_file()}
        require(files==set(checked)|{'SHA256SUMS'},'manifest coverage mismatch')
        return {'sha256':digest,'bytes':size,'members':len(names),'inner_hashes':len(checked)}

def deny_socket():
    # Installed before exec; applies to scanner and all descendants. Fail closed.
    lib=ctypes.CDLL('libseccomp.so.2',use_errno=True)
    lib.seccomp_init.argtypes=[ctypes.c_uint32];lib.seccomp_init.restype=ctypes.c_void_p
    lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
    lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
    lib.seccomp_load.argtypes=[ctypes.c_void_p];lib.seccomp_release.argtypes=[ctypes.c_void_p]
    ctx=lib.seccomp_init(0x7fff0000);require(ctx,'seccomp init')
    try:
        for name in (b'socket',b'socketpair',b'connect',b'io_uring_setup'):
            nr=lib.seccomp_syscall_resolve_name(name);require(nr>=0,'syscall unknown')
            require(lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,nr,0)==0,'seccomp rule')
        require(lib.seccomp_load(ctx)==0,'seccomp load')
    finally:lib.seccomp_release(ctx)

def run():
    require(platform.system()=='Linux' and platform.machine()=='x86_64','Linux x86_64 required')
    archives,out=map(lambda p:pathlib.Path(p).resolve(),sys.argv[1:]);out.mkdir(mode=0o700,parents=True,exist_ok=False)
    def load(p):return json.loads(p.read_text())
    with tempfile.TemporaryDirectory(prefix='r98-offline-') as td:
        work=pathlib.Path(td);paths={k:work/k for k in ASSETS}
        checked={k:extract_verified(archives/n,paths[k],s,h) for k,(n,s,h) in ASSETS.items()}
        scanner=paths['scanner']/'osv-scanner';scanner.chmod(0o500)
        require(sha(scanner)==(paths['fresh']/'scanner.sha256').read_text().split()[0],'scanner identity mismatch')
        env={'PATH':'/usr/bin:/bin','HOME':str(work),'OSV_SCALIBR_LOCAL_DB_CACHE_DIRECTORY':str(paths['fresh']/'db')}
        probe='import socket,errno\nfor family in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX):\n try: s=socket.socket(family);s.close();raise SystemExit(2)\n except OSError as e: assert e.errno==errno.EPERM\nprint("socket creation denied for IPv4, IPv6, Unix")'
        control=subprocess.run([sys.executable,'-c',probe],env=env,preexec_fn=deny_socket,capture_output=True,text=True,timeout=10,close_fds=True)
        require(control.returncode==0,'network denial control failed');print(control.stdout.strip())
        def scan(label,d,input_name,expected_name,findings_name):
            expected={tuple(k) for k in load(d/expected_name)};old={tuple(x) for x in load(d/findings_name)}
            with (out/(label+'.json')).open('wb') as stdout,(out/(label+'.stderr.txt')).open('wb') as stderr:
                r=subprocess.run([str(scanner),'scan','source','--offline','--all-packages','--format=json','-L','osv-scanner:'+str(d/input_name)],cwd=work,env=env,preexec_fn=deny_socket,stdout=stdout,stderr=stderr,timeout=120,close_fds=True)
            require(r.returncode in (0,1),'scanner exit '+str(r.returncode))
            require(not re.search(r'could not load db|Error during extraction|failed to load',(out/(label+'.stderr.txt')).read_text(),re.I),'scanner load failure')
            seen=set();new=set()
            for row in load(out/(label+'.json'))['results']:
                for x in row['packages']:
                    p=x['package'];k=(p['ecosystem'],p['name'],p['version']);seen.add(k)
                    new.update((*k,a['id']) for a in x.get('vulnerabilities') or [] if not a.get('withdrawn'))
            require(seen==expected and new==old,'replay mismatch '+label)
            return seen,new
        baseline,old=scan('baseline',paths['baseline'],'input.json','expected.json','findings.json')
        local,local_matches=scan('local',paths['local'],'input.json','expected.json','latest-transplant-findings.json')
        candidate,new=scan('publisher',paths['publisher'],'latest-publisher-scan-input.json','latest-publisher-expected.json','latest-publisher-findings.json')
        require(baseline==local and old==local_matches and len(old)==170 and len(baseline)==len(candidate)==2285,'baseline/local mismatch')
        removed=old-new;introduced=new-old
        require(len(new)==168 and not introduced and removed=={('npm','body-parser','1.20.4','GHSA-27r3-jxmh-p828'),('npm','body-parser','1.20.4','GHSA-v422-hmwv-36x6')},'benefit mismatch')
        verdict=load(paths['publisher']/'latest-publisher-graph-verdict.json')
        require(verdict['non_target_differences']==8 and verdict['original_raw_gate_passed'] is False,'original strict gate mismatch')
        result={'verified_archives':checked,'network_socket_creation_denied':True,'scanner_sha256':sha(scanner),'same_historical_snapshot':True,'baseline_identities':len(baseline),'baseline_matches':len(old),'local_identities':len(local),'local_matches':len(local_matches),'publisher_identities':len(candidate),'publisher_matches':len(new),'removed':sorted(removed),'introduced':sorted(introduced),'original_raw_gate_passed':False,'non_target_differences':8,'formal_repair':False,'fresh_advisory_clearance':False,'production_clearance':False,'full_offline_install':False}
        (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
if __name__=='__main__':run()
