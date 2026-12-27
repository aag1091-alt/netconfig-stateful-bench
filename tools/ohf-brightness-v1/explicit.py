from pathlib import Path as P
import sys,json,hashlib,tarfile,zipfile,os,io,contextlib
def H(p):return hashlib.sha256(P(p).read_bytes()).hexdigest()
def need(b):
 if not b:raise ValueError('integrity or coverage')
need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode)
need(H('public-pins.json')=='ad6a4ba7ef8159b79c724693c0bc612308bfce5bd34c6a1b304a91ebd39d3f9c')
pins=json.load(open('public-pins.json'))
if sys.argv[1]=='fetch':
 import urllib.request
 P('clean').mkdir(exist_ok=True)
 for n,i in pins.items():
  dest=P('clean')/n
  if not dest.exists():
   with urllib.request.urlopen(i['url'],timeout=180) as r:b=r.read()
   need(hashlib.sha256(b).hexdigest()==i['sha256'])
   with dest.open('xb') as f:f.write(b)
  need(H(dest)==i['sha256'])
 sys.exit()
need(sys.argv[1] in ('export','score','selftest'))
def guard(e,args):
 if e.startswith(('socket.','os.system','os.spawn','os.exec','subprocess.')):raise PermissionError(e)
sys.addaudithook(guard)
base=P.cwd().resolve();stage=base/'clean';import tempfile;work=P(tempfile.mkdtemp(dir=base));tree=work/'src';lib=work/'lib'
for n,i in pins.items():need(H(stage/n)==i['sha256'])
lib.mkdir();tree.mkdir()
for n in pins:
 if n.endswith('.whl'):
  with zipfile.ZipFile(stage/n) as z:z.extractall(lib)
rev='7fa3f7306fd69852612c0e4d5f400bacad5a27ea'
with tarfile.open(stage/'intents.tar.gz') as t:
 for item in t:
  name=item.name.removeprefix('intents-'+rev+'/')
  if not item.isfile() or not (name.startswith(('rules/en/','sentences/en/','responses/en/','tests/en/','lists/','script/intentfest/','shared/')) or name in ('tests/test_slot_combinations.py','tests/conftest.py','tests/__init__.py','intents.yaml','languages.yaml','pyproject.toml')):continue
  f=tree/name;need(f.resolve().is_relative_to(tree));f.parent.mkdir(exist_ok=True,parents=True);f.write_bytes(t.extractfile(item).read())
os.chdir(tree);sys.path[:0]=[str(tree),str(lib)]
os.environ['PYTEST_DISABLE_PLUGIN_AUTOLOAD']='1'
for key in ['PYTEST_PLUGINS','PYTEST_ADDOPTS']:os.environ.pop(key,None)
import yaml,pytest,hassil
from importlib.metadata import version
for i in pins.values():
 if 'package' in i:
  n,v=i['package'].split('==');need(version(n)==v)
import math,collections,copy
from fractions import Fraction
need(H(base/'PROTOCOL.md')=='b92ad7fff92f747aaa3733c0e19414121a1892e016362e1d1ac5f8d5e2b7daf2')
test='tests/test_slot_combinations.py'
need(H(test)=='36ed9602c5dedb83aa888a1f154591816a33c85d4069a378fb0e77d497d29f2b')
intent='HassLightSet'
combos=['area_brightness','brightness_only','floor_brightness','name_brightness']
spec=yaml.safe_load(P('intents.yaml').read_bytes())[intent]['slot_combinations']
def pack(x):return json.dumps(x,allow_nan=False,sort_keys=True,separators=(',',':'))
def blob(rows):return b''.join((pack(r)+'\n').encode() for r in rows)
def domains(meta,k):return {x for vs in meta.get(k,{}).values() for x in vs}
requests={};gold={};order=[]
for c in combos:
 doc=yaml.safe_load(P('tests/en',intent,c+'.yaml').read_bytes())
 inv={k:doc.get(k,[]) for k in ('entities','areas','floors')}
 ctx=[a['name'] for a in inv['areas'] if a.get('context_area')]
 need(len(ctx)<=1)
 area=ctx[0] if ctx else '__context_area__'
 meta=spec[c]
 byname=collections.defaultdict(set)
 for entity in inv['entities']:byname[entity['name']].add(entity['domain'])
 for j,g in enumerate(doc['tests']):
  exp=dict(g.get('slots',{}))
  inf=domains(meta,'inferred_domains')
  if inf:exp['domain']=list(inf)
  need(set(exp)==set(meta['slots']) and g['sentences'])
  if meta.get('context_area'):exp['area']=area
  for k,text in enumerate(g['sentences']):
   ident=hashlib.sha256(pack([rev,c,j,k]).encode()).hexdigest()
   need(ident not in requests)
   requests[ident]=dict(id=ident,text=text,context=dict(area=area),inventory=inv)
   gold[ident]=(c,j,exp,g['response'],domains(meta,'name_domains'),byname)
   order.append(ident)
