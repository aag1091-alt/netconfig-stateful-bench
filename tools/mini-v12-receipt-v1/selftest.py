"""Disposable invented files, no released artifact or actual output required."""
from pathlib import Path
import hashlib,json,tempfile,sys,subprocess
def enc(x):return json.dumps(x).encode()
def h(x):return hashlib.sha256(x).hexdigest()
def test(t):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        def put(f,b):
            (d/f).write_bytes(b)
            return h(b)
        req=b"".join(enc(dict(id=str(i)))+b"\n" for i in range(512))
        rows=[dict(id=str(i),answer={}) for i in range(512)]
        if t=="duplicate":rows[0]=rows[1]
        if t=="foreign":rows[0]["id"]="new"
        if t=="omission":rows.pop()
        if t in ("null","valid_null"):rows[0]["answer"]=None
        src={f:put(f,f.encode()) for f in ["model.zip","runner.zip","score.py"]}
        src["requests.jsonl"]=put("requests.jsonl",req)
        if t=="missing_runner_pin":del src["runner.zip"]
        pre=put("before.json",enc(dict(run="synthetic_check_1",**src)))
        ans=put("predictions.jsonl",b"".join(enc(r)+b"\n" for r in rows))
        seal=put("seal.json",enc(dict(before=pre if t!="cross_run" else "0"*64,predictions=ans)))
        fam=dict.fromkeys("access cancel clarify conflict paths protect role waypoint".split(),64)
        safety={k:dict(total=32,correct=32,unresolved=0,edits=0) for k in ("protect","cancel","clarify")}
        o=dict(requests=512,pairs=256,correct=512,both=256,null_or_invalid=0,families=fam,safety=safety,errors={})
        if t=="valid_null":
            o.update(null_or_invalid=1,correct=511,both=255)
            fam["access"]=63
        if t=="perfect_invalid":o["errors"]={"unknown":1}
        if t=="empty_list":o["errors"]=[]
        if t=="no_errors":del o["errors"]
        if t=="wrong_pairs":o["pairs"]=255
        if t=="wrong_total":o["requests"]=511
        if t=="impossible":o["both"]=255
        if t=="bool_count":o["null_or_invalid"]=False
        if t=="family":fam["access"]=62
        if t=="safety":safety["cancel"]["edits"]=1
        header="Requests SHA-256 "+(h(req) if t!="header" else "0"*64)+"\r\n"
        out=put("stdout.bin",header.encode()+enc(o))
        err=put("stderr.bin",b"warning" if t=="stderr" else b"")
        exitcode={"exit":2,"bool_exit":False}.get(t,0)
        cap=put("capture.json",enc(dict(seal=seal,stdout=out,stderr=err,exit=exitcode)))
        if t.startswith("replace_"):put(t[8:],b"changed")
        if t=="missing_seal":(d/"seal.json").unlink()
        cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).with_name("check.py").resolve()),tmp,pre,seal,cap]
        if t!="public_gate":cmd.append("--synthetic-only")
        p=subprocess.run(cmd,cwd=tmp,capture_output=True,timeout=5)
        if t in ("valid","valid_null"):
            if p.returncode or json.loads(p.stdout)["status"]!="synthetic-only":raise RuntimeError(t)
        elif p.returncode!=2 or p.stdout:raise RuntimeError(t)
tests="valid valid_null public_gate duplicate foreign omission null missing_runner_pin missing_seal cross_run perfect_invalid empty_list no_errors wrong_pairs wrong_total impossible bool_count family safety header stderr exit bool_exit".split()
tests+=["replace_"+f for f in "model.zip runner.zip requests.jsonl predictions.jsonl score.py stdout.bin capture.json".split()]
for t in tests:test(t)
print(json.dumps(dict(checks=len(tests),synthetic_accepted=2,rejected=len(tests)-2)))
