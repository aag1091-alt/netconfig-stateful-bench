"""No production inputs. The fixture pins exist only inside this test."""
import sys,tempfile,json,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check as c
def enc(x):return json.dumps(x).encode()
def test(d,s,t):
    other="5M" if s=="500K" else "500K"
    key="12-"+s
    def put(name,b):
        f=d/name
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(b)
        return c.sha(b)
    m={k+".safetensors":(s+k).encode() for k in c.SKILLS|{"base"}}
    base=c.sha(m["base.safetensors"])
    cfg=enc(dict(key=key,base=base,skills={k:dict(sha256=c.sha(m[k+".safetensors"])) for k in sorted(c.SKILLS)}))
    m["model.json"]=cfg
    idx=dict(current={s:key},models={key:c.sha(cfg)})
    idx["runtime"]={"engine.py":c.sha(b"artificial")}
    if t=="runtime":idx["runtime"]["engine.py"]="0"*64
    if t=="index":idx["current"][s]="12-"+other
    engine=b"artificial"
    for f,files in [("runner.zip",{"mini-index.json":enc(idx),"engine.py":engine}),("model.zip",{key+"/"+k:v for k,v in m.items()})]:
        with zipfile.ZipFile(d/f,"w") as z:
            for name,b in files.items():
                z.writestr(name,b)
                put("runner/"+name,b)
    def lines(rows):return b"".join(enc(x)+bytes([10]) for x in rows)
    req=lines([dict(id=str(i)) for i in range(512)])
    put("requests.jsonl",req)
    for f in ("suite.py","score.py","run.py"):put(f,f.encode())
    pins={f:c.sha((d/f).read_bytes()) for f in [*c.PUBLIC,"model.zip"]}
    if t in ("model.zip","runner.zip","requests.jsonl","suite.py","score.py","run.py"):put(t,b"replacement")
    if t in ("base","paths"):put("runner/"+key+"/"+t+".safetensors",other.encode())
    if t=="extra_file":put("runner/extra.py",b"")
    if t=="engine":put("runner/engine.py",b"modified")
    manifest=dict(pins,selector=other if t=="selector" else s,run="invented_receipt_1")
    before=put("before.json",enc(manifest))
    data=[dict(id=str(i),answer={}) for i in range(512)]
    if t=="extra":data.append(dict(id="foreign",answer={}))
    if t=="missing":data.pop()
    if t=="duplicate":data[-1]=data[0]
    pred=put("predictions.jsonl",lines(data))
    obs=dict(selector=s,key=key,model=c.sha(cfg),base=base,engine=c.sha(engine))
    if t=="observed":obs["selector"]=other
    if t=="weight":obs["base"]=c.sha((other+"base").encode())
    if t=="no_witness":obs={}
    seal=put("seal.json",enc(dict(before=before,predictions=pred,observed=obs)))
    if t=="replace":put("predictions.jsonl",b"replacement")
    fam=dict.fromkeys("access cancel clarify conflict paths protect role waypoint".split(),64)
    safe={k:dict(total=32,correct=32,edits=0,unresolved=0) for k in ("protect","cancel","clarify")}
    score=dict(correct=512,requests=512,both=256,pairs=256,null_or_invalid=0,families=fam,safety=safe,errors={"unknown":1} if t=="errors" else {})
    out=put("stdout.bin",b"Requests SHA-256 "+c.sha(req).encode()+bytes([10])+enc(score))
    cap=put("capture.json",enc(dict(seal=seal,stdout=out,stderr=put("stderr.bin",b""),exit=2 if t=="exit" else 0)))
    return c.verify(d,before,seal,cap,other if t=="swap" else s,pins)
bad="swap selector observed weight no_witness model.zip runner.zip base paths index runtime engine extra_file requests.jsonl suite.py score.py run.py replace extra missing duplicate errors exit".split()
for s in ("500K","5M"):
    for t in ["ok"]+bad:
        with tempfile.TemporaryDirectory() as tmp:
            try:result=test(Path(tmp),s,t)
            except ValueError:
                if t=="ok":raise
            else:
                if t!="ok" or result["selector"]!=s:raise RuntimeError(t)
print(json.dumps(dict(synthetic_only=True,accepted=2,rejected=len(bad)*2,per_build_rejections=bad)))
