"""Rebuild from tag v0.2.0 with Python 3.12 and PyArrow. Run at repository root."""
import copy
import gzip
import hashlib
import ipaddress
import itertools
import json
import random
import subprocess
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scorer import rr_verify as vb

VERSION = '0.3.0'


def dump(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False)


def write(path, data):
    Path(path).write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def source(path):
    return subprocess.check_output(['git', 'show', 'v0.2.0:'+path])


def requests(i):
    feature = f'RB-F{1+i%6}'
    port = dict(itype='GigabitEthernet', interface=f'1/0/{i+1}')
    a, b = f'10.22.{i}.0/24', f'10.23.{i}.0/24'
    fields = [
        dict(**port, address=f'192.0.2.{i+1}', mask='255.255.255.0'),
        dict(**port, vlan=210+i),
        dict(prefix=f'10.66.{i}.0', mask='255.255.255.0', next_hop=f'198.51.100.{i+1}'),
        dict(**port, process=20+i, area=i+1),
        dict(acl=f'branch-{i}', rules=[dict(seq=10, action='permit', source=a, destination=b),
                                      dict(seq=20, action='deny', source=b, destination=a)]),
        dict(ntp=[f'192.0.2.{i+1}', '192.0.2.90'], dns=['198.51.100.35', '198.51.100.37'])
    ]
    return dict(feature=feature, **fields[i%6])


RR = """Reconcile the simulated state with every REQUIRE line. Treat ? as missing even if the state has a value. No line overrides another. Server lists are unordered. An access VLAN must also exist in vlan/configuration-entry. Preserve every other setting.
Return one JSON object only. When a change is needed use {"outcome":"delta","edits":[...]}. Use only {"op":"set","path":P,"new":V} for changed leaves and {"op":"add_entry","path":L,"key":K,"new":K} for absent list entries. P is the exact relative REQUIRE path. L ends at the unindexed list name. K contains only key fields. Create parents first and use separate leaf writes. Interface and ACL keys are name strings, rules use integer seq, VLAN entries use integer vlan-id, routes use prefix and mask strings in that order. VLANs, OSPF process IDs and areas are integers.
If satisfied return {"outcome":"no-op","edits":[]}. For unresolved requirements return {"outcome":"clarify","reason":R,"detail":P} with R equal to missing-information or contradictory-requirements and P the exact affected leaf path. Never include edits with clarification."""


def reconciliation():
    for i in range(32):
        req = requests(i)
        feature = req['feature']
        pairs, entries, _ = vb.v_assertions(req)
        base = {'hostname': f'edge-{i+1}', 'interface': {'GigabitEthernet': [
            {'name': '1/0/47', 'description': 'protected', 'switchport': {'access-vlan': 400, 'mode': 'access'}}]},
            'vlan': {'configuration-entry': [{'vlan-id': 400}]}}
        adds = [dict(op='add_entry', path=p, key=k, new=k) for p,k in entries.values()]
        sets = [dict(op='set', path=p, new=v) for p,v in pairs]
        full = vb.v_apply(base, adds+sets)
        other = ['255.255.255.128', 400, '198.51.100.99', 0, 'permit', ['192.0.2.80']][i%6]
        j = -3 if i%6==4 else -1
        variant = i//6
        if variant == 0 or (i%6==4 and variant==2):
            initial = base
        elif variant == 1 and adds:
            initial = vb.v_apply(base, adds[:-1])
        elif i%6==1 and variant==3:
            initial = copy.deepcopy(full)
            initial['vlan']['configuration-entry'].pop()
        else:
            initial = vb.v_apply(full, [dict(sets[j], new=other)])
            if i%6==1 and variant==4:
                initial = vb.v_apply(initial, [dict(sets[0], new='trunk')])
        flat = vb.v_flatten(initial)
        edits = [e for e,p in zip(adds,entries) if p not in flat]
        edits += [e for e in sets if flat.get(e['path']) != e['new']]
        assert edits and vb.v_apply(initial,edits)==full
        for action in ('delta','no-op','clarify'):
            state = full if action=='no-op' or (action=='clarify' and i%2) else initial
            lines = list(pairs)
            if action=='clarify':
                path = pairs[j][0]
                missing = (variant+i)%2==0
                if missing:
                    lines[j] = (path, None)
                else:
                    lines.append((path,other))
                label = dict(outcome=action,detail=path,reason='missing-information' if missing else 'contradictory-requirements')
            else:
                label = dict(outcome=action,edits=edits if action=='delta' else [])
            random.Random(101+i).shuffle(lines)
            text = '\n'.join('- REQUIRE '+p+' = '+('?' if v is None else dump(v)) for p,v in lines)
            prompt = RR+'\n\nCurrent state S:\n'+dump(state)+'\n\nSupplied requirements R:\n'+text
            yield dict(task='requirements_reconciliation',split='dev',feature=feature,
                       group=f'R{i:02}',prompt=prompt,state=state,gold=label,
                       assertions=lines,requirements=[] if action=='clarify' else [req])


