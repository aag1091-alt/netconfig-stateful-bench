import tempfile,sys,subprocess,json,hashlib
from pathlib import Path
from copy import deepcopy
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
m=dict(version="prep/1",framework="2b96e3e381cba1761f75daf849605083c4e8ba59")
files={}
for d in ("switch","printer"):
    s=[dict(device=d,id=str(i),input=dict(x=i,tag=d)) for i in range(2)]
    files[d+".source"]=s
    roster=[dict(id=str(i),input_sha256=sha(enc(v["input"])),expected_sha256=sha(enc(dict(y=i+1)))) for i,v in enumerate(s)]
    m[d]=dict(count=2,source_sha256=sha(enc(s)),roster=roster)
    for arm in ("shared","direct"):
        files[d+"."+arm]=[dict(device=d,id=str(i),input_sha256=r["input_sha256"],plan=dict(y=i+1)) for i,r in enumerate(roster)]
counts={}
def run(f,kind,code=1,manifest=m,trust=None):
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        for k,v in f.items():
            (root/(k+".json")).write_bytes(v if type(v)==bytes else enc(v))
        (root/"m").write_bytes(enc(manifest))
        p=subprocess.run([sys.executable,"-I","-S","-B",str(Path(__file__).with_name("verify.py").resolve()),"m",trust or sha(enc(manifest)),"."],cwd=root,capture_output=True)
        r=json.loads(p.stdout)
        if p.returncode!=code or r["full"]!=(code==0):raise RuntimeError(kind)
        if code!=2 and (r["scheduled"]!=4 or r["exact"]!=(4 if not code else 3 if kind in ("wrong","both_wrong") else 2)):raise RuntimeError(kind)
        if kind=="both_wrong" and r["printer"]["agree"]!=2:raise RuntimeError("conflation")
        counts[kind]=counts.get(kind,0)+1
run(files,"positive",0)
for k in files:
    for kind in ("missing_file","missing_row","duplicate","extra","reordered","foreign","bad_json","duplicate_key"):
        f=deepcopy(files)
        a=f[k]
        if kind=="missing_file":del f[k]
        elif kind=="missing_row":a.pop()
        elif kind=="duplicate":a[1]=a[0]
        elif kind=="extra":a.append(a[0])
        elif kind=="reordered":a.reverse()
        elif kind=="foreign":a[0]=files[("printer" if k.startswith("switch") else "switch")+"."+k.split(".")[1]][0]
        elif kind=="bad_json":f[k]=b"["
        else:f[k]=enc(a).replace(b'{"device"',b'{"id":"0","device"',1)
        run(f,kind)
f=deepcopy(files)
f["printer.shared"][0]["plan"]["y"]=True
run(f,"wrong")
f["printer.direct"][0]["plan"]["y"]=True
run(f,"both_wrong")
f=deepcopy(files)
f["switch.direct"][0]["input_sha256"]="0"*64
run(f,"stale")
f=deepcopy(files)
f["switch.source"][0]["input"]["x"]=88
run(f,"changed_source")
run(files,"bad_pin",2,trust="0"*64)
bad=deepcopy(m)
bad["printer"].update(count=0,roster=[])
run(files,"empty",2,bad)
print(json.dumps(dict(checks=sum(counts.values()),counts=counts),sort_keys=True))
