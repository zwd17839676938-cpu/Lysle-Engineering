#!/usr/bin/env python3
"""Independent full runtime package and candidate browser/snapshot verification.
The adapted package is local-only; never published as an authentic upstream archive.
"""
import base64,collections,hashlib,http.server,io,json,pathlib,re,sys,tarfile,threading,zipfile,gzip,shutil
VERSIONS=("original","candidate")
def req(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
def archive(p,digest):
    req(sha(p.read_bytes())==digest,"original ZIP digest "+p.name)
    z=zipfile.ZipFile(p);names=z.namelist()
    req(len(names)==len(set(names)) and z.testzip() is None,"original CRC")
    if "SHA256SUMS" in names:
        checked=set()
        for l in z.read("SHA256SUMS").decode().splitlines():
            h,n=l.split("  ",1);n=n.removeprefix("./")
            req(n not in checked and n!="SHA256SUMS" and sha(z.read(n))==h,"original member digest")
            checked.add(n)
        req(checked|{"SHA256SUMS"}==set(names),"original digest coverage")
    return z
def maps(raw):
    x=json.loads(raw);p=x["sources"];c=x["sourcesContent"]
    req(x["version"]==3 and len(p)==len(set(p))==len(c) and all(isinstance(s,str) for s in c),"source map structure")
    return dict(zip(p,map(lambda s:sha(s.encode()),c)))
def is_runtime(n):return n.endswith((".js",".mjs",".map"))
def tree(root):
    return {"package/dist/"+p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob("*") if p.is_file() and is_runtime(p.name)}
def group(path):
    if "/chunks/" in path:return path.split("/chunks/",1)[1].split("/",1)[0]
    return pathlib.PurePosixPath(path).name.removesuffix(".map")
def mapped(records):
    out={}
    for n,b in records.items():
        if not n.endswith(".map"):continue
        g=group(n);rows=out.setdefault(g,set())
        rows.update(maps(b).items())
    return out
def runtime_gate(root,candidate,originals,publishers,work,out):
    work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=True)
    with archive(originals/"success.zip","f5355152c7f953c1f4df0b76dd7e6b973f7c338081c4b44fd0fef214c21d964b") as z:
        prior=json.loads(z.read("source-build-verdict.json"))
        req(prior["strict_source_build_candidate"] and prior["original_official_bundle_byte_equal"],"prior build success")
    with archive(originals/"parent.zip","643a72c8105ef6dbdb8cfb260b0faec484bc2ec60b993912d974a86f46170e59") as z:
        raw=z.read("mermaid-11.17.2.tgz")
    req(sha(raw)=="6ad2f42c3fc26bbf9e45cbb6d11898972573ea52b33a5f4ff51952899f950ffd","old publisher")
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        official={}
        for m in t:
            p=pathlib.PurePosixPath(m.name)
            req(not p.is_absolute() and p.parts[0]=="package" and ".." not in p.parts,"publisher path")
            if m.isdir():continue
            req(m.isfile() and m.name not in official,"publisher member")
            official[m.name]=t.extractfile(m).read()
    pub={n:b for n,b in official.items() if is_runtime(n)}
    old=tree(root/"packages/mermaid/dist");new=tree(candidate/"packages/mermaid/dist")
    missing=sorted(pub.keys()-old.keys());extra=sorted(old.keys()-pub.keys())
    changed=sorted(n for n in pub.keys()&old.keys() if old[n]!=pub[n])
    oldsets=mapped(old);newsets=mapped(new)
    target=lambda x:"/node_modules/katex/" in x[0]
    old_non={g:{x for x in v if not target(x)} for g,v in oldsets.items()}
    new_non={g:{x for x in v if not target(x)} for g,v in newsets.items()}
    groups=sorted(set(old_non)|set(new_non));deltas={}
    for g in groups:
        a=old_non.get(g,set());b=new_non.get(g,set())
        if a!=b:deltas[g]={"removed":sorted(a-b),"added":sorted(b-a)}
    oldtargets={g:sorted(x for x in v if target(x)) for g,v in oldsets.items()}
    newtargets={g:sorted(x for x in v if target(x)) for g,v in newsets.items()}
    target_archive=publishers/"katex-0.18.2.tgz"
    req(sha(target_archive.read_bytes())=="a71df261a7080b53a4be44ea1b40e8e73e84cdd5d3311239310568e76437c018","candidate publisher")
    with tarfile.open(target_archive) as t:
        target_hashes={m.name.removeprefix("package/"):sha(t.extractfile(m).read()) for m in t if m.isfile()}
    target_ok=all(len(oldtargets.get(g,[]))==len(newtargets.get(g,[])) and all("katex@0.18.2/" in n and h==target_hashes.get(n.split("/node_modules/katex/",1)[1]) for n,h in newtargets.get(g,[])) for g in set(oldtargets)|set(newtargets))
    def pairs(d):return all((n+".map" in d) if not n.endswith(".map") else n.removesuffix(".map") in d for n in d)
    oldjs=old["package/dist/mermaid.min.js"];newjs=new["package/dist/mermaid.min.js"]
    req(sha(oldjs)==prior["original_bundle_sha256"] and sha(newjs)==prior["candidate_bundle_sha256"],"independent exact prior browser bytes")
    report={"original_publisher_runtime_files":len(pub),"original_rebuilt_runtime_files":len(old),"candidate_runtime_files":len(new),"missing_original":missing,"extra_original":extra,"changed_original":changed,"non_target_group_deltas":deltas,"original_target_sources":oldtargets,"candidate_target_sources":newtargets,"target_sources_exact":target_ok,"paired_source_maps":pairs(old) and pairs(new),"original_all_runtime_bytes_equal":not (missing or extra or changed),"candidate_browser_sha256":sha(newjs),"original_browser_sha256":sha(oldjs),"formal_repair45":False}
    write(out/"full-runtime-verdict.json",report)
    print(json.dumps({k:v for k,v in report.items() if k not in ("original_target_sources","candidate_target_sources","non_target_group_deltas")}),flush=True)
    # Prepare the two browser fixtures independently of the wider package verdict.
    with archive(originals/"source.zip","78b57a76eb7b6d5ee3333dfe8aa9285530f9ee71c02d39b7644f1c0a725ace14") as s:
        paths={"editor":"native/node-red/packages/node_modules/@node-red/editor-client/src/js/ui/editors/mermaid.js","jquery":"native/node-red/packages/node_modules/@node-red/editor-client/src/vendor/jquery/js/jquery-3.7.1.min.js","vendor":"native/node-red/packages/node_modules/@node-red/editor-client/public/vendor/mermaid/mermaid.min.js"}
        sources={}
        with s.open("native-runtime.tar.gz") as f,tarfile.open(fileobj=f,mode="r|gz") as t:
            for m in t:
                for k,n in paths.items():
                    if m.name==n:
                        req(m.isfile() and k not in sources and m.size<10000000,"actual fixture member")
                        sources[k]=t.extractfile(m).read()
        req(sources.keys()==paths.keys() and sources["vendor"]==oldjs,"actual original served bytes")
        for k in ("editor","jquery"):(work/(k+".js")).write_bytes(sources[k])
    (work/"mermaid-original.js").write_bytes(oldjs);(work/"mermaid-candidate.js").write_bytes(newjs)
    with archive(originals/"browser.zip","8a041a010ce701632320b703df268b3abdd6bbb1f45a21771f333e16ea1d119f") as z:
        r=json.loads(z.read("mapped-publisher-resolution.json"))["records"][0]
        rows=json.loads(z.read("mapped-sources-11.17.2.json"))
        observed=maps(old["package/dist/mermaid.min.js.map"])
        req(observed=={x["path"]:x["source_sha256"] for x in rows},"previous full mapped source inventory")
        before={tuple(x) for x in r["scan_identities"]}
        req(r["all_mapped_source_categories_resolved"] and len(before)==62 and ("npm","katex","0.16.47") in before,"previous exact scan scope")
        after=(before-{("npm","katex","0.16.47")})|{("npm","katex","0.18.2")}
        nmap=maps(new["package/dist/mermaid.min.js.map"])
        req({x:h for x,h in observed.items() if "/node_modules/katex/" not in x}=={x:h for x,h in nmap.items() if "/node_modules/katex/" not in x},"candidate browser non-target map exact")
        req(sum("/node_modules/katex/" in n for n in nmap)==1 and len(nmap)==1151,"candidate target mapped record")
        (out/"original-osv.json").write_bytes(z.read("osv-11.17.2.json"))
    for label,ids in (("original",before),("candidate",after)):
        write(out/("expected-"+label+".json"),sorted(ids))
        write(out/("scan-input-"+label+".json"),{"results":[{"packages":[{"package":{"ecosystem":e,"name":n,"version":v}} for e,n,v in sorted(ids)]}]})
    # Never stage a local package unless every original runtime asset reproduces.
    if not(report["original_all_runtime_bytes_equal"] and not deltas and target_ok and report["paired_source_maps"] and len(pub)==552 and len(old)==552):
        write(out/"local-package-verdict.json",{"staged":False,"reason":"full runtime gate did not pass","formal_repair45":False})
        return
    manifest=json.loads(official["package/package.json"]);req(manifest["dependencies"]["katex"]=="^0.16.47","publisher target selector")
    manifest["dependencies"]["katex"]="0.18.2"
    payload={n:b for n,b in official.items() if not is_runtime(n)}
    payload["package/package.json"]=(json.dumps(manifest,indent=2)+"\n").encode()
    payload.update(new)
    # Deterministic local tar, retain all original non-runtime files and licenses.
    tarpath=work/"mermaid-local-adapted.tgz"
    with tarpath.open("wb") as file,gzip.GzipFile(filename="",mode="wb",fileobj=file,mtime=0) as gz,tarfile.open(fileobj=gz,mode="w") as t:
        for n,b in sorted(payload.items()):
            m=tarfile.TarInfo(n);m.size=len(b);m.mode=0o644;m.mtime=0;t.addfile(m,io.BytesIO(b))
    raw=tarpath.read_bytes()
    write(out/"local-package-verdict.json",{"staged":True,"version":manifest["version"],"local_adaptation_not_upstream":True,"sha256":sha(raw),"integrity":"sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode(),"files":len(payload),"original_nonruntime_retained":len(official)-len(pub)-1,"license_retained":True,"formal_repair45":False})
def findings(data):
    ids=set();f=set()
    for r in data["results"]:
        for item in r["packages"]:
            p=item["package"];k=(p["ecosystem"],p["name"],p["version"]);ids.add(k)
            f.update((*k,v["id"]) for v in item.get("vulnerabilities") or [] if not v.get("withdrawn"))
    return ids,f
def scan(out):
    vals={}
    for label in VERSIONS:
        ids,f=findings(json.loads((out/("osv-"+label+".json")).read_text()))
        req(ids=={tuple(x) for x in json.loads((out/("expected-"+label+".json")).read_text())},"exact scanned identity set")
        vals[label]=(ids,f)
    oi,of=vals["original"];ni,nf=vals["candidate"];req((oi,of)==findings(json.loads((out/"original-osv.json").read_text())),"prior raw scanner replay")
    r={"original_identities":len(oi),"candidate_identities":len(ni),"original_matches":len(of),"candidate_matches":len(nf),"removed":sorted(of-nf),"introduced":sorted(nf-of),"same_snapshot":True,"formal_installed_baseline_unchanged":True,"formal_repair45":False}
    write(out/"candidate-snapshot-verdict.json",r);print(json.dumps(r),flush=True)
    req(len(oi)==len(ni)==62 and len(of)==10 and len(nf)==9 and of-nf=={("npm","katex","0.16.47","GHSA-238p-pmpm-9mq7")} and not nf-of,"strict actual candidate browser vulnerability benefit")
def browser(work,out,executable):
    from playwright.sync_api import sync_playwright
    html=b"""<!doctype html><meta charset="utf-8"><title>R98 editor adapter fixture</title><body>
<div class="mermaid" id="flow"></div><div class="mermaid" id="math"></div><div class="mermaid" id="invalid"></div>
<script src="jquery.js?v=r98"></script><script>window.RED={editor:{},settings:{get:(k,d)=>d}};</script>
<script src="editor.js?v=r98"></script></body>"""
    records=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=executable,headless=True,chromium_sandbox=True,timeout=20000,args=["--disable-dev-shm-usage","--disable-background-networking"])
        try:
            for v in VERSIONS:
                payload={"/":html,"/jquery.js":(work/"jquery.js").read_bytes(),"/editor.js":(work/"editor.js").read_bytes(),"/vendor/mermaid/mermaid.min.js":(work/("mermaid-"+v+".js")).read_bytes()}
                requests=[];errors=[];blocked=[]
                class Handler(http.server.BaseHTTPRequestHandler):
                    def do_GET(self):
                        path=self.path.split("?",1)[0];requests.append(path);data=payload.get(path)
                        if data is None: self.send_error(404);return
                        self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8" if path=="/" else "application/javascript");self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
                    def log_message(self,*args): pass
                with http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
                    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                    origin=f"http://127.0.0.1:{server.server_port}"
                    page=browser.new_page();page.set_default_timeout(20000)
                    def route_handler(route):
                        if route.request.url.startswith(origin+"/"): route.continue_()
                        else: blocked.append(route.request.url);route.abort()
                    page.route("**/*",route_handler)
                    page.on("pageerror",lambda e: errors.append(str(e)))
                    page.on("requestfailed",lambda r: errors.append("requestfailed: "+r.url))
                    record=dict(version=v,passed=False,browser_version=browser.version)
                    try:
                        page.goto(origin+"/",wait_until="domcontentloaded",timeout=15000)
                        page.evaluate("""() => {
                            document.querySelector('#flow').dataset.c64=btoa('flowchart TD\\n A[Start] --> B[End]');
                            document.querySelector('#math').dataset.c64=btoa('flowchart TD\\n A["$$x^2$$"] --> B["Done"]');
                            document.querySelector('#invalid').dataset.c64=btoa('not-a-diagram');
                            RED.editor.mermaid.render();
                        }""")
                        page.wait_for_function("""() => document.querySelector('#flow svg') && document.querySelector('#math svg') && document.querySelector('#math .katex, #math math, #math .katex-html') && document.querySelector('#invalid[mermaid-processed] > div')""",timeout=25000)
                        req(page.locator("#flow").inner_text().find("Start")>=0,"flow text")
                        req(page.locator("#invalid svg").count()==0,"invalid diagram unexpectedly rendered")
                        first=page.locator("#flow svg").get_attribute("id")
                        req(bool(first),"initial SVG id")
                        page.evaluate("() => RED.editor.mermaid.setTheme(true)")
                        page.wait_for_function("(old) => {const e=document.querySelector('#flow svg');return e && e.id!==old && !!document.querySelector('#math svg') && !!document.querySelector('#math .katex, #math math, #math .katex-html')}",arg=first,timeout=25000)
                        req(requests.count("/vendor/mermaid/mermaid.min.js")==1,"actual lazy load count")
                        req(not errors and not blocked,"unexpected browser error or request")
                        record.update(passed=True,flowchart=True,formula=True,invalid_diagram_rejected=True,theme_rerender=True,lazy_vendor_requests=1)
                    except Exception as e:
                        record["failure"]=str(e)[:1600]
                        try: record["observed_dom"]=page.locator("body").inner_text(timeout=1000)[:1200]
                        except Exception: pass
                    finally:
                        record.update(requests=requests,page_errors=errors,blocked_external=blocked);page.close();server.shutdown();thread.join()
                    records.append(record)
                    print(json.dumps(record),flush=True)
                    write(out/"browser-verdict.json",dict(records=records,original_adapter=True,synthetic_host=True,full_editor=False,sandbox_requested=True,formal_repair45=False))
        finally: browser.close()
    req(len(records)==len(VERSIONS) and all(x["passed"] for x in records),"actual browser regression")

if __name__=="__main__":
    if sys.argv[1]=="prepare":runtime_gate(*map(pathlib.Path,sys.argv[2:]))
    elif sys.argv[1]=="browser":browser(pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]),sys.argv[4])
    elif sys.argv[1]=="scan":scan(pathlib.Path(sys.argv[2]))
    else:raise ValueError("mode")
