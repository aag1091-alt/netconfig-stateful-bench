"""Offline static source identity. Never imports or extracts staged code."""
import ast,hashlib,io,json,sys,zipfile
from pathlib import Path
CORE="2fc568aa19e819f783508049248d51fc16926b7e1ff16d040ee5f82347e8279b"
PINS={
"printer":("7fe9aae44c029e219c9f54bd0b697e10db13bdaa30717e5098525b631053ec9c","personal.py","a4db23951a17a369e96aeb5cddc06e218875cd60962289d0e5dec4d07026ef46","ask",'intent,evidence["capabilities"],state,evidence["permission"]'),
"switch":("60cc2a9f0af86126bb7d250002b59ace918e4d996eeeba833db8a2e786e70f5e","binding.py","3cf8ded191c922bc104917f3c53bd3498d15c0bed37fc808975a92eb6e03999b","plan",'intent,source["capabilities"],source["state"],source["permission"]')}
def sha(b):return hashlib.sha256(b).hexdigest()
def require(b):
    if not b:raise ValueError("source evidence unavailable or changed")
def read(p):
    with p.open("rb") as f:raw=f.read(1048577)
    require(0<len(raw)<=1048576)
    return raw
def unique(pairs):
    d=dict(pairs)
    require(len(d)==len(pairs))
    return d
def entry(tree,name):
    functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name]
    require(len(functions)==1)
    return functions[0]
def module(raw,pin):
    require(sha(raw)==pin)
    fn=entry(ast.parse(raw),"plan")
    require(ast.unparse(fn.args)=="intent, capabilities, state, permission")
    return fn.lineno
def inspect_zip(data,core,spec):
    archive,name,binding,method,args=spec
    require(sha(data)==archive)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        files=z.infolist()
        require(len(files)<=32)
        names=set()
        for item in files:
            key=item.filename
            require(key==item.orig_filename and key.isascii() and key.replace("_","").replace(".","").isalnum())
            require(key.casefold() not in names and not key.endswith(".") and item.file_size<=1048576)
            names.add(key.casefold())
        require({"planning.py",name,"manifest.json"}<=set(z.namelist()))
        src=z.read("planning.py")
        code=z.read(name)
        meta=json.loads(z.read("manifest.json"),object_pairs_hook=unique)["files"]
        require(src==core and sha(src)==meta["planning.py"] and sha(code)==binding==meta[name])
    tree=ast.parse(code)
    require(sum(isinstance(n,ast.Import) and any(a.name=="planning" and a.asname is None for a in n.names) for n in tree.body)==1)
    fn=entry(tree,method)
    wanted=ast.dump(ast.parse("planning.plan("+args+")",mode="eval").body)
    calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and ast.unparse(n.func)=="planning.plan"]
    require(len(calls)==1 and calls[0] in ast.walk(fn) and ast.dump(calls[0])==wanted)
    return dict(archive=archive,binding=binding,member=name,function=method,line=calls[0].lineno)
def verify(root):
    core=read(root/"planning.py")
    return dict(status="static-only",core=CORE,entry=module(core,CORE),bindings={k:inspect_zip(read(root/(k+".zip")),core,v) for k,v in PINS.items()})
if __name__=="__main__":
    try:
        _,directory=sys.argv
        print(json.dumps(verify(Path(directory)),sort_keys=True))
    except Exception:
        print('{"status":"withheld"}')
        sys.exit(2)
