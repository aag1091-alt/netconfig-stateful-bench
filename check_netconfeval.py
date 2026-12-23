"""Offline upstream integration smoke test with deterministic reference responses."""
import contextlib
import sys,json,csv,tempfile,logging,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from evaluate import ROOT,rows,grade,TASKS,integration
def main():
    logging.disable(logging.CRITICAL)
    fmt,wrap=integration(sys.argv[1])
    from netconfeval import step_1_formal_spec_conflict_detection as runner
    from langchain_core.language_models.fake import FakeListLLM
    class Replay:
        def __init__(self,row): self.row=row
        def invoke(self,data):
            assert data['input']==fmt(self.row['prompt'])['input']
            return {'text':json.dumps({'status':'ok','result':self.row['reference']})}
    for task in TASKS:
        data=rows(task)
        preds={}
        for row in data:
            step=runner.ChainStep(llm_chain=Replay(row),input_formatter=fmt,output_formatter=wrap)
            ok,out=step.process(row['prompt'])
            assert ok
            preds[row['id']]={'generated':out['args'][0]}
        assert grade(task,data,preds)['correct']==len(data)
        print(task,len(data),'ChainStep reference round trips')
    # Exercise the same text boundary used by run_netconfeval.py.
    import io
    from run_netconfeval import run
    for task in TASKS:
        data = rows(task)
        model = FakeListLLM(responses=[r["reference"] for r in data])
        stream = io.StringIO()
        report = run(task, model, stream, runner.ChainStep, fmt, wrap)
        assert report["correct"] == len(data)
        assert [json.loads(line) for line in stream.getvalue().splitlines()] == [
            {"id": r["id"], "generated": r["reference"]} for r in data
        ]
    print("Local text adapter passed 648 scripted responses.")
    kinds=runner.SortedSet(['reachability'])
    policies=runner.load_csv(str(ROOT/'policies.csv'),kinds)
    sample=runner.pick_sample(64,policies,0,kinds)
    responses=[]
    for size in [8,64]:
        chunks=list(runner.chunk_list(sample,size))
        if len(chunks)==1:chunks.append(copy.deepcopy(chunks[0]))
        for i,chunk in enumerate(chunks):
            obj={'status':'error','result':'conflict'} if i%2==0 else {'status':'ok','result':runner.transform_sample_to_expected(chunk)}
            responses.append(json.dumps(obj))
    llm=FakeListLLM(responses=responses)
    with tempfile.TemporaryDirectory() as tmp:
        args=SimpleNamespace(policy_types=list(kinds),combined=False,model='offline',results_path=tmp,policy_file=str(ROOT/'policies.csv'),batch_size=[8,64],n_runs=1)
        with patch.dict(runner.model_configurations,offline={'type':'HF'}),patch.object(runner,'get_model_instance',return_value=llm):
            handlers=set(logging.root.handlers)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    runner.main(args)
            finally:
                for handler in set(logging.root.handlers)-handlers:
                    logging.root.removeHandler(handler)
                    handler.close()
        with next(Path(tmp).glob('result*.csv')).open(newline='') as f:
            results=list(csv.DictReader(f))
        assert len(results)==10
        for r in results:
            assert not r['model_error'] and not r['format_error']
            assert r['conflict_exist']==r['conflict_detect']
            if r['conflict_exist']=='False':assert float(r['accuracy'])==1
        print('Upstream Step 1 conflict runner passed 10 batches with scripted responses.')
    from netconfeval import step_1_formal_spec_translation as translation
    responses = [json.dumps({"status":"ok","result":runner.transform_sample_to_expected(chunk)})
                 for size in (8,64) for chunk in runner.chunk_list(sample,size)]
    with tempfile.TemporaryDirectory() as tmp:
        args.results_path = tmp
        scripted = FakeListLLM(responses=responses)
        with patch.dict(translation.model_configurations, offline={"type":"HF"}), \
                patch.object(translation, "get_model_instance", return_value=scripted):
            handlers = set(logging.root.handlers)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    translation.main(args)
            finally:
                for handler in set(logging.root.handlers)-handlers:
                    logging.root.removeHandler(handler)
                    handler.close()
        with next(Path(tmp).glob("result*.csv")).open(newline="") as f:
            results = list(csv.DictReader(f))
        assert len(results) == 9
        for row in results:
            assert not row["model_error"] and not row["format_error"], row
            assert float(row["accuracy"]) == 1, row
        print("Upstream Step 1 translation runner passed 9 scripted batches.")


if __name__=="__main__":
    main()
