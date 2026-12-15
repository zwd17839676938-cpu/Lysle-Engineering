#!/usr/bin/env python3
"""Bind workspace parser and KaTeX map sources to genuine publisher archives.
Scan versioned map identities separately from repair44 installed inventory.
"""
import base64, hashlib, importlib.util, io, json, pathlib, re, sys, tarfile

HERE=pathlib.Path(__file__).parent
spec=importlib.util.spec_from_file_location("publisher",HERE/"r98-repair45-publisher-review.py")
pub=importlib.util.module_from_spec(spec);spec.loader.exec_module(pub)
R=pub.require
VERSIONS=("11.17.2","12.2.0","12.3.0","12.4.0","12.4.1")
def load(p): return json.loads(p.read_text())
def write(p,x): p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def hashes(archive, paths):
    result={}
    with tarfile.open(archive) as t:
        for path in paths:
            try: m=t.getmember(path)
            except KeyError: continue
            R(m.isfile(),"publisher mapped file")
            result[path]=pub.sha(t.extractfile(m).read())
    return result
def acquire(out,work):
    inv=load(out/"inventory.json")
    R([x["version"] for x in inv["records"]]==list(VERSIONS),"five authenticated records")
    work.mkdir(parents=True,exist_ok=False)
    parser_meta=json.loads(pub.get("https://registry.npmjs.org/@mermaid-js/parser",10000000))
    stable=sorted([v for v in parser_meta["versions"] if re.fullmatch(r"2\.\d+\.\d+",v) and tuple(map(int,v.split(".")))>=(2,0,1)],key=lambda v:tuple(map(int,v.split("."))))
    R(1<=len(stable)<=16,"bounded eligible parser releases")
    cache={};acquisition=[]
    def get(n,v):
        k=(n,v)
        if k not in cache:
            try:
                x=pub.fetch(n,v,work)
                cache[k]=x
                acquisition.append({"name":n,"version":v,"sha256":x["sha256"],"integrity":x["integrity"],"license":x["license"]})
            except Exception as e:
                cache[k]=None;acquisition.append({"name":n,"version":v,"failure":str(e)[:400]})
        return cache[k]
    results=[]
    for r in inv["records"]:
        v=r["version"];old=v==VERSIONS[0];ids={tuple(x) for x in r["identified"]}
        kver=r["embedded_katex"];k=get("katex",kver)
        expected_k={"package/"+n:h for n,h in r["katex_sources"].items()}
        kh=hashes(work/("katex-"+kver+".tgz"),expected_k) if k else {}
        exact_k=kh==expected_k
        pversions=["1.2.1"] if old else stable
        expected=r["unresolved_parser_sources"];comparisons=[]
        for pv in pversions:
            p=get("@mermaid-js/parser",pv)
            actual=hashes(work/("_".join("@mermaid-js/parser".split("/"))+"-"+pv+".tgz"),expected) if p else {}
            matches=sum(actual.get(n)==h for n,h in expected.items())
            verified_lock=bool(p and p["integrity"]==inv["original_parser_lock"]["integrity"]) if old else None
            comparisons.append({"version":pv,"files_found":len(actual),"exact_matches":matches,"all_match":matches==len(expected),"original_lock_integrity_equal":verified_lock})
        matched=[p["version"] for p in comparisons if p["all_match"] and (not old or p["original_lock_integrity_equal"])]
        if len(matched)==1: ids.add(("npm","@mermaid-js/parser",matched[0]))
        # Resolve source repository metadata without claiming its source build has been reproduced.
        md=json.loads(pub.get("https://registry.npmjs.org/mermaid/"+v,4000000))
        R((md["name"],md["version"])==("mermaid",v),"registry metadata identity")
        githead=md.get("gitHead")
        if githead is not None: R(re.fullmatch(r"[a-f0-9]{40}",githead) is not None,"publisher gitHead")
        row={"version":v,"mapped_source_count":r["mapped_sources"],"katex_exact_publisher_source_equal":exact_k,"katex_publisher_sha256":k["sha256"] if k else None,"parser_comparisons":comparisons,"unique_exact_parser":matched[0] if len(matched)==1 else None,"unresolved_parser_sources":0 if len(matched)==1 else len(expected),"publisher_git_head":githead,"scan_identities":[list(x) for x in sorted(ids)],"all_mapped_source_categories_resolved":len(matched)==1 and exact_k and not r["other_unresolved_sources"],"complete_bundled_inventory":False}
        results.append(row)
        write(out/("scan-input-"+v+".json"),{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":ver}} for e,n,ver in sorted(ids)]}]})
    write(out/"mapped-publisher-resolution.json",{"records":results,"publisher_acquisition":acquisition,"scope":"official browser source map identities only; unversioned or unmatched bytes are not silently excluded from the completeness gate","formal_repair45":False})
    print(json.dumps(results),flush=True)

def scan_verdict(out):
    rows=load(out/"mapped-publisher-resolution.json")["records"];reports=[]
    for r in rows:
        v=r["version"];expected={tuple(x) for x in r["scan_identities"]};actual=set();found=set()
        data=load(out/("osv-"+v+".json"))
        for res in data["results"]:
            for item in res["packages"]:
                p=item["package"];k=(p["ecosystem"],p["name"],p["version"]);actual.add(k)
                found.update((*k,x["id"]) for x in item.get("vulnerabilities") or [] if not x.get("withdrawn"))
        R(actual==expected,"exact mapped scan identity set "+v)
        reports.append({"version":v,"identities":len(actual),"findings":[list(x) for x in sorted(found)],"matches":len(found),"all_mapped_source_categories_resolved":r["all_mapped_source_categories_resolved"],"unresolved_parser_sources":r["unresolved_parser_sources"]})
    before={tuple(x) for x in reports[0]["findings"]}
    oldids={tuple(x) for x in rows[0]["scan_identities"]}
    for r,p in zip(reports,rows):
        matches={tuple(x) for x in r["findings"]};ids={tuple(x) for x in p["scan_identities"]}
        r.update(removed_matches=[list(x) for x in sorted(before-matches)],introduced_matches=[list(x) for x in sorted(matches-before)],removed_identities=[list(x) for x in sorted(oldids-ids)],introduced_identities=[list(x) for x in sorted(ids-oldids)])
        r["strict_only_katex_identity_change"]=(all(x[1]=="katex" for x in (oldids^ids)) and p["all_mapped_source_categories_resolved"])
    write(out/"mapped-snapshot-verdict.json",{"records":reports,"same_historical_snapshot":True,"scanner_records_unsuppressed":True,"formal_installed_baseline_unchanged":True,"complete_bundled_inventory":False,"formal_repair45":False})
    print(json.dumps(reports),flush=True)
if __name__=="__main__":
    if sys.argv[1]=="acquire": acquire(pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]))
    elif sys.argv[1]=="scan-verdict": scan_verdict(pathlib.Path(sys.argv[2]))
    else: raise ValueError("mode")
