"""Offline Mini v12 seed-1 receipt check. No inference or scorer invocation."""
import argparse,hashlib,json,re,sys,zipfile,io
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
MODELS={"500K":"58f0cad544c60e7fa9a28e21b2c99ff2e7775af78bb515cfefae87206e29204f","5M":PUBLIC.pop("model.zip")}
PUBLIC.update({"suite.py":"6e600286936ab4f749f0f4348f59bc956640f3944b06c7476c49becfa3dd96f6","run.py":"2ca5f4b968fe5a54be602b3b126fef998b8065cd72ddb1abdb8ba4864151a662"})
SKILLS=set("cancellation clarification paths permission protection waypoint".split())
def regular(f):return f.is_file() and not f.is_symlink() and not f.is_junction()
def layout(root,selector,pins):
    key="12-"+selector
    members={}
    for name in ("model.zip","runner.zip"):
        f=root/name
        check(regular(f),"archive")
        b=f.read_bytes()
        check(sha(b)==pins[name],"archive pin")
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            for info in z.infolist():
                n=info.filename
                check(n not in members and info.file_size<=32000000,"archive member")
                members[n]=z.read(info)
    folder=root/"runner"
    check(folder.is_dir() and not folder.is_symlink() and not folder.is_junction(),"runner")
    files=set()
    for f in folder.rglob("*"):
        n=f.relative_to(folder).as_posix()
        if f.is_dir():
            check(n==key and not f.is_symlink() and not f.is_junction(),"extra directory")
        else:
            check(regular(f) and n in members and members[n]==f.read_bytes(),"extracted tree")
            files.add(n)
    check(files==set(members),"incomplete extraction")
    idx=parse(members["mini-index.json"])
    check(idx["runtime"] and all(sha(members[n])==h for n,h in idx["runtime"].items()),"runtime")
    check(idx["current"][selector]==key,"selector")
    raw=members[key+"/model.json"]
    cfg=parse(raw)
    check(idx["models"][key]==sha(raw) and cfg["key"]==key,"model identity")
    check(sha(members[key+"/base.safetensors"])==cfg["base"],"base")
    keys(cfg["skills"],SKILLS)
    weights={}
    for skill in sorted(SKILLS):
        weights[skill]=sha(members[key+"/"+skill+".safetensors"])
        check(weights[skill]==cfg["skills"][skill]["sha256"],"adapter")
    return dict(selector=selector,key=key,engine=sha(members["engine.py"]),model=sha(raw),base=cfg["base"],adapters=weights)
def verify(root,pre,seal,capture,selector,pins):
    def read(name):
        check(regular(root/name),"file")
        return (root/name).read_bytes()
    def committed(name,h,fields):
        raw=read(name)
        check(sha(raw)==h,"commitment mismatch")
        obj=parse(raw)
        keys(obj,fields)
        return obj
    manifest=committed("before.json",pre,["run","selector",*pins])
    check(type(manifest["run"])==str and re.fullmatch("[a-zA-Z0-9_-]{16,128}",manifest["run"]),"run")
    check(manifest["selector"]==selector,"requested selector")
    for f,h in pins.items():
        b=read(f)
        check(b and sha(b)==manifest[f] and manifest[f]==h,"source pin")
        if f=="requests.jsonl":requests=b
    identity=layout(root,selector,pins)
    pred=committed("seal.json",seal,["before","predictions","observed"])
    check(pred["observed"]=={k:identity[k] for k in ("selector","key","engine","model","base")},"observed build")
    answers=read("predictions.jsonl")
    check(pred["before"]==pre and pred["predictions"]==sha(answers),"prediction binding")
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
    return dict(status="receipt-consistent",selector=selector,base=identity["base"],correct=n,requests=512,both=p,pairs=256)
if __name__=="__main__":
    a=argparse.ArgumentParser(allow_abbrev=False)
    a.add_argument("directory",type=Path)
    a.add_argument("selector",choices=MODELS)
    a.add_argument("commitments",nargs="*")
    a.add_argument("--layout-only",action="store_true")
    x=a.parse_args()
    pins=dict(PUBLIC,**{"model.zip":MODELS[x.selector]})
    try:
        if x.layout_only:
            check(not x.commitments,"unexpected pins")
            result=dict(status="layout-only",**layout(x.directory,x.selector,pins))
        else:
            check(len(x.commitments)==3,"missing commitments")
            result=verify(x.directory,*x.commitments,x.selector,pins)
        print(json.dumps(result,sort_keys=True))
    except Exception:
        print("REJECT: missing, inconsistent or altered evidence",file=sys.stderr)
        sys.exit(2)
