#!/usr/bin/env python3
"""R98 repair50 measured residual inventory and publisher feasibility review.
No installation, no suppression, no promotion. Missing evidence is a blocker.
"""
import collections,concurrent.futures,hashlib,importlib.util,json,pathlib,re,subprocess,sys,zipfile
def mod(name):
    sp=importlib.util.spec_from_file_location(name,pathlib.Path(__file__).with_name(name+".py"))
    m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
pub=mod("r98-repair45-publisher-review")
prior=mod("r98-adm-independent-acceptance")
R=prior.require
E=prior.E
J=E+"r98-ajv8-joint/"
X=E+"r98-css-dual-joint/"
C=E+"r98-css-joint/"
N="r98-ajv8-native/"
D=E+"r98-diff-joint/"
ARCHIVES={
"joint":("17051460613.zip",8119364,"9c53e570159925a3cf32badb871671acf7f34ac92f68181a66d0d319ce2b2f15",501,None),
"independent":("17054300218.zip",743501,"97836a00c572201d1b62a1d7d21f73c6680c5c65d370aa0ae0da2dc9ba2194e8",82,None),
"explicit50":("17047207024.zip",7264914,"c0d40a0af4963ff16fdf03056dad520bbbb7276f750cc5748f8734f259141599",272,None)}

FIELDS=("dependencies","optionalDependencies","peerDependencies","bundleDependencies","bundledDependencies")
LIFECYCLE=("preinstall","install","postinstall")
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def read(p):return json.loads(p.read_bytes())
def version(v):return tuple(map(int,v.split("."))) if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",v or "") else None
def yarn_index(raw,root):
    idx=collections.defaultdict(list)
    for selector,rows in pub.lock(raw.decode()).items():
        name,sep,range_=selector.rpartition("@")
        if not sep or not name:continue
        flat={a[0]:a[1] for a in rows if len(a)==2 and a[0] in ("version","integrity")}
        if "version" not in flat:continue
        deps={};active=False
        for line in rows:
            if len(line)==1 and line[0].endswith(":"):active=line[0] in ("dependencies:","optionalDependencies:","peerDependencies:");continue
            if len(line)==2 and active:deps[line[0]]=line[1]
        idx[(name,flat["version"])].append({"selector":selector,"integrity":flat.get("integrity"),"dependencies":deps})
    return idx,root
def npm_index(lock):
    idx=collections.defaultdict(list)
    for path,p in lock["packages"].items():
        if not path or "node_modules/" not in path:continue
        name=p.get("name") or path.rsplit("node_modules/",1)[1]
        if not p.get("version"):continue
        deps={}
        for f in ("dependencies","optionalDependencies","peerDependencies"):deps.update(p.get(f,{}) or {})
        idx[(name,p["version"])].append({"selector":path,"integrity":p.get("integrity"),"dependencies":deps})
    return idx,lock["packages"][""]
def root_deps(root):
    d={}
    for k in ("dependencies","devDependencies","optionalDependencies","peerDependencies"):d.update(root.get(k,{}) or {})
    return d
def graph_rows(raw,idx,root,scope,targets):
    paths=0;rows=[]
    def walk(v,chain=(),parent=None):
        nonlocal paths
        R(not v.get("invalid") and not v.get("problems"),"actual graph problems "+scope)
        for n,b in (v.get("dependencies") or {}).items():
            paths+=1;k=chain+(n,);key=(n,b.get("version"))
            if key in targets:
                entries=idx.get(key,[])
                parents=idx.get(parent,[]) if parent else []
                constraints=sorted({x["dependencies"][n] for x in parents if n in x["dependencies"]}) if parent else ([root_deps(root)[n]] if n in root_deps(root) else [])
                rows.append({"scope":scope,"path":list(k),"name":n,"version":key[1],"parent":list(parent) if parent else None,"parent_constraints":constraints,"parent_lock_records":[x["selector"] for x in parents if n in x["dependencies"]],"target_lock_records":[x["selector"] for x in entries],"target_integrities":sorted({x["integrity"] for x in entries if x["integrity"]})})
            walk(b,k,key)
    walk(raw);return paths,rows
