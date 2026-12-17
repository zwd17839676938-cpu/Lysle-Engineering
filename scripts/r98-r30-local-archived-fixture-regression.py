#!/usr/bin/env python3
"""Read-only private original fixture regression; never publish model bytes.
This verifies complete historical payload restoration, not live acquisition,
current security scanning, joint runtime, or a formal acceptance.
"""
import argparse
import importlib.util
import json
import pathlib
import shutil
import zipfile

def run(args):
    spec=importlib.util.spec_from_file_location("joint_provenance",args.source)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    original_zip=args.original
    assert original_zip.stat().st_size==454818049 and m.digest(original_zip)=="d633ffe20ce0df23dbd3680bebd4a5741a9eff577ee0c466dfb95d7ae7b93f64"
    base=args.output;base.mkdir()
    original=base/"original"
    with zipfile.ZipFile(original_zip) as z:
        names=z.namelist()
        assert len(names)==len(set(names))==29 and z.testzip() is None
        assert all(not pathlib.PurePosixPath(n).is_absolute() and ".." not in pathlib.PurePosixPath(n).parts for n in names)
        z.extractall(original)
    manifest=(original/"SHA256SUMS").read_bytes()
    assert m.sha(manifest)==m.ORIGINAL_MANIFEST
    rows={}
    for line in manifest.decode().splitlines():
        h,n=line.split(maxsplit=1);n=n.removeprefix("./")
        assert n not in rows and m.digest(original/n)==h;rows[n]=h
    assert len(rows)==28
    d=m.authenticate_diagnostic(args.diagnostic)
    results=[]
    for label,revisions in (("both-observed",set(m.EXPECTED)),("one-historical",{next(iter(m.EXPECTED))})):
        fresh=base/(label+"-fresh");out=base/(label+"-out");proof=base/(label+"-proof");proof.mkdir()
        shutil.copytree(original,fresh)
        for rev in revisions:(fresh/"provenance"/rev/"onnx-tree.json").write_bytes(d[rev])
        raw=b"".join((m.digest(fresh/n)+"  ./"+n+"\n").encode() for n in sorted(rows))
        (fresh/"SHA256SUMS").write_bytes(raw)
        m.restore(fresh,args.prior1,args.prior2,args.diagnostic,out,proof)
        assert (out/"SHA256SUMS").read_bytes()==manifest and all(m.digest(out/n)==h for n,h in rows.items())
        verdict=json.loads((proof/"historical-provenance-verdict.json").read_text())
        assert verdict["historical_public_api_snapshots_restored"]==len(revisions)
        assert verdict["actual_fresh_matching_original_files"]==28-len(revisions)
        results.append({"case":label,"actual_restored_payload_hashes_equal":28,"actual_changed_raw_snapshots_restored":len(revisions),"restored_manifest_sha256":m.digest(out/"SHA256SUMS"),"verdict_sha256":m.digest(proof/"historical-provenance-verdict.json")})
    data={"archived_fixture_only":True,"fresh_live_acquisition":False,"current_security_scan":False,"joint_runtime":False,"formal_repair":False,"original_crc":29,"original_hashes":28,"original_sha256":m.digest(original_zip),"cases":results}
    (base/"fixture-verdict.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    print(json.dumps(data,sort_keys=True))

if __name__=="__main__":
    if not __debug__:raise SystemExit("Assertions required; do not use optimized Python")
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("source","original","prior1","prior2","diagnostic","output"):
        p.add_argument("--"+name,required=True,type=pathlib.Path)
    run(p.parse_args())