def conflicts():
    for i in range(74):
        site = f'branch-{i+1}'
        net = f'10.{i+10}.'
        action = ['allow','forbid'][i%2]
        flip = 'forbid' if action=='allow' else 'allow'
        first = ['0.0/23','1.0/24','1.0/24','1.255/32','1.128/25','0.0/23'][i%6]
        second = ['1.0/24','0.0/23','1.0/24','1.128/25','1.128/25','0.0/24'][i%6]
        rules = [(site,action,first),(site,flip,second),(site,'allow','4.0/24'),
                 ('backup','forbid','4.0/24'),(site,'forbid','6.0/24')]
        if i%6==5:
            rules += [(site,flip,'1.0/24'),(site,action,'0.128/25')]
        random.Random(i).shuffle(rules)
        for sibling in range(2):
            seq = rules.copy()
            idx = seq.index((site,flip,second))
            if sibling:
                if i%6==5:
                    seq.reverse()
                elif (i//6+i)%3==0:
                    seq[idx]=(site,action,second)
                elif (i//6+i)%3==1:
                    seq[idx]=('backup',flip,second)
                else:
                    seq[idx]=(site,flip,'8.0/24')
            # Keep the relation between prefixes while varying their addresses.
            rng=random.Random(177+i)
            offset=rng.randrange(0,244,2)
            def shift(prefix):
                octet,tail=prefix.split('.',1)
                return net+str(offset+int(octet))+'.'+tail
            statements=[dict(location=s,action=a,prefix=shift(p)) for s,a,p in seq]
            pairs=[]
            for (n,x),(m,y) in itertools.combinations(enumerate(statements,1),2):
                a,b=[ipaddress.ip_network(r['prefix']) for r in (x,y)]
                if x['location']==y['location'] and x['action']!=y['action'] and a.overlaps(b):
                    pairs.append(dict(earlier=n,later=m,winner=x['action'],
                                      overlap='full' if b.subnet_of(a) else 'partial'))
            prompt = """Compare every pair of rules independently, including shadowed rules. A conflict needs the same source site, opposite decisions and intersecting destination CIDRs. First match wins. Include all addresses, including subnet boundaries. Return only {"conflict":boolean,"contradictions":[{"earlier":integer,"later":integer,"winner":"allow" or "forbid","overlap":"full" or "partial"}]}. Use full when the later destination is entirely covered by the earlier one. Order pairs by earlier then later index. For no conflicts use false and an empty list.\n\n"""
            prompt+='\n'.join(f'{n}. {s} shall {a} traffic to {shift(p)}.' for n,(s,a,p) in enumerate(seq,1))
            yield dict(task='conflict_order',family=['broad','narrow','equal','boundary','site','multi'][i%6],
                       group=f'C{i:02}',split='dev',statements=statements,prompt=prompt,
                       gold=dict(conflict=bool(pairs),contradictions=pairs))


def yang(data):
    for c in data:
        f, fact = c['family'], c['fact']
        p = c['prompt']
        if f=='instance_validity':
            p=p.split('Answer valid')[0]+'\nInstance:\n'+p[p.index('{'):]
            invalid=fact['intended_verdict']=='invalid'
            node=fact['expected_node'].split('/')[-1].split(':')[-1] if invalid else None
            ans=dict(valid=not invalid,node=node)
            spec='Return {"valid":boolean,"node":null or string}. For invalid instances give the local name of the constrained node without a module prefix, otherwise null.'
        elif f=='path_meaning':
            a=fact['answer']
            if 'type' in a:
                ans=dict(type=a['type'],default=a['default'])
                spec='Return {"type":string,"default":string or null}. Use the exact schema type chain, including prefixes, pattern and range descriptors, separated by " -> ". Use null for no default.'
            else:
                ans=dict(xpath=a['xpath'])
                spec='Return {"xpath":string} containing the exact when expression.'
        elif f=='revised_schema':
            p=p.replace(' Start with Yes or No and cite the applicable rule ID.','')
            a=fact['answer']
            ans=dict(allowed=a['verdict']=='allowed',rule=a['rule'])
            spec='Return {"allowed":boolean,"rule":string}. Cite the rule as R1 for numbered revisions or P2 rule (1) for profile clauses, substituting the applicable identifiers.'
        elif f=='typed_edit':
            ans=json.loads(c['completion'])
            spec=('Return {"edits":[...]} with target {list,key}, absolute unprefixed path beginning /native, op and applicable values. '
                  'For set or swap_case include old (null if absent) and new. For add_entry use target with list only and new containing the key. For remove_entry omit old and new. '
                  'For an invalid or missing selector return only {"error":"invalid_key" or "target_not_found","target":{"list":path,"key":object}}. Use literal keys without abbreviation expansion. VLAN list keys are strings.')
        else:
            ans=json.loads(c['completion'])
            spec='Return the complete resulting JSON state with original module prefixes, list order and scalar types. Do not include an edits wrapper.'
        c.update(prompt=p.strip()+'\n\nOutput one JSON object only. '+spec,completion=dump(ans),
                 group=c.get('scenario_group') or c['id'],origin="v0.3 structured response",source_id=c["id"])
        yield c


def composition(data):
    # Pair 24 change requests with exactly the same requests after application.
    changes=[c for c in data if c['fact']['edits']]
    assert len(changes)==80
    for i,c in enumerate(changes):
        fact=c['fact']
        meta=fact['composition']
        instructions=(f"Ensure GigabitEthernet{meta['target_interface']} has data VLAN {meta['data_vlan']} and voice VLAN {meta['voice_vlan']}. "
            "Create both VLAN entries if absent. Preserve other interfaces, VLANs and unrelated fields. Use only necessary changes. "
            'Return exactly {"edits":[...]} with [] if already satisfied. Each edit needs op, path, target {list,key} and new. '
            'For add_entry use /native/vlan/configuration-entry as list and path, with the string vlan-id key as new. '
            'For set use list /native/interface/GigabitEthernet with name key and integer new at /native/interface/GigabitEthernet/switchport-config/switchport/{access|voice}/vlan/vlan. '
            'If supplied, old must equal the prior value (null if absent), and keys must map the target list to its key. Create VLANs before referencing them.\nState:\n')
        for which in range(2 if i%10<3 else 1):
            item=copy.deepcopy(c)
            d=item['fact']
            if which:
                d['before_state']=copy.deepcopy(d['after_state'])
                d.update(edits=[],edited_paths=[])
                d['composition'].update(edit_count=0,created_entries=[])
            item.update(scenario_group=f'P{i:02}',source_id=c['id'],prompt=instructions+dump(d['before_state']),group=f'P{i:02}',
                        completion=dump(dict(edits=d['edits'])),validation='simulator replay',origin='v0.3 paired state')
            yield item


def main():
    old=json.loads(source('cases/MANIFEST.json'))
    historic=json.loads(source('cases/MANIFEST.v0.1.json'))
    manifest=dict(version=VERSION,total=648,files={})
    registry={}
    for rel,meta in old['files'].items():
        task=rel.split('/')[0]
        original=source('cases/'+rel)
        assert hashlib.sha256(original).hexdigest()==meta['sha256']
        prefix=b''.join(original.splitlines(keepends=True)[:historic['files'][rel]['records']])
        # Fix gzip OS byte as well as timestamp for cross-platform reproduction.
        encoded=bytearray(gzip.compress(prefix,compresslevel=9,mtime=0))
        encoded[9]=255
        write(f'baselines/{task}.v01.gz',bytes(encoded))
        data=list(map(json.loads,original.splitlines()))
        records=list({'yang_schema':lambda:yang(data),'composition':lambda:composition(data),
                      'requirements_reconciliation':reconciliation,'conflict_order':conflicts}[task]())
        assert len(records)==meta['records']
        random.Random('v03-'+task).shuffle(records)
        rows=[]
        for c in records:
            c['version']=VERSION
            c['id']='V3-'+hashlib.sha256((task+'\n'+c['prompt']).encode()).hexdigest()[:16]
            assert c['prompt'] not in registry, c['id']
            registry[c['prompt']]=True
            rows.append(dict(id=c['id'],track=task,version=VERSION,family=c.get('family',c.get('feature')),
                             group=c['group'],prompt=c['prompt'],reference=dump(c['gold']) if 'gold' in c else c['completion'],
                             record_json=dump(c)))
        dst=meta['parquet']
        pq.write_table(pa.Table.from_pylist(rows),dst,compression='zstd')
        digest=write('cases/'+rel,(''.join(r['record_json']+'\n' for r in rows)).encode())
        manifest['files'][rel]=dict(records=len(rows),sha256=digest,parquet=dst,
            parquet_sha256=hashlib.sha256(Path(dst).read_bytes()).hexdigest())
    write('cases/MANIFEST.json',(json.dumps(manifest,indent=2)+'\n').encode())


if __name__=='__main__':
    main()