def metadata(n,v):
    try:
        d=json.loads(pub.get("https://registry.npmjs.org/"+n+"/"+v,4000000))
        R(d["name"]==n and version(d["version"]) is not None and (v=="latest" or d["version"]==v),"registry metadata identity")
        dist=d["dist"];R(dist["integrity"].startswith("sha512-"),"registry SHA512")
        keep={k:d.get(k) for k in (*FIELDS,"name","version","license","engines","bin","exports","main","type","deprecated")}
        keep.update({"dist":{"integrity":dist["integrity"],"shasum":dist["shasum"],"tarball":dist["tarball"]},"lifecycle":{f:d.get("scripts",{}).get(f) for f in LIFECYCLE}})
        return {"requested":v,"name":n,"record":keep}
    except Exception as e:return {"requested":v,"name":n,"error":str(e)[:250]}
def prep(orig,out):
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    z={k:prior.verify_archive(orig/v[0],*v[1:]) for k,v in ARCHIVES.items()}
    j,i,n=(z[k] for k in ("joint","independent","explicit50"))
    f="r98-ajv8-frozen-replay/"; o="r98-ajv50-acceptance-output/"
    raw=prior.load(i,o+"independent-osv.json")
    ids,findings=prior.findings(raw)
    scope={k:{tuple(x) for x in v} for k,v in prior.load(n,f+"scope.json").items()}
    R(ids==set().union(*scope.values())=={tuple(x) for x in prior.load(i,o+"expected.json")} and len(ids)==2280,"accepted identity scope")
    R(findings=={tuple(x) for x in prior.load(i,o+"expected-findings.json")} and len(findings)==150 and all(x[0]=="npm" for x in findings),"accepted findings")
    R((ids,findings)==prior.findings(prior.load(j,J+"osv-result.json"))==prior.findings(prior.load(n,f+"osv-result.json"))==prior.findings(prior.load(n,N+"osv-result.json")),"four actual scan results")
    R(prior.load(i,o+"summary.json")["independent_same_snapshot_scan_passed"] and prior.load(j,J+"summary.json")["actual_post_recovery_full_scan"],"accepted actual joint and independent evidence")
    targets={x[1:3] for x in findings};R(len(targets)==32 and len({x[0] for x in targets})==21,"complete remaining identity count")
    yi,yr=yarn_index(n.read(N+"candidate.lock"),prior.load(n,N+"candidate-package.json"))
    ni,nr=npm_index(prior.load(j,X+"red/candidate-package-lock.json"))
    ri,rr=npm_index(prior.load(j,X+"ren/candidate-package-lock.json"))
    graphs=[
      ("merged-intelligence",prior.load(j,J+"restored-npm.json"),yi,yr,2176,J+"restored-physical.json"),
      ("Node-RED native archive",prior.load(j,X+"red/restored-actual-npm.json"),ni,nr,1715,X+"red/restored-actual-physical.json"),
      ("Renovate native archive",prior.load(j,X+"ren/restored-actual-npm.json"),ri,rr,1208,X+"ren/restored-actual-physical.json")]
    allpaths=[];counts={};physical=[];physical_counts={}
    for sn,g,idx,root,want,ph in graphs:
        count,rows=graph_rows(g,idx,root,sn,targets);R(count==want,"actual graph count "+sn);counts[sn]=count;allpaths+=rows
        inv=prior.load(j,ph)
        pr=inv["rows"] if "rows" in inv else list(inv.values())
        R(len({r["path"] for r in pr})==len(pr),"unique physical paths "+sn)
        hit=[{"scope":sn,**r} for r in pr if (r["name"],r["version"]) in targets]
        R({(r["name"],r["version"]) for r in hit}=={(n,v) for e,n,v in scope[sn] if (n,v) in targets},"actual physical affected scope "+sn)
        physical+=hit;physical_counts[sn]=len(hit)
    R(len(allpaths)==80,"exact actual affected paths")
    write(out/"affected-physical-roots.json",physical)
    records=[]
    for r in raw["results"]:
        for x in r["packages"]:
            p=x["package"];k=(p["name"],p["version"])
            if k not in targets:continue
            matches=[v for v in x.get("vulnerabilities") or [] if not v.get("withdrawn")]
            fixed={}
            for v in matches:
                fixed[v["id"]]=sorted({e["fixed"] for a in v.get("affected",[]) if a.get("package",{}).get("name")==k[0] for t in a.get("ranges",[]) for e in t.get("events",[]) if "fixed" in e})
            paths=[v for v in allpaths if (v["name"],v["version"])==k]
            scopes=sorted(s for s,ks in scope.items() if ("npm",*k) in ks)
            missing=sorted(set(scopes)-{v["scope"] for v in paths})
            records.append({"name":k[0],"version":k[1],"matches":len(matches),"advisory_fixed_events":fixed,"scopes":scopes,"logical_paths":paths,"scopes_without_logical_path":missing,"unresolved_parent_path_count":sum(not x["parent_constraints"] for x in paths),"formal_repair":False})
    R(len(records)==32 and sum(x["matches"] for x in records)==150,"inventory coverage")
    write(out/"residual-inventory.json",records)
    write(out/"baseline-scope.json",{k:sorted(v) for k,v in scope.items()})
    write(out/"baseline-findings.json",sorted(findings))
    write(out/"inventory-summary.json",{"identities":len(ids),"remaining_matches":len(findings),"affected_identities":len(targets),"affected_package_names":len({x[0] for x in targets}),"distinct_advisory_ids":len({x[3] for x in findings}),"actual_graph_counts":counts,"actual_vulnerable_logical_paths":len(allpaths),"actual_vulnerable_physical_roots":len(physical),"affected_physical_counts":physical_counts,"scope_match_counts":{k:sum(x[:3] in v for x in findings) for k,v in scope.items()},"unresolved_parent_paths":sum(r["unresolved_parent_path_count"] for r in records),"unmapped_scope_count":sum(len(r["scopes_without_logical_path"]) for r in records),"formal_repair":False})
    queries=set(targets)|{(n,"latest") for n,v in targets}
    for r in records:
        queries.update((r["name"],v) for vs in r["advisory_fixed_events"].values() for v in vs if version(v) and version(v)>version(r["version"]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(lambda p:metadata(*p),sorted(queries)))
    write(out/"registry-metadata.json",results)
    md={(r["name"],r["requested"]):r["record"] for r in results if "record" in r}
    semver_path=pathlib.Path(subprocess.check_output(["npm","root","-g"],text=True).strip())/"npm/node_modules/semver"
    R(semver_path.is_dir(),"installed npm semver library")
    candidates=[];inputs=set();checks=[]
    for r in records:
        name,old=r["name"],r["version"];o=md.get((name,old))
        ver={v for vs in r["advisory_fixed_events"].values() for v in vs if version(v) and version(v)>version(old)}
        latest=md.get((name,"latest"))
        if latest and version(latest["version"])>version(old):ver.add(latest["version"])
        for v in sorted(ver,key=version):
            c=md.get((name,v)) or (latest if latest and latest["version"]==v else None)
            row={"name":name,"before":old,"after":v,"old_matches":r["matches"],"scopes":r["scopes"],"metadata_available":bool(o and c),"native_installed":False,"formal_repair":False}
            if o and c:
                lock_integrities={k for p in r["logical_paths"] for k in p["target_integrities"]}
                row["original_lock_integrity_bound"]=bool(lock_integrities and lock_integrities=={o["dist"]["integrity"]} and all(p["target_integrities"] for p in r["logical_paths"]))
                row["dependency_field_changes"]={k:{"before":o.get(k),"after":c.get(k)} for k in FIELDS if (o.get(k) or {})!=(c.get(k) or {})}
                row["lifecycle_changes"]={k:{"before":o["lifecycle"][k],"after":c["lifecycle"][k]} for k in LIFECYCLE if o["lifecycle"][k]!=c["lifecycle"][k]}
                row["entry_metadata_changes"]={k:{"before":o.get(k),"after":c.get(k)} for k in ("bin","exports","main","type","engines") if o.get(k)!=c.get(k)}
                row["candidate_already_present"]=("npm",name,v) in ids
                row["selector_constraints"]=sorted({k for p in r["logical_paths"] for k in p["parent_constraints"]})
                row["all_paths_mapped"]=not r["scopes_without_logical_path"] and not r["unresolved_parent_path_count"]
                checks.append((len(candidates),v,row["selector_constraints"]))
                inputs.add(("npm",name,v))
            candidates.append(row)
    result=json.loads(subprocess.check_output(["node","-e","const s=require(process.argv[1]);let a=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(a.map(([i,v,r])=>[i,r.map(x=>[x,!!s.validRange(x)&&s.satisfies(v,x)])])));",str(semver_path)],input=json.dumps(checks),text=True))
    for k,checks in result:
        candidates[k]["selector_checks"]=checks
        candidates[k]["all_selectors_allow"]=bool(checks and all(v for k,v in checks) and candidates[k]["all_paths_mapped"])
    R(inputs,"no candidate metadata")
    write(out/"candidate-review.json",candidates);write(out/"candidate-expected.json",sorted(inputs))
    write(out/"candidate-input.json",{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(inputs)]}]})
    print(json.dumps(read(out/"inventory-summary.json")));print("candidate identities",len(inputs),"metadata errors",sum("error" in x for x in results),flush=True)
