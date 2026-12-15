#!/usr/bin/env python3
"""Independent offline replay of measured native candidate inventories, not a joint runtime."""
import ctypes,errno,hashlib,json,pathlib,re,subprocess,sys,zipfile,os,socket
A={
 'native':('16900369566-r98-adm-zip-direct-root-repair.zip','2c6553c570d74b73e47b247680f32f285d7d39516d00cbf45b832ffcb7ff7a3d',1839760,59,58),
 'joint':('16891416764-r98-yaml-three-core-joint-evidence.zip','58404018d2a39c8091ba7f82beffd803242beb048247ac27556c235c09e13c4c',2406577,237,None),
 'scanner':('16473215176-r45-public-osv-db.zip','149717791ad60f13461dc5c1809e9c641e178719395eff01e3c53aa470e8fe78',295676808,5,4),
 'db':('16691555607-r68-fresh-advisory-npm-go-evidence.zip','d40432285c8576932cba8941122cb29395696fc9f104469790ecbabf8f745572',2256128,20,19)}
P='Lysle-Engineering/Lysle-Engineering/r26-source-evidence/r98-yaml-joint/'
def req(x,msg):
    if not x:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verified(src,h,size,count,inner):
    req(src.stat().st_size==size and digest(src)==h,'original outer identity')
    z=zipfile.ZipFile(src);names=z.namelist();req(len(names)==len(set(names))==count and z.testzip() is None,'original CRC')
    if inner is not None:
        checked=set()
        for line in z.read('SHA256SUMS').decode().splitlines():
            m=re.fullmatch(r'([a-f0-9]{64}) [ *](.+)',line);req(m is not None,'manifest syntax');h,n=m.groups();p=pathlib.PurePosixPath(n)
            req(not p.is_absolute() and '..' not in p.parts,'manifest path');n=p.as_posix()
            req(n not in checked and n!='SHA256SUMS' and sha(z.read(n))==h,'inner digest');checked.add(n)
        req(len(checked)==inner and checked|{'SHA256SUMS'}==set(names),'manifest coverage')
    return z
def deny_socket():
    lib=ctypes.CDLL('libseccomp.so.2',use_errno=True)
    lib.seccomp_init.argtypes=[ctypes.c_uint32];lib.seccomp_init.restype=ctypes.c_void_p
    lib.seccomp_rule_add.argtypes=[ctypes.c_void_p,ctypes.c_uint32,ctypes.c_int,ctypes.c_uint]
    lib.seccomp_syscall_resolve_name.argtypes=[ctypes.c_char_p];lib.seccomp_syscall_resolve_name.restype=ctypes.c_int
    lib.seccomp_load.argtypes=[ctypes.c_void_p];lib.seccomp_release.argtypes=[ctypes.c_void_p]
    ctx=lib.seccomp_init(0x7fff0000);req(ctx,'seccomp init')
    try:
        for n in (b'socket',b'socketpair',b'connect',b'io_uring_setup'):
            nr=lib.seccomp_syscall_resolve_name(n);req(nr>=0,'unknown syscall');req(lib.seccomp_rule_add(ctx,0x00050000|errno.EPERM,nr,0)==0,'seccomp rule')
        req(lib.seccomp_load(ctx)==0,'seccomp load')
    finally:lib.seccomp_release(ctx)
def main():
    archives,work=map(lambda s:pathlib.Path(s).resolve(),sys.argv[1:]);work.mkdir(mode=0o700,parents=True,exist_ok=False)
    z={k:verified(archives/v[0],*v[1:]) for k,v in A.items()}
    for k in ('scanner','db'):
        dst=work/k;dst.mkdir()
        for n in z[k].namelist():
            q=pathlib.PurePosixPath(n);req(not q.is_absolute() and '..' not in q.parts and '\\' not in n,'archive path');p=dst.joinpath(*q.parts);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z[k].read(n))
    scanner=work/'scanner/osv-scanner';scanner.chmod(0o500)
    req(digest(scanner)==(work/'db/scanner.sha256').read_text().split()[0]=='fb7dab19a8bd9bbe5c3189f09d4b7ee1820c9553a23bac202648a56efd2f6ee8','scanner identity')
    env={'PATH':'/usr/bin:/bin','HOME':str(work),'OSV_SCALIBR_LOCAL_DB_CACHE_DIRECTORY':str(work/'db/db')}
    probe='import socket,errno\nfor family in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX):\n try: s=socket.socket(family);s.close();raise SystemExit(2)\n except OSError as e: assert e.errno==errno.EPERM\nprint("socket creation denied for IPv4, IPv6, Unix")'
    control=subprocess.run([sys.executable,'-c',probe],env=env,preexec_fn=deny_socket,capture_output=True,text=True,timeout=10,close_fds=True);req(control.returncode==0,'socket denial');print(control.stdout.strip())
    def run(label,archive,inp,expected,findings):
        f=work/(label+'-input.json');f.write_bytes(archive.read(inp));want={tuple(x) for x in json.loads(archive.read(expected))};old={tuple(x) for x in json.loads(archive.read(findings))}
        with (work/(label+'-osv.json')).open('wb') as stdout,(work/(label+'-stderr.txt')).open('wb') as stderr:
            r=subprocess.run([str(scanner),'scan','source','--offline','--all-packages','--format=json','-L','osv-scanner:'+str(f)],env=env,preexec_fn=deny_socket,stdout=stdout,stderr=stderr,timeout=120,close_fds=True)
        req(r.returncode in (0,1),'scanner exit');req(not re.search(r'could not load db|Error during extraction|failed to load',(work/(label+'-stderr.txt')).read_text(),re.I),'scanner load failure')
        seen=set();new=set()
        for row in json.loads((work/(label+'-osv.json')).read_text())['results']:
            for x in row['packages']:
                p=x['package'];k=(p['ecosystem'],p['name'],p['version']);seen.add(k);new.update((*k,v['id']) for v in x.get('vulnerabilities') or [] if not v.get('withdrawn'))
        req(seen==want and new==old,'exact replay mismatch '+label);return seen,new
    a,old=run('accepted42',z['joint'],P+'scan-input.json',P+'scan-expected.json',P+'findings.json')
    b,new=run('native43',z['native'],'adm-input.json','adm-expected.json','adm-findings.json')
    req(len(a)==2285 and len(b)==2284 and a-b=={('npm','adm-zip','0.5.16')} and not b-a,'global identity delta')
    req(len(old)==169 and len(new)==161 and len(old-new)==8 and all(x[:3]==('npm','adm-zip','0.5.16') for x in old-new) and not new-old,'exact vulnerability delta')
    v={'original_archives_verified':4,'zip_members':321,'inner_hashes_where_complete':81,'socket_creation_denied':True,'accepted42_identities':len(a),'accepted42_matches':len(old),'native43_identities':len(b),'native43_matches':len(new),'removed':sorted(old-new),'introduced':sorted(new-old),'same_snapshot':True,'formal_repair':False,'joint_runtime_replayed':False}
    (work/'summary.json').write_text(json.dumps(v,indent=2)+'\n');print(json.dumps(v))
if __name__=='__main__':main()
