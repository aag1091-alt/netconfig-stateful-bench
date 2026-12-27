"""Prospective prep/2 evidence verifier. Does not load producers."""
import sys,json,hashlib
from pathlib import Path
CORE="2fc568aa19e819f783508049248d51fc16926b7e1ff16d040ee5f82347e8279b"
DEV=("switch","printer")
ARMS=("direct","shared")
def need(v,msg="invalid"):
    if not v:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(v):return sha(wire(v))
def reject(_):raise ValueError("number")
def unique(items):
    d=dict(items)
    need(len(d)==len(items),"duplicate")
    return d
def parse(b):return json.loads(b.decode("utf8"),object_pairs_hook=unique,parse_constant=reject,parse_float=reject)
def shape(v,n):need(type(v)==dict and set(v)==set(n.split()),"shape")
def token(v):need(type(v)==str and v.strip(),"token")
def pin(v):need(type(v)==str and len(v)==64 and all(c in "0123456789abcdef" for c in v),"pin")
def array(v,n):need(type(v)==list and len(v)==n,"cardinality")
def solution(d,x,h):
    # Only witness coverage anchors. Expected hashes remain independently supplied.
    i,c,s,g=[x[k] for k in ("intent","capabilities","state","permission")]
    if h==digest({"status":"denied"}):return "denied"
    try:
        if g["allowed"] is not True or s["complete"] is not True:return None
        t,=[r for r in s["targets"] if r["target"]==i["target"]]
        f=i["capability"]
        rule,=[r for r in c["items"] if r["identity"]==t["identity"] and r["capability"]==f]
        b={k:s[k] for k in ("actor","session","revision","authority")}
        b["identity"]=t["identity"]
        if wire(g)!=wire(dict(b,op=i["op"],capability=f,allowed=True)) or rule["op"]!=i["op"] or wire(c["revision"])!=wire(s["revision"]):return None
        old=t["values"][f]
        if d=="switch":
            new=i["value"]
            lo,hi,step=rule["min"],rule["max"],rule["step"]
            if rule["type"]!="int" or i["unit"]!=rule["unit"] or old==new or not all(type(v)==int for v in (lo,hi,step,old,new)) or step<=0 or not all(lo<=v<=hi and (v-lo)%step==0 for v in (old,new)):return None
            a=dict(status="edit",binding=b,changes=[dict(target=t["target"],capability=f,unit=i["unit"],old=old,new=new)])
        else:
            rows=old["rows"]
            if rule["type"]!="ordered_ids" or rule["scope"]!="mine" or i["scope"]!="mine" or type(old["count"])!=int or old["count"]!=len(rows):return None
            for r in rows:
                shape(r,"id owner")
                token(r["id"])
                if r["owner"] is not None:token(r["owner"])
            ids=[r["id"] for r in rows if r["owner"]==s["actor"]]
            if len({r["id"] for r in rows})!=len(rows) or not any(r["owner"] not in (None,s["actor"]) for r in rows) or len(ids)<2 or ids==sorted(ids):return None
            a=dict(status="answer",revision=s["revision"],ids=ids)
        return "permitted" if digest(a)==h else None
    except (KeyError,TypeError,ValueError):return None

