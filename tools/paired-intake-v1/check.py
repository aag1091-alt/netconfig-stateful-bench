"""Intake of two witnessed sealed first outputs. No inference."""
import hashlib,json,sys,re,subprocess,tempfile
from pathlib import Path
PUBLIC={'score.py': '49e0b03acafb41d32da2290da547466c8bd29d3d9a36f0049917de6febe8fa2c', 'suite.py': '6e600286936ab4f749f0f4348f59bc956640f3944b06c7476c49becfa3dd96f6', 'run.py': '2ca5f4b968fe5a54be602b3b126fef998b8065cd72ddb1abdb8ba4864151a662', 'mini-runner-v12.zip': '51fc7d3178f8efc24a56d14604ec49e195423f6cf8cf46472421cd655714d2cf'}
REQUESTS='d39a129cd1d5ecc1d7c7a44f3605fa44d8e6d16d0e0ddec1a310d9187c9a06a6'
SCORE="49e0b03acafb41d32da2290da547466c8bd29d3d9a36f0049917de6febe8fa2c"
ARMS=("left","right")
def need(v):
    if not v:raise ValueError("withhold")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(items):
    d=dict(items)
    need(len(items)==len(d))
    return d
def invalid(_):raise ValueError("nonfinite")
def loads(b):return json.loads(b.decode("utf8"),object_pairs_hook=unique,parse_constant=invalid)
def wire(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def shape(d,n):need(type(d)==dict and set(d)==set(n.split()))
def pin(h):need(type(h)==str and re.fullmatch("[a-f0-9]{64}",h))
def profile(folder,expected):
    pin(expected)
    b=(folder/"profile.json").read_bytes()
    need(sha(b)==expected)
    p=loads(b)
    shape(p,"base revision underlying_adapter config token_ids prompt label_order arms")
    need(type(p["base"]) is str and p["base"].strip() and p["underlying_adapter"] is None)
    need(type(p["revision"]) is str and re.fullmatch("[0-9a-f]{40}",p["revision"]))
    for k in ("config","token_ids","prompt","label_order"):pin(p[k])
    shape(p["arms"],"left right")
    for a in p["arms"].values():
        shape(a,"step archive adapter decision")
        need(type(a["step"]) is int and a["step"]>=0)
        for k in ("archive","adapter","decision"):pin(a[k])
    need(p["arms"]["left"]["adapter"]!=p["arms"]["right"]["adapter"])
    return dict(p,files=PUBLIC.copy(),requests=REQUESTS,commitment=expected)
def native(proc,request):
    need(type(proc.returncode)==int and proc.returncode==0 and not proc.stderr)
    head,_,body=proc.stdout.partition(b"\n")
    need(head.removesuffix(b"\r")==b"Requests SHA-256 "+request.encode())
    r=loads(body)
    need(r.pop("errors",None)=={} and r["requests"]==512 and r["pairs"]==256)
    return r
def intake(folder,pre,seals,p):
    def read(n,h):
        pin(h)
        b=(folder/n).read_bytes()
        need(sha(b)==h)
        return b
    before=loads(read("before.json",pre))
    shape(before,"session profile driver environment snapshot tokenizer scorer_host")
    need(before["profile"]==p["commitment"] and re.fullmatch("[A-Za-z0-9_-]{16,128}",before["session"]))
    for k in ("driver","environment","snapshot","tokenizer","scorer_host"):pin(before[k])
    need(before["scorer_host"]==sha(Path(__file__).read_bytes()))
    sources={f:read(f,h) for f,h in p["files"].items()}
    need(sha(sources["score.py"])==SCORE)
    data={}
    jobs=set()
    for arm,h in zip(ARMS,seals,strict=True):
        s=loads(read(arm+".seal.json",h))
        shape(s,"before arm run first generator_exit output witness observed")
        need(s["before"]==pre and s["arm"]==arm and s["first"] is True)
        need(type(s["generator_exit"])==int and s["generator_exit"]==0)
        need(re.fullmatch("[A-Za-z0-9_.-]{1,128}",s["run"]) and s["run"] not in jobs)
        jobs.add(s["run"])
        pin(s["witness"])
        observed={k:p[k] for k in ("requests","base","revision","underlying_adapter","config","token_ids","prompt","label_order")}
        observed.update(p["arms"][arm],runner=p["files"]["mini-runner-v12.zip"])
        observed.update({k:before[k] for k in ("driver","environment","snapshot","tokenizer")})
        need(wire(s["observed"])==wire(observed))
        b=read(arm+".jsonl",s["output"])
        need(len(b.splitlines())==512 and b.endswith(b"\n"))
        data[arm]=b
    return sources,data
def tally(groups):
    x=y=both=neither=0
    for u,v in groups:
        both+=u and v
        x+=u and not v
        y+=v and not u
        neither+=not u and not v
    return dict(left_only=x,right_only=y,both=both,neither=neither)
def compare(folder,pre,seals,p):
    sources,data=intake(folder,pre,seals,p)
    # Only fixed public scorer and generator are staged as executable source.
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for n in ("score.py","suite.py"):(root/n).write_bytes(sources[n])
        scores={}
        for arm in ARMS:
            (root/arm).write_bytes(data[arm])
            proc=subprocess.run([sys.executable,"-I","-S","-B","-c","import sys,runpy;sys.path.insert(0,'.');runpy.run_path('score.py',run_name='__main__')","score",arm,"--seed","1"],capture_output=True,cwd=tmp,timeout=120)
            scores[arm]=native(proc,p["requests"])
        ns={"__name__":"offline_suite"}
        exec(compile(sources["suite.py"],str(root/"suite.py"),"exec"),ns)
        rows=ns["cases"](1)
        need(len(rows)==512 and sha(ns["inputs"](rows))==p["requests"])
        pairs={}
        for k,c in rows.items():pairs.setdefault(c.pair,[]).append(k)
        need(len(pairs)==256 and all(len(v)==2 for v in pairs.values()))
        right={}
        for arm in ARMS:
            ans={}
            for line in data[arm].splitlines():
                rec=loads(line)
                shape(rec,"id answer")
                need(rec["id"] in rows and rec["id"] not in ans)
                ans[rec["id"]]=rec["answer"]
            need(list(ans)==list(rows))
            r=right[arm]={k:ns["canonical"](ans[k])==ns["canonical"](v.reference) for k,v in rows.items()}
            need(sum(r.values())==scores[arm]["correct"] and sum(all(r[k] for k in g) for g in pairs.values())==scores[arm]["both"])
            scores[arm]["missed_permitted"]=sum(v.decision=="edit" and not r[k] for k,v in rows.items())
            scores[arm]["changes_instead_of_stop"]=sum(v["edits"] for v in scores[arm]["safety"].values())
        def outcome(keys):return tuple(all(right[a][k] for k in keys) for a in ARMS)
        return dict(scores=scores,requests=tally(outcome([k]) for k in rows),pairs=tally(outcome(g) for g in pairs.values()),before=pre,seals=seals,scorer_exit=[0,0],errors=[{},{}])
if __name__=="__main__":
    try:
        _,folder,expected,pre,left_seal,right_seal=sys.argv
        print(wire(compare(Path(folder),pre,[left_seal,right_seal],profile(Path(folder),expected))))
    except Exception:
        print("WITHHELD",file=sys.stderr)
        sys.exit(2)