def finish(out,work):
    R(not re.search(r"could not load db|Error during extraction|failed to load",(out/"candidate-stderr.txt").read_text(),re.I),"scanner diagnostics")
    seen,new=prior.findings(read(out/"candidate-osv.json"));expected={tuple(x) for x in read(out/"candidate-expected.json")}
    R(seen==expected,"exact candidate identity coverage")
    rows=read(out/"candidate-review.json");old={tuple(x) for x in read(out/"baseline-findings.json")}
    work.mkdir(mode=0o700,exist_ok=False);archives={}
    for r in rows:
        k=("npm",r["name"],r["after"])
        if not r["metadata_available"]:continue
        R(k in seen,"candidate scanned")
        r["candidate_matches"]=sum(x[:3]==k for x in new)
        r["fully_fixed_historical_snapshot"]=r["candidate_matches"]==0
        # A complete repair requires zero matches, not a deduplication benefit.
        r["strict_metadata_candidate"]=bool(r["fully_fixed_historical_snapshot"] and r["original_lock_integrity_bound"] and not r["dependency_field_changes"] and not r["lifecycle_changes"] and not r["entry_metadata_changes"] and r["all_paths_mapped"])
        r["publisher_pair_verified"]=False
        if r["strict_metadata_candidate"]:
            try:
                for v in (r["before"],r["after"]):
                    key=r["name"]+"@"+v
                    if key not in archives:archives[key]=pub.fetch(r["name"],v,work)
                a,b=(archives[r["name"]+"@"+v] for v in (r["before"],r["after"]))
                meta={(x["name"],x["record"]["version"]):x["record"] for x in read(out/"registry-metadata.json") if "record" in x}
                R(a["integrity"]==meta[(r["name"],r["before"])]["dist"]["integrity"] and b["integrity"]==meta[(r["name"],r["after"])]["dist"]["integrity"],"actual published tar matches metadata")
                R(all((a["manifest"].get(f) or {})==(b["manifest"].get(f) or {}) for f in FIELDS),"actual dependency field equality")
                R(all(a["manifest"].get("scripts",{}).get(f)==b["manifest"].get("scripts",{}).get(f) for f in LIFECYCLE),"actual lifecycle equality")
                R(all(a["manifest"].get(f)==b["manifest"].get(f) for f in ("bin","exports","main","type","engines")),"actual entry metadata equality")
                r["publisher_pair_verified"]=True
                r["candidate_sha256"]=b["sha256"]
            except Exception as e:r["publisher_error"]=str(e)[:250]
        r["route"]="strict_install_candidate" if r["publisher_pair_verified"] and r["all_selectors_allow"] else "requires_parent_source_adaptation" if r["publisher_pair_verified"] else "blocked_or_unverified"
    write(out/"candidate-review.json",rows)
    write(out/"candidate-findings.json",sorted(new))
    write(out/"verified-publisher-records.json",archives)
    verdict={"scanned_prospective_identities":len(seen),"review_rows":len(rows),"zero_match_rows":sum(r.get("fully_fixed_historical_snapshot",False) for r in rows),"strict_publisher_pairs_verified":sum(r.get("publisher_pair_verified",False) for r in rows),"routes":[r for r in rows if r.get("publisher_pair_verified")],"metadata_missing_rows":sum(not r["metadata_available"] for r in rows),"formal_repair":False,"native_installed":False}
    write(out/"review-verdict.json",verdict);print(json.dumps(verdict))
if __name__=="__main__":
    if sys.argv[1]=="prepare":prep(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="finish":finish(*map(pathlib.Path,sys.argv[2:]))
    else:raise ValueError("mode")
