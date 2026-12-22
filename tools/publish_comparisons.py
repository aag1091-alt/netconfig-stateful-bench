"""Publish aggregate CSVs from saved evaluations and public NetConfig releases."""
import csv
import io
import json
from pathlib import Path
import re
import time
import urllib.request
import urllib.error
import zipfile
from comparison import comparison, render, HEADER

def download(url):
    for delay in (15,60,180,None):
        try:
            with urllib.request.urlopen(url,timeout=40) as stream:
                data = stream.read(16_000_001)
                if len(data)>16_000_000:
                    raise ValueError('Oversized response')
                return data
        except (urllib.error.URLError,TimeoutError) as e:
            if not delay or getattr(e,'code',None) not in (None,408,429,500,502,503,504):
                raise
            time.sleep(delay)

def public_tables():
    url='https://huggingface.co/api/models?author=aag1091&full=true&limit=1000'
    for item in json.loads(download(url)):
        repo=item['id']
        tags=set(item['tags'])
        if not re.fullmatch(r'aag1091/netconfig-[a-z0-9_.-]+',repo,re.I) or 'netconfig-stable' not in tags:
            continue
        if tags & {'netconfig-experimental','netconfig-retired','netconfig-prerelease'}:
            continue
        for f in item['siblings']:
            path=f['rfilename']
            match=re.fullmatch(r'results/([a-zA-Z0-9][a-zA-Z0-9_.-]{0,63})/comparison.csv',path)
            if not match:
                continue
            run=repo.split('/')[1]+'--'+match[1]
            src='https://huggingface.co/'+repo+'/resolve/'+item['sha']+'/'+path
            rows=csv.DictReader(io.StringIO(download(src).decode('utf-8-sig')))
            if rows.fieldnames != HEADER:
                raise ValueError('Unexpected Hub comparison schema')
            yield Path('results',run,'comparison.csv'),render(
                (r['checkpoint'],r['track'],int(r['correct']),int(r['total'])) for r in rows)

def saved_tables():
    for folder in Path('results').glob('*'):
        if not folder.is_dir() or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*",folder.name):
            continue
        file=folder/'scores.json'
        archive=folder/'evaluation.zip'
        if file.exists():
            raw=file.read_bytes()
        elif archive.exists():
            with zipfile.ZipFile(archive) as z:
                if 'scores.json' not in z.namelist():
                    continue
                if z.getinfo('scores.json').file_size>64_000_000:
                    raise ValueError('Oversized evaluation')
                raw=z.read('scores.json')
        else:
            continue
        table=comparison(raw)
        target=folder/'comparison.csv'
        if target.exists() and target.read_bytes().splitlines()[0]!=','.join(HEADER).encode():
            # Retain the original, richer paired analysis and checksummed archive.
            def counts(data):
                return sorted(tuple(r[k] for k in HEADER[:4]) for r in csv.DictReader(io.StringIO(data.decode('utf8'))))
            if counts(table)!=counts(target.read_bytes()):
                raise ValueError('Saved scores disagree with curated CSV')
            continue
        yield target,table

def write(tables):
    for path,data in tables:
        if path.exists() and path.read_bytes()==data:
            continue
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
        print('Updated',path)

if __name__=='__main__':
    write(saved_tables())
    write(public_tables())

