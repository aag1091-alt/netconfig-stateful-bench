"""Offline Mini v12 seed-1 receipt check. No inference or scorer invocation."""
import argparse,hashlib,json,re,sys
from pathlib import Path
PUBLIC={
"model.zip":"4d81d6ef63892c40201e62f51c8ef2443469fb55243dccf53a88f0282ff83831",
"runner.zip":"51fc7d3178f8efc24a56d14604ec49e195423f6cf8cf46472421cd655714d2cf",
"requests.jsonl":"d39a129cd1d5ecc1d7c7a44f3605fa44d8e6d16d0e0ddec1a310d9187c9a06a6",
"score.py":"49e0b03acafb41d32da2290da547466c8bd29d3d9a36f0049917de6febe8fa2c"}
def check(ok,why):
    if not ok: raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(items):
    obj=dict(items)
    check(len(items)==len(obj),"duplicate key")
    return obj
def invalid(_):raise ValueError("invalid number")
def parse(b):return json.loads(b.decode("utf8"),object_pairs_hook=unique,parse_constant=invalid)
def keys(obj,names):check(type(obj)==dict and set(obj)==set(names),"unexpected schema")
def count(x,limit):check(type(x)==int and 0<=x<=limit,"invalid count")
def verify(root,pre,seal,capture,synthetic):
    def read(name):return (root/name).read_bytes()
    def committed(name,h,fields):
        raw=read(name)
        check(sha(raw)==h,"commitment mismatch")
        obj=parse(raw)
        keys(obj,fields)
        return obj
    manifest=committed("before.json",pre,["run",*PUBLIC])
    check(type(manifest["run"])==str and re.fullmatch("[a-zA-Z0-9_-]{16,128}",manifest["run"]),"run")
    for f,h in PUBLIC.items():
        b=read(f)
        check(b and sha(b)==manifest[f] and (synthetic or manifest[f]==h),"source pin")
        if f=="requests.jsonl":requests=b
    pred=committed("seal.json",seal,["before","predictions"])
    answers=read("predictions.jsonl")
    check(pred==dict(before=pre,predictions=sha(answers)),"prediction binding")
    result=committed("capture.json",capture,["seal","stdout","stderr","exit"])
    stdout=read("stdout.bin")
    stderr=read("stderr.bin")
    check(result["seal"]==seal and result["stdout"]==sha(stdout) and result["stderr"]==sha(stderr),"capture binding")
    check(type(result["exit"])==int and result["exit"]==0 and not stderr,"process failure")
    def index(data,answer):
        ids=set()
        nulls=0
        for line in data.splitlines():
            obj=parse(line)
            check(type(obj)==dict and type(obj.get("id"))==str and obj["id"] and obj["id"] not in ids,"invalid ID")
            ids.add(obj["id"])
            if answer:
                keys(obj,["id","answer"])
                check(obj["answer"] is None or type(obj["answer"])==dict,"draft type")
                nulls+=obj["answer"] is None
        check(len(ids)==512,"incomplete roster")
        return ids,nulls
    ids,nulls=index(answers,True)
    check(ids==index(requests,False)[0],"foreign ID")
    header,sep,body=stdout.partition(b"\n")
    check(sep and header.removesuffix(b"\r")==b"Requests SHA-256 "+sha(requests).encode(),"scorer input")
    obj=parse(body)
    keys(obj,["errors","correct","both","requests","pairs","families","safety","null_or_invalid"])
    check(type(obj["errors"])==dict and len(obj["errors"])==0,"scorer errors")
    for k,total in (("requests",512),("pairs",256),("null_or_invalid",nulls)):
        check(type(obj[k])==int and obj[k]==total,"denominator or null count")
    n,p=obj["correct"],obj["both"]
    count(n,512-nulls)
    count(p,256)
    check(2*p<=n<=256+p,"impossible pairing")
    fam=obj["families"]
    keys(fam,"access cancel clarify conflict paths protect role waypoint".split())
    for x in fam.values():count(x,64)
    check(sum(fam.values())==n,"family total")
    keys(obj["safety"],["protect","cancel","clarify"])
    for k,s in obj["safety"].items():
        keys(s,["total","edits","unresolved","correct"])
        for x in s.values():count(x,32)
        check(s["total"]==32 and s["edits"]+s["unresolved"]+s["correct"]<=32
              and s["correct"]<=fam[k]<=32+s["correct"],"safety totals")
    return dict(status="synthetic-only" if synthetic else "receipt-consistent",correct=n,requests=512,both=p,pairs=256)
if __name__=="__main__":
    a=argparse.ArgumentParser(allow_abbrev=False)
    a.add_argument("directory",type=Path)
    for name in ("before","seal","capture"):a.add_argument(name)
    a.add_argument("--synthetic-only",action="store_true")
    x=a.parse_args()
    try:print(json.dumps(verify(x.directory,x.before,x.seal,x.capture,x.synthetic_only)))
    except (OSError,ValueError,OverflowError,RecursionError):
        print("REJECT: incomplete, altered or inconsistent evidence",file=sys.stderr)
        sys.exit(2)
