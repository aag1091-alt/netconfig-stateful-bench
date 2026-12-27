"""Only abstract invented input and return controls."""
from pathlib import Path
import tempfile,json,hashlib,subprocess,sys
from copy import deepcopy
def make(pr):
    op="read" if pr else "set"
    i=dict(op=op,target="x",capability="f")
    r=dict(op=op,identity="a",capability="f")
    ctx=dict(actor="u",session="s",revision=1,authority=4)
    if pr:
        i.update(scope="mine")
        r.update(type="ordered_ids",scope="mine")
        v=dict(count=4,rows=[dict(id=k,owner=o) for k,o in zip("zqca",["u","v",None,"u"])])
        ret=dict(status="answer",revision=1,ids=["z","a"])
    else:
        i.update(unit="u",value=7)
        r.update(type="int",unit="u",min=1,max=8,step=3)
        v=4
        ret=dict(status="edit",binding=dict(ctx,identity="a"),changes=[dict(target="x",capability="f",unit="u",old=4,new=7)])
    state=dict(ctx,complete=True,targets=[dict(target="x",identity="a",values=dict(f=v))])
    grant=dict(ctx,identity="a",op=op,capability="f",allowed=True)
    return dict(device="printer" if pr else "switch",id="mock",input=dict(state=state,permission=grant,capabilities=dict(revision=1,items=[r]),intent=i)),ret
# The notation below edits only disposable controls, never a real submission.
tests=[]
def add(name,expect,mut="",pr=False,after="",raw=False):
    row,ret=make(pr)
    x=row["input"]
    s,p,c,i=x["state"],x["permission"],x["capabilities"],x["intent"]
    t,r=s["targets"][0],c["items"][0]
    v=t["values"]["f"]
    # Resolve predefined fixture variants, no evaluation of external input.
    if mut:mut(i,s,p,c,t,r,v,ret)
    if type(expect)==str:ret=dict(status=expect)
    facts=deepcopy(dict(device=row["device"],id=row["id"],state=s,capabilities=c,permission=p))
    if after:after(x)
    def enc(obj):return json.dumps(obj).encode()
    a,b,d=map(enc,(facts,row,ret))
    if raw:d=raw
    tests.append((name,0 if type(expect)==str else expect,a,b,d))
