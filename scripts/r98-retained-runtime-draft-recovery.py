import base64,hashlib,json,pathlib,shutil,sys,zipfile
TAR_SHA="d37511e340546136222775f4d0fb4447935073dcb9ed74bd2d8392ad1e51d535"
ZIP_SHA="78b57a76eb7b6d5ee3333dfe8aa9285530f9ee71c02d39b7644f1c0a725ace14"
PREFIX="UEsDBBQACAAAAJaWil0AAAAAAAAAAAAAAAAKAAAAU0hBMjU2U1VNU2QzNzUxMWUzNDA1NDYxMzYyMjI3NzVmNGQwZmI0NDQ3OTM1MDczZGNiOWVkNzRiZDJkODM5MmFkMWU1MWQ1MzUgIG5hdGl2ZS1ydW50aW1lLnRhci5negpQSwcIy9uWUlgAAABYAAAAUEsDBBQACAAAAJSWil0AAAAAAAAAAAAAAAAVAAAAbmF0aXZlLXJ1bnRpbWUudGFyLmd6"
SUFFIX="UEsHCN1qS6gWGUoOFhlKDlBLAQItAxQACAAAAJaWil3L25ZSWAAAAFgAAAAKAAAAAAAAAAAAIACkgQAAAABTSEEyNTZTVU1TUEsBAi0DFAAIAAAAlJaKXd1qS6gWGUoOFhlKDhUAAAAAAAAAAAAgAKSBkAAAAG5hdGl2ZS1ydW50aW1lLnRhci5nelBLBQYAAAAAAgACAHsAAADpGUoOAAA="
def require(v,label):
    if not v:raise RuntimeError(label)
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def recover(tar,out,proof):
    require(tar.stat().st_size==239737110 and digest(tar)==TAR_SHA,"exact retained R40 draft tar bytes")
    require(not out.exists(),"exclusive original output")
    with out.open("xb") as f,tar.open("rb") as source:
        f.write(base64.b64decode(PREFIX,validate=True));shutil.copyfileobj(source,f);f.write(base64.b64decode(SUFFIX,validate=True))
    require(out.stat().st_size==239737466 and digest(out)==ZIP_SHA,"exact original R39 ZIP wrapper byte hash")
    with zipfile.ZipFile(out) as z:
        require(z.namelist()==["SHA256SUMS","native-runtime.tar.gz"] and z.testzip() is None,"two exact originals CRC")
        require(z.read("SHA256SUMS")==f"{TAR_SHA}  native-runtime.tar.gz\n".encode(),"exact original inner manifest")
        with z.open("native-runtime.tar.gz") as f:require(hashlib.file_digest(f,"sha256").hexdigest()==TAR_SHA,"exact inner payload SHA256")
    proof.write_text(json.dumps({"original_artifact":16441455871,"draft_release":477163408,"draft_asset":861870199,"archive_size":out.stat().st_size,"archive_sha256":ZIP_SHA,"tar_sha256":TAR_SHA,"crc_entries":2,"internal_hashes":1,"original_zip_byte_hash_exact":True,"private_payload_published":False,"formal_repair":False},sort_keys=True,indent=2)+"\n")
SEC_ZIP_SHA="e042a89417dfab1823b60bb95c93adfee09256eaa6c4325c773b926ea24cd1a4"
SEC_MANIFEST_SHA="80bbe82a63f20dd38d3bb9cf065248520193ac5bc65cf71d452cd2de7faac377"
EVO_SHA="2bb178b573be7dbf57215623eee13238a3ea6d4eed7c2fd791eabaf820b01efc"
EVO_MANIFEST_SHA="14c7ca6b2e62b751e92795c42bab391746c923871f685bf57b2c0fbe1d191dfc"
def security(source,out,proof):
    require(source.stat().st_size==107369616 and digest(source)==SEC_ZIP_SHA,"exact retained R41 security draft ZIP")
    with zipfile.ZipFile(source) as z:
        names=z.namelist();require(len(names)==len(set(names)) and z.testzip() is None,"security draft CRC")
        files=[n for n in names if not n.endswith("/")]
        manifests=[n for n in files if pathlib.PurePosixPath(n).name=="SHA256SUMS"]
        require(len(manifests)==1,"one exact manifest")
        prefix=manifests[0].removesuffix("SHA256SUMS")
        raw=z.read(manifests[0]);require(digest_bytes(raw)==SEC_MANIFEST_SHA,"exact original security manifest")
        rows={}
        for line in raw.decode().splitlines():
            h,n=line.split("  ",1);require(n not in rows and len(h)==64 and pathlib.PurePosixPath(n).name==n and n not in (".",".."),"safe exact entry");rows[n]=h
        require(len(rows)==12 and set(files)=={prefix+n for n in rows}|{manifests[0]},"full exact original security inventory")
        require(all(n==prefix for n in names if n.endswith("/")),"no unexpected extra directories")
        out.mkdir(mode=0o700)
        for n,h in rows.items():
            with z.open(prefix+n) as src,(out/n).open("xb") as dst:shutil.copyfileobj(src,dst)
            require(digest(out/n)==h,"exact security member "+n)
        (out/"SHA256SUMS").write_bytes(raw)
    proof.write_text(json.dumps({"original_artifact":16447722444,"draft_release":477233514,"draft_asset":862045094,"draft_zip_sha256":SEC_ZIP_SHA,"original_manifest_sha256":SEC_MANIFEST_SHA,"exact_original_payloads":12,"original_zip_wrapper_reconstructed":False,"formal_repair":False},sort_keys=True,indent=2)+"\n")
def digest_bytes(b):return hashlib.sha256(b).hexdigest()
def evolution(source,manifest,out,proof):
    require(source.stat().st_size==101584886 and digest(source)==EVO_SHA,"exact retained R41 evolution tar")
    raw=manifest.read_bytes();require(digest_bytes(raw)==EVO_MANIFEST_SHA and raw==f"{EVO_SHA}  evolution-runtime.tar.gz\n".encode(),"exact original evolution manifest")
    out.mkdir(mode=0o700);shutil.copyfile(source,out/"evolution-runtime.tar.gz");(out/"SHA256SUMS").write_bytes(raw)
    require(digest(out/"evolution-runtime.tar.gz")==EVO_SHA,"exact staged evolution tar")
    proof.write_text(json.dumps({"original_artifact":16449855363,"draft_release":477234853,"draft_asset":862050076,"tar_sha256":EVO_SHA,"original_manifest_sha256":EVO_MANIFEST_SHA,"exact_original_payloads":1,"original_zip_wrapper_reconstructed":False,"formal_repair":False},sort_keys=True,indent=2)+"\n")
if __name__=="__main__":
    modes={"native":recover,"security":security,"evolution":evolution}
    modes[sys.argv[1]](*map(pathlib.Path,sys.argv[2:]))
