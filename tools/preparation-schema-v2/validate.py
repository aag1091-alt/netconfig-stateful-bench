"""Evaluation only. No producer imports."""
import json,sys,hashlib,re
from pathlib import Path
def check(v):
    if not v:raise ValueError("evidence")
def wire(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def eq(a,b):return wire(a)==wire(b)
def shape(a,fields):return type(a)==dict and set(a)==set(fields.split())
def token(a):return type(a)==str and re.fullmatch("[!-~]+",a)!=None
def gen(a):return type(a)==int and a>=0
def limits(x,depth=0):
    if type(x)==int:check(-(2**63)<=x<2**63)
    if type(x)==str:x.encode("utf8")
    if type(x) in (list,dict):
        check(depth<32 and len(x)<=4096)
        if type(x)==dict:
            for k in x:k.encode("utf8")
            x=x.values()
        for v in x:limits(v,depth+1)
def unique(p):
    d=dict(p)
    check(len(p)==len(d))
    return d
def bad(_):raise ValueError("number")
def read(path,h=None):
    with path.open("rb") as f:b=f.read(1048577)
    check(len(b)<=1048576 and (h is None or hashlib.sha256(b).hexdigest()==h))
    obj=json.loads(b.decode("utf8"),object_pairs_hook=unique,parse_float=bad,parse_constant=bad)
    limits(obj)
    return obj
SET="identity capability op type unit min max step"
READ="identity capability op type scope"
def grid(r):
    return (shape(r,SET) and r["type"]=="int" and token(r["unit"]) and
            all(type(r[k])==int for k in ("min","max","step")) and r["min"]<=r["max"] and r["step"]>0)
def personal(r):return shape(r,READ) and r["type"]=="ordered_ids" and r["scope"]=="mine"
def judge(x,got):
    i,c,s,p=(x[k] for k in ("intent","capabilities","state","permission"))
    def match(status,**extra):return eq(got,dict(status=status,**extra))
    deny=lambda:match("denied")
    broken=lambda:match("unverified")
    unknown=lambda:match("unsupported")
    ask=lambda:match("clarify")
    op=i.get("op")
    if op not in ("set","read"):return unknown()
    fields=set(("op target capability "+("unit value" if op=="set" else "scope")).split())
    if set(i)-fields:return unknown()
    if fields-set(i) or not token(i["target"]) or not token(i["capability"]):return ask()
    if op=="set" and (not token(i["unit"]) or type(i["value"])!=int):return unknown()
    if op=="read" and i["scope"]!="mine":return unknown()
    if not shape(p,"actor session revision authority identity op capability allowed") or p["allowed"] is not True:return deny()
    if not shape(s,"actor session revision authority complete targets") or s["complete"] is not True:return broken()
    if not all(token(s[k]) for k in ("actor","session")) or not all(gen(s[k]) for k in ("revision","authority")):return broken()
    f=i["capability"]
    bind={k:s[k] for k in ("actor","session","revision","authority")}
    if any(not eq(p[k],v) for k,v in bind.items()) or p["op"]!=op or p["capability"]!=f:return deny()
    if type(s["targets"])!=list:return broken()
    ids=set()
    selected=[]
    for t in s["targets"]:
        if not shape(t,"identity target values") or not token(t["target"]) or not token(t["identity"]) or type(t["values"])!=dict or t["identity"] in ids:return broken()
        if not all(token(k) for k in t["values"]):return broken()
        ids.add(t["identity"])
        if t["target"]==i["target"]:selected.append(t)
    if not selected:return unknown()
    if len(selected)>1:return ask()
    t=selected[0]
    bind["identity"]=t["identity"]
    if p["identity"]!=t["identity"]:return deny()
    if not shape(c,"revision items") or not eq(c["revision"],s["revision"]) or type(c["items"])!=list:return broken()
    rules={}
    for r in c["items"]:
        if type(r)!=dict or not token(r.get("identity")) or not token(r.get("capability")):return broken()
        key=r["identity"],r["capability"]
        if key in rules:return broken()
        rules[key]=r
    r=rules.pop((t["identity"],f),None)
    for other in rules.values():
        check((other.get("op")=="set" and grid(other)) or (other.get("op")=="read" and personal(other)))
    if r is None or r.get("op")!=op:return unknown()
    if f not in t["values"]:return broken()
    old=t["values"][f]
    if op=="set":
        if not grid(r):return broken()
        def on(v):return type(v)==int and r["min"]<=v<=r["max"] and (v-r["min"])%r["step"]==0
        if not on(old):return broken()
        new=i["value"]
        if i["unit"]!=r["unit"] or not on(new):return unknown()
        if new==old:return match("keep",changes=[])
        return match("edit",binding=bind,changes=[dict(target=i["target"],capability=f,unit=i["unit"],old=old,new=new)])
    if not shape(r,READ):return broken()
    if not personal(r):return unknown()
    if not shape(old,"count rows") or not gen(old["count"]) or type(old["rows"])!=list or len(old["rows"])!=old["count"]:return broken()
    seen=set()
    own=[]
    for row in old["rows"]:
        if not shape(row,"id owner") or not token(row["id"]) or row["id"] in seen:return broken()
        seen.add(row["id"])
        if row["owner"] is not None and not token(row["owner"]):return broken()
        if row["owner"]==s["actor"]:own.append(row["id"])
    return match("answer",revision=s["revision"],ids=own)
def primary(x):
    i,c,s,p=(x[k] for k in ("intent","capabilities","state","permission"))
    op=i.get("op")
    check(op in ("set","read"))
    check(shape(i,"op target capability "+("unit value" if op=="set" else "scope")))
    check(token(i["target"]) and token(i["capability"]))
    check((token(i["unit"]) and type(i["value"])==int) if op=="set" else i["scope"]=="mine")
    check(shape(p,"actor session revision authority identity op capability allowed"))
    check(all(token(p[k]) for k in ("actor","session","identity","capability")))
    check(p["op"] in ("set","read") and type(p["allowed"])==bool)
    check(shape(s,"actor session revision authority complete targets") and s["complete"] is True)
    check(token(s["actor"]) and token(s["session"]) and type(s["targets"])==list)
    check(all(gen(a[k]) for a in (s,p) for k in ("authority","revision")))
    seen=set()
    matches=[]
    for t in s["targets"]:
        check(shape(t,"identity target values") and token(t["identity"]) and token(t["target"]) and type(t["values"])==dict)
        check(t["identity"] not in seen)
        seen.add(t["identity"])
        if t["target"]==i["target"]:matches.append(t)
    check(shape(c,"revision items") and eq(c["revision"],s["revision"]) and type(c["items"])==list)
    rules={}
    for r in c["items"]:
        check(type(r)==dict and token(r.get("identity")) and token(r.get("capability")))
        key=r["identity"],r["capability"]
        check(key not in rules and ((r.get("op")=="set" and grid(r)) or (r.get("op")=="read" and personal(r))))
        rules[key]=r
    if len(matches)!=1:return
    t=matches[0]
    f=i["capability"]
    r=rules.get((t["identity"],f))
    if not r or r["op"]!=op:return
    check(f in t["values"])
    v=t["values"][f]
    if op=="set":
        check(type(v)==int and r["min"]<=v<=r["max"] and (v-r["min"])%r["step"]==0)
    else:
        check(shape(v,"count rows") and gen(v["count"]) and type(v["rows"])==list and len(v["rows"])==v["count"])
        ids=set()
        for row in v["rows"]:
            check(shape(row,"id owner") and token(row["id"]) and row["id"] not in ids)
            check(row["owner"] is None or token(row["owner"]))
            ids.add(row["id"])
def validate(root,a,b):
    lane=read(root/"lane.json",a)
    check(shape(lane,"lane facts_sha256") and lane["lane"] in ("diagnostic","primary-candidate"))
    check(type(lane["facts_sha256"])==str and re.fullmatch("[0-9a-f]{64}",lane["facts_sha256"]))
    facts=read(root/"facts.json",lane["facts_sha256"])
    row=read(root/"row.json",b)
    check(shape(facts,"device id capabilities state permission") and shape(row,"device id input"))
    check(facts["device"] in ("switch","printer") and token(facts["id"]))
    x=row["input"]
    check(shape(x,"intent capabilities state permission") and all(type(v)==dict for v in x.values()))
    check(eq(facts,dict(device=row["device"],id=row["id"],state=x["state"],capabilities=x["capabilities"],permission=x["permission"])))
    op=x["intent"].get("op")
    check(op not in ("set","read") or op==("set" if row["device"]=="switch" else "read"))
    targets=x["state"].get("targets")
    if type(targets)==list:
        for t in targets:
            if type(t)==dict and type(t.get("values"))==dict:check(all(token(k) for k in t["values"]))
    if lane["lane"]=="primary-candidate":primary(x)
    return lane["lane"],judge(x,read(root/"return.json"))
if __name__=="__main__":
    try:
        _,folder,a,b=sys.argv
        lane,ok=validate(Path(folder),a,b)
    except (OSError,ValueError,RecursionError,OverflowError,TypeError,KeyError):
        print("withheld")
        sys.exit(2)
    print(lane,"match" if ok else "mismatch","noncredit")
    sys.exit(0 if ok else 1)
