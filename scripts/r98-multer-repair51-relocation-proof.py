#!/usr/bin/env python3
"""Bind actual failed explicit51 replay; diagnose only the exact ten local
file URI directory differences. Do not normalize the npm output used by the
acceptance gate. The workflow remeasures at the original disposable path."""
import hashlib,importlib.util,json,pathlib,posixpath,re,stat,sys,zipfile
def require(v,label):
    if not v:raise RuntimeError(label)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_text(json.dumps(v,indent=2,sort_keys=True)+"\n")
PREFIX="r98-multer51-frozen-measure/"
NATIVE="r98-multer51-native/"
OLD="/home/runner/work/Lysle-Engineering/Lysle-Engineering/source/anythingllm/server-r98-multer51-candidate"
NEW="/home/runner/work/Lysle-Engineering/Lysle-Engineering/source/anythingllm/server-r98-multer51-frozen-measure"
def bind(archive,out):
    raw=archive.read_bytes()
    require(len(raw)==8236802 and sha(raw)=="1744d4bc72cd4d53b80344369c72b76073e7f7ad0f0a245ede5d2b3f948b4c1e","actual prior explicit failure original")
    with zipfile.ZipFile(archive) as z:
        names=set(z.namelist());require(len(names)==len(z.namelist())==337 and z.testzip() is None,"exact CRC members")
        for x in z.infolist():
            q=pathlib.PurePosixPath(x.filename);require(not q.is_absolute() and ".." not in q.parts and "\\" not in x.filename and not stat.S_ISLNK(x.external_attr>>16),"safe archive member")
        counts={}
        for n in sorted(names):
            if not n.endswith("SHA256SUMS"):continue
            prefix=posixpath.dirname(n);seen=set()
            for line in z.read(n).decode().splitlines():
                h,k=re.fullmatch(r"([a-f0-9]{64}) [ *](.+)",line).groups()
                require(not pathlib.PurePosixPath(k).is_absolute() and ".." not in pathlib.PurePosixPath(k).parts,"safe hash path")
                k=posixpath.normpath(posixpath.join(prefix,k))
                require(k not in seen and sha(z.read(k))==h,"exact internal hash "+k);seen.add(k)
            covered={k for k in names if k.startswith(prefix+"/")} if prefix else names
            excluded={n} if prefix else {k for k in names if k.endswith("SHA256SUMS")}
            require(seen|excluded==covered,"complete manifest");counts[n]=len(seen)
        require(counts["SHA256SUMS"]==328 and sum(counts.values())==546,"exact complete evidence hashes")
        a=z.read(NATIVE+"candidate-npm.json");b=z.read(PREFIX+"candidate-npm.json")
        require(sha(a)=="795c2a769e7207d0bdb4ef081b97e9bdb055ddbb1ee263a43831f315e9dd8cae" and sha(b)=="12b7efb53ce010435f553cae4ab8883889eb17586b1e11f385068c64381049d1","exact actual raw graph pair")
        require(z.read(NATIVE+"candidate-physical.json")==z.read(PREFIX+"candidate-physical.json") and z.read(NATIVE+"candidate-resolution-proof.json")==z.read(PREFIX+"candidate-resolution-proof.json"),"actual physical and Node resolution equality")
        d=json.loads(z.read(PREFIX+"logical-delta-proof.json"));require(d["actual_paths"]==2160 and not d["extra"] and not d["missing"] and not d["changed"],"exact unfiltered logical result")
        assert sha(z.read(PREFIX+"placement-proof.json"))=="99c0325b7ea8d95016c64231659d10b9b19f96b1181b2895928ea3aceb529497"
        p=json.loads(z.read(PREFIX+"placement-proof.json"));require(p["physical_inventory_equal"] and p["all_untouched_payloads_equal"] and p["explicit_placement_reconstruction"] and p["unchanged_package_payload_count"]==985 and len(p["exact_installed_payloads"])==48 and len(p["removed_extra"])==28 and p["retained_multer_mkdirp_link_verified"] and not p["formal_repair"],"actual placement success")
        changes=[]
        def walk(a,b,path=()):
            if isinstance(a,dict):
                require(isinstance(b,dict) and set(a)==set(b),"exact raw keys")
                for k,v in a.items():walk(v,b[k],path+(k,))
            elif isinstance(a,list):
                require(isinstance(b,list) and len(a)==len(b),"exact raw list")
                for i,(x,y) in enumerate(zip(a,b)):walk(x,y,path+(str(i),))
            elif a!=b:
                require(path[-1]=="resolved" and isinstance(a,str) and a.startswith("file:"+OLD+"/r98-local/") and b=="file:"+NEW+a[len("file:"+OLD):],"unexplained raw graph difference")
                changes.append({"path":list(path),"native":a,"replay":b})
        walk(json.loads(a),json.loads(b));require(len(changes)==10,"exact ten actual file URI location differences")
        out.mkdir(mode=0o700)
        for n in ("candidate-npm.json","candidate-physical.json","candidate-resolution-proof.json","placement-proof.json","logical-delta-proof.json","nested-preservation-proof.json"):
            (out/n).write_bytes(z.read(PREFIX+n))
        write(out/"relocation-diagnosis.json",{"artifact":17073569609,"actual_raw_differences":changes,"physical_and_logical_equal":True,"raw_byte_gate_passed":False,"formal_repair":False})
def remap(root,out,native,script):
    spec=importlib.util.spec_from_file_location("native51",script);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    observed=m.nested_snapshot(root/"node_modules/multer/node_modules")
    original=load(native/"nested-preservation-proof.json")
    pre=load(out/"pre-relocation-nested-preservation-proof.json")
    require(original["equal"] and original["before"]==original["after"]==observed,"actual remapped nested tree and exact link state equal to original at same location")
    require(pre["explicit_reconstruction_reference_equal"] and pre["equal"] and pre["before"]==pre["after"],"actual pre-relocation nested proof")
    write(out/"nested-preservation-proof.json",{"before":observed,"after":observed,"equal":True,"registered_nested_packages":0,"prior_failure_artifact":17058500718,"explicit_reconstruction_reference_equal":True,"actual_remapped_path":True})
if __name__=="__main__":
    globals()[sys.argv[1]](*map(pathlib.Path,sys.argv[2:]))
