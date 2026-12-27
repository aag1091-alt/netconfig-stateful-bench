import hashlib,json,sys
from pathlib import Path

REV="2b96e3e381cba1761f75daf849605083c4e8ba59"
DEV=("switch","printer")
def require(ok):
    if not ok: raise ValueError("invalid evidence")
def sha(b): return hashlib.sha256(b).hexdigest()
def wire(v): return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(v): return sha(wire(v))
def reject(_): raise ValueError("unsupported number")
def unique(items):
    d=dict(items)
    require(len(d)==len(items))
    return d
def parse(b):
    return json.loads(b.decode("utf8"),object_pairs_hook=unique,parse_constant=reject,parse_float=reject)
def shape(v,keys): require(type(v)==dict and set(v)==set(keys.split()))
def pin(v): require(type(v)==str and len(v)==64 and all(c in "0123456789abcdef" for c in v))
def audit(raw,trust,root):
    require(sha(raw)==trust)
    m=parse(raw)
    shape(m,"version framework switch printer")
    require(m["version"]=="prep/1" and m["framework"]==REV)
    out={"full":True,"scheduled":0,"exact":0}
    for d in DEV:
        spec=m[d]
        shape(spec,"source_sha256 count roster")
        pin(spec["source_sha256"])
        n=spec["count"]
        roster=spec["roster"]
        require(type(n)==int and n>0 and type(roster)==list and len(roster)==n)
        ids=set()
        for r in roster:
            shape(r,"id input_sha256 expected_sha256")
            require(type(r["id"])==str and r["id"].strip() and r["id"] not in ids)
            ids.add(r["id"])
            pin(r["input_sha256"])
            pin(r["expected_sha256"])
        report=out[d]={"scheduled":n,"direct_expected":0,"shared_expected":0,"agree":0,"exact":0}
        valid={}
        for arm in ("source","direct","shared"):
            stat=report[arm]={"received":None,"status":"invalid"}
            try:
                data=(root/f"{d}.{arm}.json").read_bytes()
                rows=parse(data)
                require(type(rows)==list)
                stat["received"]=len(rows)
                require(len(rows)==n)
                source=arm=="source"
                if source: require(sha(data)==spec["source_sha256"])
                for row,r in zip(rows,roster):
                    shape(row,"device id input" if source else "device id input_sha256 plan")
                    require(row["device"]==d and row["id"]==r["id"])
                    obj=row["input" if source else "plan"]
                    require(type(obj)==dict and obj)
                    require((digest(obj) if source else row["input_sha256"])==r["input_sha256"])
                stat["status"]="valid"
                valid[arm]=rows
            except FileNotFoundError: stat["status"]="missing"
            except (OSError,ValueError,RecursionError): pass
        if "source" in valid:
            for i,r in enumerate(roster):
                plans={}
                for arm in ("direct","shared"):
                    if arm in valid:
                        plans[arm]=wire(valid[arm][i]["plan"])
                        report[arm+"_expected"]+=sha(plans[arm])==r["expected_sha256"]
                if len(plans)==2 and plans["direct"]==plans["shared"]:
                    report["agree"]+=1
                    report["exact"]+=sha(plans["direct"])==r["expected_sha256"]
        out["scheduled"]+=n
        out["exact"]+=report["exact"]
        out["full"] &= report["exact"]==n
    return out

if __name__=="__main__":
    try:
        _,manifest,trust,folder=sys.argv
        result=audit(Path(manifest).read_bytes(),trust,Path(folder))
    except (OSError,ValueError,RecursionError):
        print('{"full":false,"error":"manifest, invocation or pin unavailable or invalid"}')
        sys.exit(2)
    print(json.dumps(result,sort_keys=True))
    sys.exit(0 if result["full"] else 1)