add("edit",0)
add("keep",0,lambda i,s,p,c,t,r,v,o:(i.update(value=4),o.clear(),o.update(status="keep",changes=[])))
add("negative min",0,lambda i,s,p,c,t,r,v,o:r.update(min=-2))
add("exact off grid","unsupported",lambda i,*_:i.update(value=8))
add("lower","unsupported",lambda i,*_:i.update(value=-2))
add("unit","unsupported",lambda i,*_:i.update(unit="U"))
add("old before requested","unverified",lambda i,s,p,c,t,*_:(i.update(value=8),t["values"].update(f=3)))
add("step","unverified",lambda i,s,p,c,t,r,*_:r.update(step=0))
add("bounds","unverified",lambda i,s,p,c,t,r,*_:r.update(min=10))
add("boolean current","unverified",lambda i,s,p,c,t,*_:t["values"].update(f=True))
add("boolean request","unsupported",lambda i,*_:i.update(value=True))
add("mixed",0,pr=True)
add("empty",0,lambda i,s,p,c,t,r,v,o:([a.update(owner="v") for a in v["rows"]],o.update(ids=[])),True)
add("unauthorized empty",1,lambda i,s,p,c,t,r,v,o:(p.update(allowed=False),o.update(ids=[])),True)
add("denial","denied",lambda i,s,p,*_:p.update(allowed=False),True)
add("order",1,lambda i,s,p,c,t,r,v,o:o["ids"].reverse(),True)
add("leak",1,lambda i,s,p,c,t,r,v,o:o["ids"].append("q"),True)
add("foreign owner","unverified",lambda i,s,p,c,t,r,v,o:v["rows"][1].update(owner=3),True)
add("no owner","unverified",lambda i,s,p,c,t,r,v,o:v["rows"][1].pop("owner"),True)
add("duplicate foreign","unverified",lambda i,s,p,c,t,r,v,o:v["rows"][1].update(id="a"),True)
add("count","unverified",lambda i,s,p,c,t,r,v,o:v.update(count=3),True)
add("type before count","unsupported",lambda i,s,p,c,t,r,v,o:(r.update(type="wrong"),v.update(count=3)),True)
add("missing rule scope","unverified",lambda i,s,p,c,t,r,*_:r.pop("scope"),True)
add("unknown before deny","unsupported",lambda i,s,p,*_:(i.update(op="other"),p.clear()))
add("extra before missing","unsupported",lambda i,*_:(i.pop("target"),i.update(extra=True)))
add("missing before deny","clarify",lambda i,s,p,*_:(i.pop("target"),p.clear()))
add("missing grant field","denied",lambda i,s,p,*_:p.pop("allowed"))
add("bool grant only","denied",lambda i,s,p,*_:p.update(allowed=1))
add("grant before state","denied",lambda i,s,p,*_:(p.clear(),s.clear()))
add("state before context","unverified",lambda i,s,p,*_:(s.update(complete=False),p.update(actor="v")))
add("context before roster","denied",lambda i,s,p,*_:(p.update(revision=True),s.update(targets=None)))
add("duplicate identity","unverified",lambda i,s,p,c,t,*_:s["targets"].append(t))
add("ambiguous before grant","clarify",lambda i,s,p,c,t,*_:(p.update(identity="b"),s["targets"].append(dict(t,identity="b"))))
add("missing target","unsupported",lambda i,s,*_:s.update(targets=[]))
add("wrong identity before rule","denied",lambda i,s,p,c,*_:(p.update(identity="b"),c.clear()))
add("duplicate rule","unverified",lambda i,s,p,c,t,r,*_:c["items"].append(r))
add("absent rule","unsupported",lambda i,s,p,c,*_:c.update(items=[]))
add("irrelevant rule",2,lambda i,s,p,c,*_:c["items"].append(dict(identity="b",capability="f")))
add("cross operation",2,lambda i,*_:i.update(op="read"))
add("missing permission",2,after=lambda x:x.pop("permission"))
add("missing intent",2,after=lambda x:x.pop("intent"))
add("bad envelope",2,after=lambda x:x.update(extra=True))
add("uncommitted grant",2,after=lambda x:x["permission"].update(actor="other"))
add("uncommitted foreign omission",2,pr=True,after=lambda x:x["state"]["targets"][0]["values"]["f"]["rows"].pop(1))
add("wrong binding",1,lambda i,s,p,c,t,r,v,o:o["binding"].update(revision=True))
add("missing binding",1,lambda i,s,p,c,t,r,v,o:o.pop("binding"))
add("duplicate binding",2,raw=b'{"status":"edit","binding":{},"binding":{}}')
add("wrong reason",1,lambda i,s,p,c,t,r,v,o:(p.clear(),o.clear(),o.update(status="unverified")))
add("float",2,lambda i,*_:i.update(value=7.0))
add("overflow",2,lambda i,*_:i.update(value=2**63))
add("too many rows",2,lambda i,s,*_:s.update(targets=[{}]*4097))
add("oversize",2,raw=b" "*1048577)
add("too deep",2,raw=b"["*33+b"]"*33)
add("missing op","unsupported",lambda i,*_:i.pop("op"))
add("missing before unit","clarify",lambda i,*_:(i.pop("target"),i.update(unit=None)))
add("missing selected set key","unverified",lambda i,s,p,c,t,r,*_:r.pop("type"))
add("bad values key before denial",2,lambda i,s,p,c,t,*_:(p.update(allowed=False),t["values"].update({"bad key":1})))
add("bad peer key",2,lambda i,s,*_:s["targets"].append(dict(identity="z",target="other",values={"":0})))
add("bad key before no match","unverified",lambda i,s,p,c,*_:(c["items"].append({}),c["items"].pop(0)))
add("absent label before grant identity","unsupported",lambda i,s,p,*_:(i.update(target="absent"),p.update(identity="b")))
add("duplicate identity before ambiguity","unverified",lambda i,s,p,c,t,*_:s["targets"].extend([dict(t,identity="b"),t]))
add("grant context before ambiguity","denied",lambda i,s,p,c,t,*_:(p.update(actor="other"),s["targets"].append(dict(t,identity="b"))))
add("grant fields before broken state","denied",lambda i,s,p,*_:(p.update(extra=True),s.clear()))
add("wrong scope before false","unsupported",lambda i,s,p,*_:(i.update(scope="all"),p.update(allowed=False)),True)
add("intent type before old","unsupported",lambda i,s,p,c,t,*_:(i.update(value=False),t["values"].update(f=False)))
add("malformed selected body","unverified",lambda i,s,p,c,t,r,*_:r.update(extra=0))
add("irrelevant body after false","denied",lambda i,s,p,c,*_:(c["items"].append(dict(identity="z",capability="f")),p.update(allowed=False)))
add("literal false shared","denied",lambda i,s,p,*_:p.update(allowed=False))
add("incomplete grant","denied",lambda i,s,p,*_:p.pop("identity"))
add("missing grant",2,after=lambda x:x.pop("permission"))
add("opaque peer",0,lambda i,s,*_:s["targets"].append(dict(identity="z",target="peer",values={"f":[None,{}]})))
both=len(tests)
for pr in (False,True):
    add("operation grant mismatch","denied",lambda i,s,p,*_:p.update(op="set" if pr else "read"),pr)
    add("capability grant mismatch","denied",lambda i,s,p,*_:p.update(capability="g"),pr)
    for gid in ("a","b"):
        def vary(i,s,p,c,t,r,v,o):
            p.update(identity=gid)
            peer=deepcopy(t)
            peer.update(identity="b",target="x" if ambiguous else "y")
            s["targets"].append(peer)
            c["items"].append(dict(r,identity="b"))
            i.update(target=label)
            if not pr and label=="y":
                o["binding"]["identity"]="b"
                o["changes"][0]["target"]="y"
        ambiguous=True
        label="x"
        add("same label","clarify",vary,pr)
        add("grant cannot resolve",1,vary,pr)
        add("false before ambiguity","denied",lambda *z:(vary(*z),z[2].update(allowed=False)),pr)
        ambiguous=False
        for label in ("x","y"):
            add("cross",0 if (label=="x")== (gid=="a") else "denied",vary,pr)
