"""Self-contained static negative controls. No public archives needed."""
import sys,io,json,zipfile,warnings
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check as c
core=b"def plan(intent, capabilities, state, permission): raise AssertionError"
c.module(core,c.sha(core))
for b in (b"",core+core,b"def plan(a): pass",core+b"\n"+core):
    try:c.module(b,c.sha(b))
    except (SyntaxError,ValueError):continue
    raise RuntimeError("entry")
def run(tag,name):
    src=core+(b" " if tag=="core" else b"")
    call={"redirect":"other.plan(a,b,c,d)","swap":"planning.plan(a,c,b,d)","missing_call":"None"}.get(tag,"planning.plan(a,b,c,d)")
    code=("import planning\ndef route(a,b,c,d): return "+call+"\n").encode()
    if tag=="extra_call":code+=b"planning.plan(a,b,c,d)"
    if tag=="no_import":code=code.split(b"\n",1)[1]
    files={"planning.py":src,name:code}
    meta={k:c.sha(v) for k,v in files.items()}
    if tag=="manifest":meta[name]="0"*64
    files["manifest.json"]=json.dumps(dict(files=meta)).encode()
    if tag=="missing":del files["planning.py"]
    if tag=="no_binding":del files[name]
    if tag=="alias":files["PLANNING.py"]=src
    if tag=="nested":files["nested/planning.py"]=src
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:
        for k,b in files.items():z.writestr(k,b)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",UserWarning)
            if tag=="duplicate":z.writestr("planning.py",src)
            if tag=="duplicate_binding":z.writestr(name,code)
    raw=buf.getvalue()
    # Re-pin artificial containers to isolate inner gates from outer integrity.
    return c.inspect_zip(raw,core,("0"*64 if tag=="outer" else c.sha(raw),name,"0"*64 if tag=="binding" else c.sha(code),"route","a,b,c,d"))
bad="core redirect swap missing_call extra_call no_import manifest missing no_binding alias nested duplicate duplicate_binding outer binding".split()
for name in ("alpha.py","beta.py"):
    run("good",name)
    for tag in bad:
        try:run(tag,name)
        except ValueError:continue
        raise RuntimeError(tag)
print(json.dumps(dict(synthetic_positive=3,synthetic_rejections=4+2*len(bad))))
