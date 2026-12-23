"""Public stateful evaluation. No network calls or model execution."""
import argparse,json,sys,hashlib
from pathlib import Path
import pyarrow.parquet as pq
from scorer import composition,requirements,conflict,yang_schema
ROOT=Path(__file__).resolve().parent
TASKS={'yang_schema':(yang_schema,'pass',300),'conflict_order':(conflict,'exact',148),'requirements_reconciliation':(requirements,'full_correct',96),'composition':(composition,'semantic_pass',104)}
def rows(task):
    return pq.read_table(ROOT/'data'/(task+'.parquet')).to_pylist()
def grade(task,data,preds):
    module,key,n=TASKS[task]
    records=[json.loads(x['record_json']) for x in data]
    summary,scored=module.score(records,preds)
    correct={r['id'] for r in scored if r[key]}
    if any(x['version']!='0.3.0' for x in data): raise ValueError('Expected v0.3.0 data')
    groups={}
    for x in data:
        groups.setdefault(x['group'],[]).append(x['id'] in correct)
    return {'version':'0.3.0','correct':len(correct),'total':len(data),
            'groups_all_correct':sum(all(v) for v in groups.values()),'groups':len(groups),'summary':summary}
def integration(path):
    sys.path.insert(0,str(Path(path).resolve()))
    from netconfeval.formatters.formatters import step_1_input_formatter,step_1_conflict_formatter
    from netconfeval.common import utils as u
    types=u.SortedSet(['reachability'])
    policies=u.load_csv(str(ROOT/'policies.csv'),types)
    assert len(policies)==92
    sample=u.pick_sample(64,policies,0,types)
    batches=list(u.chunk_list(sample,8))
    assert len(batches)==8
    for i,batch in enumerate(batches):
        if not i%2:u.insert_conflict(batch)
        e=u.transform_sample_to_expected(batch)
        sentences=u.convert_to_human_language(batch)
        assert sum(map(len,e['reachability'].values()))==8
        assert len(sentences)==8+(i%2==0)
        assert sum('cannot reach' in s for s in sentences)==(i%2==0)
    print('NetConfEval CSV pipeline passed: 92 policies, 8 batches',file=sys.stderr)
    return step_1_input_formatter,step_1_conflict_formatter
def main():
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['check','inputs','score'])
    p.add_argument('--track',choices=TASKS)
    p.add_argument('--predictions',type=Path)
    p.add_argument('--netconfeval',type=Path,help='Root of a trusted NetConfEval checkout')
    a=p.parse_args()
    if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf8')
    if a.netconfeval:fmt,unwrap=integration(a.netconfeval)
    selected=[a.track] if a.track else list(TASKS)
    preds={}
    if a.mode=='score':
        if not a.predictions:p.error('provide --predictions FILE')
        for line in a.predictions.read_text('utf-8-sig').splitlines():
            r=json.loads(line)
            if r['id'] in preds or not isinstance(r['generated'],str):raise ValueError('Duplicate ID or non-text generation')
            preds[r['id']]={'generated':r['generated']}
    if a.mode=='score':
        expected={x['id'] for task in selected for x in rows(task)}
        if set(preds)!=expected:
            raise ValueError('Prediction IDs must match the v0.3.0 selection exactly')
    ids=set();prompts=set()
    for task in selected:
        data=rows(task)
        assert len(data)==TASKS[task][2]
        for x in data:
            i=x['id']
            assert i not in ids and x['prompt'] not in prompts
            ids.add(i);prompts.add(x['prompt'])
            prompt=fmt(x['prompt'])['input'] if a.netconfeval else x['prompt']
            assert prompt.endswith(x['prompt'])
            if a.mode=='inputs':print(json.dumps(dict(id=i,prompt=prompt)))
            if a.mode=='check':preds[i]={'generated':x['reference']}
            if a.mode!='inputs' and a.netconfeval:
                preds[i]['generated']=unwrap(preds[i]['generated'])['args'][0]
        if a.mode=='inputs':continue
        report=grade(task,data,preds)
        if a.mode=='check':
            empty=grade(task,data,{x['id']:{'generated':''} for x in data})
            print(task,report['correct'],len(data),'empty',empty['correct'])
            assert report['correct']==len(data) and empty['correct']==0
        else:print(json.dumps({task:report}))
    if a.mode!='inputs' and ids!=set(preds):raise ValueError('Prediction IDs must equal selected IDs')
if __name__=='__main__':main()
