"""Abstract test-only generator. No model, real suite or responses."""
import sys,json,tempfile,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check as c
FAKE=b"""
import json
from types import SimpleNamespace
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def cases(seed=1):
    return {str(i):SimpleNamespace(reference={'n':i},pair=i//2,family='artificial',decision='other') for i in range(512)}
def inputs(rows):return b'artificial'
"""
def trial(d,t):
    def put(n,x):
        b=x if isinstance(x,bytes) else c.wire(x).encode()
        (d/n).write_bytes(b)
        return c.sha(b)
    mock=lambda k:c.sha(k.encode())
    fields={k:mock(k) for k in ("config","token_ids","prompt","label_order")}
    arms={a:dict(step=i,archive=mock(a+"zip"),adapter=mock(a+"adapter"),decision=mock(a+"decision"))
          for i,a in enumerate(c.ARMS)}
    commitment=put("profile.json",dict(fields,base="synthetic",revision="a"*40,underlying_adapter=None,arms=arms))
    p=c.profile(d,commitment)
    p["requests"]=c.sha(b"artificial")
    for f in p["files"]:
        b=Path(sys.argv[1]).read_bytes() if f=="score.py" else FAKE if f=="suite.py" else b"mock"
        p["files"][f]=put(f,b)
    b={k:c.sha(k.encode()) for k in ("driver","snapshot","environment","tokenizer")}
    pre=put("before.json",dict(b,profile=commitment,scorer_host=c.sha(Path(c.__file__).read_bytes()),session="synthetic_checks"))
    seals=[]
    for arm in c.ARMS:
        obs={k:p[k] for k in ("requests","base","revision","underlying_adapter","config","token_ids","prompt","label_order")}
        obs.update(p["arms"][arm],runner=p["files"]["mini-runner-v12.zip"],**b)
        records=[dict(id=str(i),answer={"n":i}) for i in range(512)]
        if t=="valid":records[0 if arm=="left" else 3]["answer"]=None
        if arm=="right":
            if t in obs:obs[t]=p["arms"]["left"].get(t,"changed")
            if t=="duplicate":records[0]=records[1]
            if t=="omit":records.pop()
            if t=="extra":records.append(records[0])
            if t=="foreign":records[0]["id"]="outside"
            if t=="bad":records[0]["answer"]=1
            if t=="missing_witness":obs.clear()
        out=put(arm+".jsonl",b"".join(c.wire(x).encode()+bytes([10]) for x in records))
        seals.append(put(arm+".seal.json",dict(before=pre,arm=arm,run="same" if t=="repeat" else arm,first=t!="retry",generator_exit=int(t=="generator_exit"),output=out,witness=c.sha(arm.encode()),observed=obs)))
    if t=="change":put("left.jsonl",b"changed")
    if t=="reverse":seals.reverse()
    if t=="no_seal":(d/"left.seal.json").unlink()
    return c.compare(d,pre,seals,p)
tests="adapter archive decision step runner revision requests token_ids label_order prompt config environment snapshot driver tokenizer duplicate omit extra foreign bad missing_witness repeat retry generator_exit change reverse no_seal".split()
for t in ["valid","perfect"]+tests:
    with tempfile.TemporaryDirectory() as td:
        try:out=trial(Path(td),t)
        except (ValueError,FileNotFoundError):
            if t in ("valid","perfect"):raise
        else:
            if t not in ("valid","perfect"):raise RuntimeError(t)
            n=int(t=="valid")
            for k,total in (("requests",512),("pairs",256)):
                if out[k]!=dict(left_only=n,right_only=n,both=total-2*n,neither=0):raise RuntimeError("tally")
for rc,err in [(2,{}),(0,{"unknown":1}),(0,[])]:
    raw=b"Requests SHA-256 x\n"+c.wire(dict(errors=err,correct=512,both=256,requests=512,pairs=256)).encode()
    try:c.native(subprocess.CompletedProcess([],rc,raw,b""),"x")
    except ValueError:pass
    else:raise RuntimeError("invalid score")
print(c.wire(dict(synthetic_only=True,matched_controls=2,rejections=len(tests)+3,negative=tests+["scorer_exit","nonempty_errors","nonobject_errors"])))