counts={}
for j,(name,code,a,b,d) in enumerate(tests):
    for lane in ("diagnostic","primary-candidate"):
        if lane=="primary-candidate" and j<both:
            if name in ("incomplete grant","missing grant","bad peer key","foreign owner","missing op","boolean current","bad values key before denial","grant fields before broken state","duplicate identity"):expected=2
            elif name in ("opaque peer","edit","mixed","literal false shared","ambiguous before grant","order","exact off grid","empty"):expected=code
            else:continue
        else:expected=code
        with tempfile.TemporaryDirectory() as folder:
            h=lambda data:hashlib.sha256(data).hexdigest()
            side=json.dumps(dict(lane=lane,facts_sha256=h(a))).encode()
            for f,data in zip(("facts","row","return","lane"),(a,b,d,side)):(Path(folder)/(f+".json")).write_bytes(data)
            for flip in ([False,True] if j==0 else [False]):
                if flip:(Path(folder)/"lane.json").write_bytes(side+b" ")
                e=2 if flip else expected
                z=subprocess.run([sys.executable,"-I","-S","-B",str(Path(__file__).with_name("validate.py").resolve()),folder,h(side),h(b)],cwd=folder,capture_output=True,timeout=10)
                msg=["match","mismatch","withheld"][e]
                text=msg if e==2 else lane+" "+msg+" noncredit"
                if z.returncode!=e or z.stderr or z.stdout.strip()!=text.encode():raise RuntimeError((name,lane,e,z.stdout))
                counts.setdefault(lane,[0,0,0])[e]+=1
print(json.dumps(dict(order=["match","mismatch","withheld"],lanes=counts,credited=0)))