need(len(order)==47 and len({g[:2] for g in gold.values()})==9)
def uniq(pairs):
 need(len(pairs)==len(dict(pairs)));return dict(pairs)
def scalar(x):return type(x) in (int,str) or type(x)==float and math.isfinite(x)
def classify(o,key):
 if o==dict(id=key,status='unsupported'):return 'unsupported'
 if set(o)!={'id','status','intent','combination','slots','response'} or o['status']!='ok' or any(type(o[k])!=str for k in ['intent','combination','response']) or type(o['slots'])!=dict or not all(map(scalar,o['slots'].values())):return 'malformed'
 c,_,expected,response,allowed,index=gold[key]
 s=o['slots']
 if o['intent']!=intent or o['combination']!=c or o['response']!=response or set(s)!=set(expected):return 'wrong'
 if allowed and (s.get('name') not in index or not index[s['name']]<=allowed):return 'wrong'
 return 'correct' if all(s[k] in (v if type(v)==list else [v]) for k,v in expected.items()) else 'wrong'
def score(raw):
 buckets=collections.defaultdict(list);foreign=bad=0
 lines=raw.splitlines()
 for line in lines:
  try:
   o=json.loads(line.decode('utf8'),object_pairs_hook=uniq,parse_constant=lambda _:need(False))
   need(type(o)==dict and type(o.get('id'))==str)
  except (ValueError,RecursionError):bad+=1;continue
  if o['id'] not in gold:foreign+=1;continue
  buckets[o['id']].append(o)
 groups=collections.defaultdict(list);tot=collections.Counter()
 for key in order:
  r=buckets[key]
  status='missing' if not r else 'duplicate' if len(r)>1 else classify(r[0],key)
  tot[status]+=1;groups[gold[key][:2]].append(status=='correct')
 fractions=[Fraction(sum(v),len(v)) for v in groups.values()]
 correct=tot['correct'];supported=correct+tot['wrong']
 good=sum(all(v) for v in groups.values())
 combo=sum(all(all(v) for (name,_),v in groups.items() if name==c) for c in combos)
 valid=not (bad or foreign or tot['duplicate'] or tot['missing'] or tot['malformed'] or len(lines)!=47)
 return dict(eligible=valid,scheduled=47,lines=len(lines),foreign=foreign,unassigned=bad,counts=dict(tot),supported=supported,conditional=correct/supported if supported else None,micro=correct/47,group_macro=str(sum(fractions)/9),perfect_groups=good,groups=9,perfect_combinations=combo,combinations=4)
if sys.argv[1]=='export':
 with (base/sys.argv[2]).open('xb') as out:out.write(blob(requests[k] for k in sorted(requests)))
 print('47 requests');sys.exit()
if sys.argv[1]=='score':
 result=score((base/sys.argv[2]).read_bytes());print(pack(result));sys.exit(0 if result['eligible'] else 2)
