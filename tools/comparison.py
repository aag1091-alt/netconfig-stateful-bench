"""Convert public aggregate scores to a comparison table without model calls."""
import csv
import io
import re
import json

NAME = r'[a-zA-Z0-9][a-zA-Z0-9_. +()-]{0,119}'
HEADER = ['checkpoint','track','correct','total','accuracy_percent']

def comparison(data):
    results = json.loads(data)['results']
    rows = []
    for model, tracks in results.items():
        before = len(rows)
        for task, values in tracks.items():
            if task == 'identity':
                continue
            rows.append((model, task, values['correct'], values['total']))
        if before == len(rows):
            raise ValueError('Missing scores for checkpoint')
    return render(rows)

def render(rows):
    stream = io.StringIO()
    writer = csv.writer(stream,lineterminator='\n')
    writer.writerow(HEADER)
    totals, seen = {}, set()
    for model, task, correct, total in rows:
        if not all(re.fullmatch(NAME,s) for s in (model,task)):
            raise ValueError('Invalid checkpoint or track')
        if type(correct) is not int or type(total) is not int or not 0 <= correct <= total or total < 1:
            raise ValueError('Invalid counts')
        if (model,task) in seen or totals.setdefault(task,total) != total:
            raise ValueError('Duplicate score or mismatched totals')
        seen.add((model,task))
        writer.writerow([model,task,correct,total,f'{100*correct/total:.2f}'])
    if not seen:
        raise ValueError('No results')
    return stream.getvalue().encode()
