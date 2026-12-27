"""Offline mechanics only. No model imports. Keep judge inputs separately committed."""
import json,hashlib,sys
from pathlib import Path
def h(b):return hashlib.sha256(b).hexdigest()
def pack(x):return json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def unique(pairs):
 d=dict(pairs)
 if len(d)!=len(pairs):raise ValueError('duplicate')
 return d
def parse(raw):
 def fail(_):raise ValueError('nonfinite')
 x=json.loads(raw,object_pairs_hook=unique,parse_constant=fail)
 pack(x)
 return x
def render(r,arm):
 t,i,q=r['task'],r['instruction'],r['input']
 if t not in ('troubleshoot','drift') or not isinstance(q,dict) or not isinstance(i,str) or not i or '<|' in i+pack(q):raise ValueError('request')
 if arm=='mini':return pack(dict(task=t,input=q))
 if arm!='ink':raise ValueError('arm')
 return '<|message_system|><|content_text|>Thinking effort level: 0.9<|end_message|><|message_user|><|content_text|>'+t+'\n'+i+'\n'+pack(q)+'<|end_message|><|message_model|><|content_text|>'
def answer(raw,arm):
 if type(raw)!=str:raise ValueError('missing text')
 x=parse(raw)
 if arm=='mini':
  if type(x)!=dict or set(x)!={'review_required','draft'} or x['review_required'] is not True:raise ValueError('envelope')
  x=x['draft']
 if type(x)!=dict:raise ValueError('object')
 return x
def exact(x):return json.dumps(x,sort_keys=True,allow_nan=False,separators=(',',':'))
def score(roster,gold,returns,arm,build,seal):
 if not roster or set(gold)!={r['id'] for r in roster} or len(roster)!=len(gold):raise ValueError('roster')
 if not all(type(g)==dict and g for g in gold.values()):raise ValueError('empty expectation')
 rows={}
 for a in returns:
  if a['id'] not in gold or a['id'] in rows:raise ValueError('foreign or duplicate')
  rows[a['id']]=a
 result=dict(total=len(roster),correct=0,wrong=0,invalid=0,missing=0)
 for r in roster:
  k=r['id']
  if k not in rows:result['missing']+=1;continue
  a=rows[k]
  meta=dict(id=k,arm=arm,build=build,request=h(pack(r).encode()),prompt=h(render(r,arm).encode()))
  if set(a)!=set(meta)|{'raw'} or any(a[j]!=v for j,v in meta.items()):raise ValueError('binding')
  try:x=answer(a['raw'],arm)
  except (ValueError,TypeError,RecursionError):result['invalid']+=1;continue
  result['correct' if exact(x)==exact(gold[k]) else 'wrong']+=1
 if h(pack(returns).encode())!=seal:raise ValueError('first output changed')
 result['complete']=not(result['missing'] or result['invalid'])
 return result
if __name__=='__main__':
 roster,gold,returns,arm,build,seal=sys.argv[1:]
 result=score(*(parse(Path(f).read_text(encoding='utf8')) for f in (roster,gold,returns)),arm,build,seal)
 print(pack(result))
 sys.exit(0 if result['complete'] else 2)
