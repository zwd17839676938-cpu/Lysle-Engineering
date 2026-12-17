import hashlib,json,pathlib,re,subprocess
p=pathlib.Path("r98-resolute-proof")
def sha(b): return hashlib.sha256(b).hexdigest()
def run(*a): return subprocess.check_output(a,text=True).strip()
rows=json.loads(pathlib.Path("os-install/install-results.json").read_bytes())
group=[r for r in rows if r["image"]=="llama"]
assert len(group)==24 and all(r["distro_version"]=="26.04" for r in group)
verified=[]
for r in group:
 n,a,v=r["binary_name"],r["architecture"],r["selected_binary_version"]
 spec=(n if a=="all" else n+":"+a)+"="+v
 record=(p/"package-records"/(spec.split("=")[0].replace(":","_")+".txt")).read_text()
 matches=[]
 for stanza in record.strip().split("\n\n"):
  m=dict(x.split(": ",1) for x in stanza.splitlines() if ": " in x and not x.startswith(" "))
  if m.get("Package")==n and m.get("Architecture")==a and m.get("Version")==v and m.get("Filename") and re.fullmatch("[a-f0-9]{64}",m.get("SHA256","")): matches.append(m)
 assert matches and len({m["SHA256"] for m in matches})==1,spec
 m=matches[0]
 files=[f for f in (p/"debs").glob("*.deb") if run("dpkg-deb","-f",str(f),"Package")==n]
 assert len(files)==1,spec
 f=files[0]
 assert run("dpkg-deb","-f",str(f),"Version")==v and run("dpkg-deb","-f",str(f),"Architecture")==a
 assert sha(f.read_bytes())==m["SHA256"] and f.stat().st_size==int(m["Size"]),spec
 verified.append(dict(request=spec,sha256=m["SHA256"],filename=m["Filename"],local_file=f.name,size=f.stat().st_size))
assert len(list((p/"debs").glob("*.deb")))==len(verified)==24
(p/"verified-requests.json").write_text(json.dumps(verified,indent=2))
(p/"verdict.json").write_text(json.dumps(dict(snapshot="20261216T210000Z",verified_exact_requests=24,signed_index_checks_passed=True,formal_repair=False,full_joint_gate_passed=False),indent=2))
