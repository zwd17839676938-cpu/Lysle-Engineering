#!/usr/bin/env python3
"""Measure genuine published browser assets and test the original editor adapter.
No dependency baseline change, distribution clearance, or formal repair45.
"""
import base64, hashlib, http.server, io, json, pathlib, re, sys, tarfile, threading, zipfile

VERSIONS=("11.17.2","12.2.0","12.3.0","12.4.0","12.4.1")
DIGESTS={
 "baseline":"674d70259e1cd020255b6b008be524aa74a945dd7ba4344ff1d88dff81eca9d4",
 "parent":"643a72c8105ef6dbdb8cfb260b0faec484bc2ec60b993912d974a86f46170e59",
 "source":"78b57a76eb7b6d5ee3333dfe8aa9285530f9ee71c02d39b7644f1c0a725ace14"}
PREFIX="native/node-red/"
PATHS={
 "config":"scripts/build/config.js",
 "editor":"packages/node_modules/@node-red/editor-client/src/js/ui/editors/mermaid.js",
 "jquery":"packages/node_modules/@node-red/editor-client/src/vendor/jquery/js/jquery-3.7.1.min.js",
 "vendor":"packages/node_modules/@node-red/editor-client/public/vendor/mermaid/mermaid.min.js"}
def req(ok, msg):
    if not ok: raise RuntimeError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def write(p, data): p.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n")
def archive(p,key):
    with p.open("rb") as f: req(hashlib.file_digest(f,"sha256").hexdigest()==DIGESTS[key],"original "+key+" digest")
    z=zipfile.ZipFile(p)
    req(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None,"original "+key+" CRC")
    return z

def prepare(originals,work,out):
    work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False)
    with archive(originals/"baseline.zip","baseline") as b, archive(originals/"parent.zip","parent") as m, archive(originals/"source.zip","source") as s:
        lock=json.loads(b.read("frozen/package-lock.json"))
        root=json.loads(b.read("frozen/package.json"))
        req(root["devDependencies"]["mermaid"]=="11.17.2" and lock["packages"]["node_modules/katex"]["version"]=="0.16.47","frozen inputs")
        reviews=json.loads(m.read("parent-review.json"))["reviewed_newer_versions"]
        pubs={x["version"]:x["sha256"] for x in reviews if x.get("publisher_verified")}
        sources={}
        with s.open("native-runtime.tar.gz") as f, tarfile.open(fileobj=f,mode="r|gz") as t:
            for x in t:
                for k,v in PATHS.items():
                    if x.name==PREFIX+v:
                        req(x.isfile() and k not in sources and x.size<10000000,"source member")
                        sources[k]=t.extractfile(x).read()
        req(sources.keys()==PATHS.keys(),"actual source members")
        req(b'path.join(NODE_MODULES, "mermaid/dist/mermaid.min.js")' in sources["config"] and b"vendor/mermaid/mermaid.min.js" in sources["config"],"build mapping")
        req(b"vendor/mermaid/mermaid.min.js" in sources["editor"] and b"await mermaid.render(" in sources["editor"],"editor mapping")
        for k in ("editor","jquery"): (work/(k+".js")).write_bytes(sources[k])
        records=[]
        for v in VERSIONS:
            raw=m.read("mermaid-"+v+".tgz")
            if v==VERSIONS[0]:
                req("sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()==lock["packages"]["node_modules/mermaid"]["integrity"],"original publisher integrity")
            else: req(sha(raw)==pubs[v],"candidate publisher integrity")
            with tarfile.open(fileobj=io.BytesIO(raw)) as t:
                p=json.load(t.extractfile("package/package.json"))
                js=t.extractfile("package/dist/mermaid.min.js").read()
                sm=t.extractfile("package/dist/mermaid.min.js.map").read()
            req((p["name"],p["version"])==("mermaid",v),"publisher manifest")
            req((js==sources["vendor"])==(v==VERSIONS[0]),"original served byte equality")
            markers=re.findall(rb'"renderToHTMLTree"\),[\w$]+="(\d+\.\d+\.\d+)"',js)
            req(len(markers)==1 and markers[0].decode()==("0.16.47" if v==VERSIONS[0] else "0.18.11"),"embedded KaTeX")
            source_map=json.loads(sm)
            paths=source_map["sources"]; contents=source_map["sourcesContent"]
            req(source_map["version"]==3 and len(paths)==len(set(paths))==len(contents) and all(isinstance(c,str) for c in contents) and bool(source_map["mappings"]),"source map structure")
            ids={("npm","mermaid",v)}
            rows=[]; parser={}; katex={}; unknown=[]
            for path,content in zip(paths,contents):
                digest=sha(content.encode("utf-8"))
                hit=re.search(r"/\.pnpm/([^/]+)/node_modules/((?:@[^/]+/)?[^/]+)/(.+)",path)
                if hit:
                    folder,name,relative=hit.groups();prefix=name.replace("/","+")+"@"
                    req(folder.startswith(prefix),"pnpm path name mismatch")
                    version=folder[len(prefix):].split("_")[0].split("(")[0]
                    req(re.fullmatch(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?",version) is not None,"unresolved pnpm version")
                    ids.add(("npm",name,version)); category="versioned-pnpm"
                    if name=="katex": katex[relative]=digest
                elif path.startswith("../src/"):
                    category="mermaid-own-source";name="mermaid";version=v
                elif path.startswith("../../parser/dist/"):
                    category="parser-workspace-unresolved";name="@mermaid-js/parser";version=None
                    parser["package/"+path.removeprefix("../../parser/")]=digest
                else:
                    category="unresolved";name=None;version=None;unknown.append(path)
                rows.append(dict(path=path,source_sha256=digest,category=category,name=name,version=version))
            req(len(parser)==32 and len(katex)==1 and not unknown,"source map classification")
            req(("npm","katex",markers[0].decode()) in ids,"KaTeX mapped identity")
            (work/("mermaid-"+v+".js")).write_bytes(js)
            write(out/("mapped-sources-"+v+".json"),rows)
            records.append(dict(version=v,publisher_sha256=sha(raw),bundle_sha256=sha(js),map_sha256=sha(sm),mapped_sources=len(rows),identified=[list(x) for x in sorted(ids)],unresolved_parser_sources=parser,katex_sources=katex,declared_parser=p["dependencies"]["@mermaid-js/parser"],embedded_katex=markers[0].decode(),other_unresolved_sources=unknown))
        write(out/"inventory.json",dict(records=records,original_editor_sha256=sha(sources["editor"]),original_jquery_sha256=sha(sources["jquery"]),original_build_config_sha256=sha(sources["config"]),original_served_sha256=sha(sources["vendor"]),original_parser_lock=lock["packages"]["node_modules/@mermaid-js/parser"],complete_bundled_inventory=False,formal_repair45=False))
        print(json.dumps([dict(version=r["version"],mapped_sources=r["mapped_sources"],identified=len(r["identified"]),parser_sources=len(r["unresolved_parser_sources"])) for r in records]),flush=True)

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
    req(len(records)==5 and all(x["passed"] for x in records),"actual browser regression")
if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="prepare": prepare(*map(pathlib.Path,sys.argv[2:]))
    elif mode=="browser": browser(pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]),sys.argv[4])
    else: raise ValueError("mode")