def audit(root,manifest,provenance,trace,registration):
    pin(registration)
    def load(name,h):
        b=(root/name).read_bytes()
        need(sha(b)==h,"commitment")
        return parse(b)
    m=load("manifest.json",manifest)
    shape(m,"version framework switch printer")
    need(m["version"]=="prep/2" and m["framework"]=="sha256:"+CORE,"framework")
    p=load("provenance.json",provenance)
    shape(p,"registration manifest run pins switch printer")
    need(p["registration"]==registration and p["manifest"]==manifest,"lineage")
    token(p["run"])
    z=p["pins"]
    shape(z,"verifier environment policy input_schema return_schema direct_identity shared_identity direct_source shared_source adapter collector")
    for h in z.values():pin(h)
    need(z["verifier"]==sha(Path(__file__).read_bytes()) and z["shared_source"]==CORE and z["direct_source"]!=CORE and z["direct_identity"]!=z["shared_identity"],"producer")
    w=load("witness.json",trace)
    shape(w,"provenance run switch printer")
    need(w["provenance"]==provenance and p["run"]==w["run"],"session")
    out=dict(full=True,scheduled=0,exact=0)
    for d in DEV:
        spec=m[d]
        shape(spec,"count roster source_sha256")
        n=spec["count"]
        need(type(n)==int and n>=2,"count")
        roster=spec["roster"]
        src=load(d+".source.json",spec["source_sha256"])
        groups=p[d]
        block=w[d]
        shape(block,"direct shared")
        streams={}
        for arm in ARMS:
            part=block[arm]
            shape(part,"export_sha256 calls")
            streams[arm]=load(d+"."+arm+".json",part["export_sha256"])
            array(streams[arm],n)
            array(part["calls"],n)
        for v in (src,roster,groups):array(v,n)
        ids=set()
        originals={}
        allgroups=set()
        seen=set()
        coverage=set()
        report=out[d]=dict(scheduled=n,agree=0,both_wrong=0,exact=0,direct_expected=0,shared_expected=0)
        for j,(row,r,group) in enumerate(zip(src,roster,groups)):
            shape(row,"device id input")
            shape(r,"id input_sha256 expected_sha256")
            shape(group,"id group original")
            k=r["id"]
            token(k)
            token(group["group"])
            need(k not in ids and row["device"]==d and row["id"]==group["id"]==k,"identity")
            ids.add(k)
            x=row["input"]
            shape(x,"intent capabilities state permission")
            need(all(type(a)==dict for a in x.values()) and x["intent"]["op"]==("set" if d=="switch" else "read"),"operation")
            need(digest(x)==r["input_sha256"],"source")
            h=r["expected_sha256"]
            pin(h)
            need(type(group["original"])==bool)
            g=group["group"]
            allgroups.add(g)
            if group["original"]:
                need(g not in originals and digest(x) not in seen,"original")
                originals[g]=k
                seen.add(digest(x))
                coverage.add(solution(d,x,h))
            exports=[]
            for arm in ARMS:
                e=streams[arm][j]
                shape(e,"device id input_sha256 plan")
                need(e["device"]==d and e["id"]==k and e["input_sha256"]==digest(x) and type(e["plan"])==dict and e["plan"],"export")
                call=block[arm]["calls"][j]
                shape(call,"device position id source_sha256 loaded function args raw")
                need(call["device"]==d and type(call["position"])==int and call["position"]==j and call["id"]==k and call["source_sha256"]==spec["source_sha256"],"association")
                need(call["loaded"]==z[arm+"_source"] and call["function"]=="plan","loaded")
                need(wire(call["args"])==wire([x[a] for a in ("intent","capabilities","state","permission")]),"entry")
                need(wire(call["raw"])==wire(e["plan"]),"return")
                report[arm+"_expected"]+=digest(e["plan"])==h
                exports.append(wire(e["plan"]))
            if exports[0]==exports[1]:
                report["agree"]+=1
                report["exact" if sha(exports[0])==h else "both_wrong"]+=1
        need(set(originals)==allgroups and {"permitted","denied"}<=coverage,"coverage")
        report["originals"]=len(originals)
        out["scheduled"]+=n
        out["exact"]+=report["exact"]
        out["full"] &= report["exact"]==n
    return out
if __name__=="__main__":
    try:
        _,folder,m,p,w,registration=sys.argv
        result=audit(Path(folder),m,p,w,registration)
    except (ValueError,KeyError,TypeError,OSError,RecursionError,OverflowError):
        print('{"full":false,"status":"withheld"}')
        sys.exit(2)
    print(json.dumps(result,sort_keys=True))
    sys.exit(0 if result["full"] else 1)
