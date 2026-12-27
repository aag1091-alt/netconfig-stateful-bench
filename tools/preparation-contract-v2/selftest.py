"""Invented records only. No genuine attestations, executable producers or user records."""
import json,hashlib,sys,tempfile,subprocess
from pathlib import Path
from copy import deepcopy
V=Path(__file__).with_name("verify.py").resolve()
H=lambda b:hashlib.sha256(b).hexdigest()
B=lambda x:json.dumps(x,sort_keys=True,separators=(",",":")).encode()
D=lambda x:H(B(x))
CORE="2fc568aa19e819f783508049248d51fc16926b7e1ff16d040ee5f82347e8279b"
REG=D("synthetic registration")
def build(root,t):
    def put(name,obj):
        (root/name).write_bytes(B(obj))
        return D(obj)
    z={k:D("mock-"+k) for k in "environment policy input_schema return_schema direct_identity shared_identity direct_source adapter collector".split()}
    z.update(shared_source=CORE,verifier=H(V.read_bytes()))
    m=dict(version="prep/2",framework="sha256:"+CORE)
    p=dict(run="invented",registration=REG,pins=z)
    w=dict(run="invented")
    for d in ("switch","printer"):
        switch=d=="switch"
        op="set" if switch else "read"
        it=dict(op=op,target="label",capability="f")
        rule=dict(op=op,identity="oid",capability="f")
        ctx=dict(actor="a",session="s",revision=2,authority=3)
        bind=dict(ctx,identity="oid")
        if switch:
            it.update(value=6,unit="ticks")
            rule.update(type="int",unit="ticks",min=0,max=12,step=2)
            old=2
            good=dict(status="edit",binding=bind,changes=[dict(target="label",capability="f",unit="ticks",old=2,new=6)])
        else:
            it.update(scope="mine")
            rule.update(scope="mine",type="ordered_ids")
            old=dict(count=3,rows=[dict(id="z",owner="a"),dict(id="q",owner="b"),dict(id="c",owner="a")])
            if t=="no_foreign":old["rows"][1]["owner"]=None
            if t=="sorted":old["rows"].reverse()
            good=dict(status="answer",revision=2,ids=["c","z"] if t=="sorted" else ["z","c"])
        state=dict(ctx,complete=True,targets=[dict(target="label",identity="oid",values=dict(f=old))])
        src=[]
        plans=[]
        groups=p[d]=[]
        roster=[]
        for j in range(3):
            k=str(j)
            x=dict(intent=it,state=state,capabilities=dict(revision=2,items=[rule]),permission=dict(bind,capability="f",op=op,allowed=j!=1))
            a=good if j!=1 else dict(status="denied")
            src.append(dict(device=d,id=k,input=x))
            plans.append(dict(device=d,id=k,input_sha256=D(x),plan=a))
            groups.append(dict(id=k,group=str(j%2),original=j<2))
            roster.append(dict(id=k,input_sha256=D(x),expected_sha256=D(a)))
        h=put(d+".source.json",src)
        m[d]=dict(count=3,source_sha256=h,roster=roster)
        w[d]={}
        for arm in ("direct","shared"):
            rows=deepcopy(plans)
            if not switch and (t=="same_wrong" or (t=="different" and arm=="shared")):
                rows[1]["plan"]={"status":"unsupported"}
            calls=[]
            for j,row in enumerate(rows):
                args=deepcopy([src[j]["input"][k] for k in ("intent","capabilities","state","permission")])
                calls.append(dict(device=d,id=str(j),position=j,source_sha256=h,loaded=z[arm+"_source"],function="plan",args=args,raw=deepcopy(row["plan"])))
            if not switch and arm=="shared" and t=="reorder":rows.reverse()
            w[d][arm]=dict(calls=calls,export_sha256=put(d+"."+arm+".json",rows))
    calls=w["printer"]["shared"]["calls"]
    c=calls[0]
    if t=="swap_core":c["loaded"]=D("substitution")
    if t=="manifest_core":m["framework"]="sha256:"+D("substitution")
    if t=="pin_core":z["shared_source"]=D("substitution")
    if t=="hidden":
        obj=c["args"][2]["targets"][0]["values"]["f"]
        obj["rows"].pop(1)
        obj["count"]=2
    if t=="direct_filter":w["printer"]["direct"]["calls"][0]["args"][2]["targets"]=[]
    if t=="repair":c["raw"]["ids"].reverse()
    if t=="repair_reason":calls[1]["raw"]={"status":"unsupported"}
    if t=="extra":calls.append(deepcopy(c))
    if t=="missing":calls.pop()
    if t=="duplicate":calls[1]=deepcopy(c)
    if t=="stale":c["source_sha256"]=m["switch"]["source_sha256"]
    if t=="position":c["position"]=False
    if t=="wrong_arm":w["printer"]["direct"]["calls"]=calls
    if t=="bypass":c["function"]="other"
    if t=="run":w["run"]="stale"
    if t=="inflation":p["switch"][2].update(group="other",original=True)
    if t=="no_denied":m["printer"]["roster"][1]["expected_sha256"]=D(dict(status="clarify"))
    if t=="verifier":z["verifier"]=D("altered")
    p["manifest"]=put("manifest.json",m)
    w["provenance"]=put("provenance.json",p)
    wh=put("witness.json",w)
    if t=="tamper":(root/"witness.json").write_bytes(b"{}")
    if t=="missing_export":(root/"printer.direct.json").unlink()
    return [p["manifest"],w["provenance"],wh]
cases="positive same_wrong different swap_core manifest_core pin_core hidden direct_filter repair repair_reason extra missing duplicate stale position wrong_arm bypass run inflation no_denied verifier tamper missing_export no_foreign sorted reorder missing_pin malformed_pin wrong_pin".split()
results={}
for t in cases:
    with tempfile.TemporaryDirectory() as tmp:
        cmd=[sys.executable,"-I","-S","-B",str(V),tmp,*build(Path(tmp),t)]
        if t!="missing_pin":cmd.append({"malformed_pin":"x","wrong_pin":D("other")}.get(t,REG))
        r=subprocess.run(cmd,capture_output=True,cwd=tmp,timeout=5)
        o=json.loads(r.stdout)
        code=0 if t=="positive" else 1 if t in ("same_wrong","different") else 2
        if r.returncode!=code or o["full"]!=(code==0) or r.stderr:raise RuntimeError(t)
        if code<2 and (o["scheduled"]!=6 or o["exact"]!=6-code or o["printer"]["both_wrong"]!=int(t=="same_wrong") or sum(o[d]["originals"] for d in ("switch","printer"))!=4):raise RuntimeError(t)
        results[t]=code
print(json.dumps(dict(checks=len(cases),exits=results),sort_keys=True))