# Self-test only. Passive observation of upstream rendering, no caller substitution.
observed=[]
def trace(frame,event,returned):
 if event!='return' or frame.f_code.co_name!='_render_response' or frame.f_back.f_code.co_name!='do_test_slot_combination':return
 loc=frame.f_back.f_locals
 obj=frame.f_locals['result']
 observed.append((loc['combo_name'],loc['test_sentence'],loc['context_area_name'],dict(status='ok',intent=obj.intent.name,combination=obj.intent_metadata['slot_combination'],slots={k:v.value for k,v in obj.entities.items()},response=returned)))
class Check:
 def __init__(self):self.done=[]
 def pytest_runtest_logreport(self,report):
  if report.passed:self.done.append((report.nodeid,report.when))
plugin=Check()
targets=[test+'::test_HassLightSet_'+c for c in combos]
with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
 sys.setprofile(trace)
 try:rc=pytest.main(['--language','en','--rootdir',str(tree),'-p','no:cacheprovider','--tb=no','--disable-warnings','-q',*targets],plugins=[plugin])
 finally:sys.setprofile(None)
need(rc==0 and len(plugin.done)==12 and len(observed)==47)
ref=[]
for key,(c,text,area,row) in zip(order,observed,strict=True):
 need(c==gold[key][0] and text==requests[key]['text'] and area==requests[key]['context']['area'])
 ref.append(dict(row,id=key))
positive=score(blob(reversed(ref)))
need(positive['eligible'] and positive['counts']=={'correct':47} and positive['group_macro']=='1' and positive['perfect_groups']==9 and positive['perfect_combinations']==4)
tests={}
def mutate(key,fn):
 rows=copy.deepcopy(ref);fn(rows)
 tests[key]=score(blob(rows));return tests[key]
def entry(rows,key):return next(r for r in rows if key in r['slots'])
def abstain(r):return dict(id=r['id'],status='unsupported')
for key,fn in [('target',lambda r:entry(r,'name')['slots'].update(name='fictional nonmember')),('value',lambda r:entry(r,'brightness')['slots'].update(brightness=-991)),('context',lambda r:next(t for t in r if t['combination']=='brightness_only')['slots'].update(area='not the context')),('intent',lambda r:r[0].update(intent='unrelated')),('combination',lambda r:r[0].update(combination='unrelated')),('render',lambda r:r[0].update(response='unrelated'))]:
 a=mutate(key,fn)
 need(a['eligible'] and a['counts']=={'correct':46,'wrong':1} and a['perfect_groups']==8 and a['perfect_combinations']==3)
for key,category,fn in [('duplicate','duplicate',lambda r:r.append(r[0])),('omission','missing',lambda r:r.pop()),('unsupported','unsupported',lambda r:r.__setitem__(0,abstain(r[0]))),('malformed','malformed',lambda r:r[0].update(extra=True))]:
 a=mutate(key,fn)
 need(a['counts']=={'correct':46,category:1} and a['eligible']==(category=='unsupported') and a['perfect_groups']==8)
a=mutate('foreign',lambda r:r.append(dict(id='foreign',status='unsupported')))
need(not a['eligible'] and a['foreign']==1)
tests['all_abstain']=score(blob(map(abstain,ref)))
a=tests['all_abstain']
need(a['eligible'] and a['conditional'] is None and a['counts']=={'unsupported':47} and not a['perfect_groups'] and a['group_macro']=='0')
tests['empty']=score(b'')
need(not tests['empty']['eligible'] and tests['empty']['counts']=={'missing':47})
for k in {gold[r['id']][:2] for r in ref}:
 a=score(blob(abstain(r) if gold[r['id']][:2]==k else r for r in ref))
 need(a['group_macro']=='8/9' and a['perfect_groups']==8)
result=dict(native=4,reference=positive,negative_checks=len(tests),group_checks=9,product_runs=0,checks=tests,pins={p:H(base/p) for p in ('explicit.py','PROTOCOL.md','public-pins.json')},upstream=H(test))
(base/'selftest.json').write_bytes(json.dumps(result,sort_keys=True,indent=2).encode())
print('native 4 reference 47 groups 9 controls',len(tests)+9,H(base/'selftest.json'))
