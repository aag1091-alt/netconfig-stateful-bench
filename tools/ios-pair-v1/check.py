"""Case-free IOS pair review. Standard library plus the pinned Netutils wheel."""
import sys, re, json, hashlib, collections, copy
from pathlib import Path

WHEEL = 'f907ab4a286a99f21aae7eb1111eee995fab47674e571b45976d97233c19fca3'
PORT = r'GigabitEthernet(?:0|[1-9][0-9]*)(?:/(?:0|[1-9][0-9]*)){2}'
FIELDS = {'access': {'access','voice'}, 'trunk': {'native','allowed'}}
COMMON = {'mode','description','admin','protected'}

class Hold(Exception):
    pass

def check(ok, reason):
    if not ok:
        raise Hold(reason)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def unique(items):
    check(len(dict(items)) == len(items), 'duplicate_key')
    return dict(items)

def vlan(n):
    check(type(n) is int and 1 <= n <= 4094, 'vlan')
    return n

def number(s):
    check(re.fullmatch('[1-9][0-9]{0,3}',s), 'decimal')
    return vlan(int(s))

def membership(s, expand):
    expected = set()
    for token in s.split(','):
        parts = [number(n) for n in token.split('-')]
        check(len(parts)==1 or len(parts)==2 and parts[0]<parts[1], 'range')
        for n in range(parts[0],parts[-1]+1):
            check(n not in expected, 'overlap')
            expected.add(n)
    actual = expand(s)
    check(actual == sorted(expected), 'expansion_disagreement')
    return frozenset(actual)

def field(line, expand):
    if line in ('shutdown','no shutdown'):
        return 'admin', line
    if line in ('switchport protected','no switchport protected'):
        return 'protected', line
    if line in ('switchport mode access','switchport mode trunk'):
        return 'mode',line.split()[-1]
    if line.startswith('description '):
        text=line[12:]
        check(text and text==text.strip(), 'description')
        return 'description',text
    for prefix,k in [('access','access'),('voice','voice'),('trunk native','native'),('trunk allowed','allowed')]:
        start='switchport '+prefix+' vlan '
        if line.startswith(start):
            value=line[len(start):]
            return k, membership(value,expand) if k=='allowed' else number(value)
    raise Hold('unknown_statement')

def snapshot(raw, roster, parser, expand):
    text=raw.decode('ascii').replace('\r\n','\n')
    parents=set()
    children=[]
    current=None
    for line in text.split('\n'):
        if line in ('','!'):
            current=None
        elif re.fullmatch('interface '+PORT,line):
            check(line not in parents,'duplicate_interface')
            current=line
            parents.add(line)
        else:
            check(current and re.fullmatch(r' [!-~][ -~]*',line) and not line.endswith(' '),'syntax')
            children.append((current,line[1:]))
    check(parents=={'interface '+p for p in roster},'roster')
    found=[]
    roots=[]
    for row in parser(text).build_config_relationship():
        if row.config_line in ('','!') and not row.parents:
            continue
        if not row.parents:
            roots.append(row.config_line)
        else:
            check(len(row.parents)==1,'hierarchy')
            found.append((row.parents[0],row.config_line.strip()))
    check(collections.Counter(roots)==collections.Counter(parents) and
          collections.Counter(found)==collections.Counter(children),'parser_coverage')
    out={p:{} for p in roster}
    for parent,line in found:
        state=out[parent[len('interface '):]]
        key,value=field(line,expand)
        check(key not in state,'duplicate_field')
        state[key]=value
    for s in out.values():
        check(s.get('mode') in FIELDS and set(s)==COMMON|FIELDS[s['mode']],'missing_or_conflicting_state')
    return out

def run(wheel, before, after, auth, pin):
    check(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode,'flags')
    wp=Path(wheel).resolve()
    check(wp.is_file() and digest(wp.read_bytes())==WHEEL,'wheel')
    sys.path.insert(0,str(wp))
    from netutils.config.parser import IOSConfigParser
    from netutils.vlan import vlanconfig_to_list
    raw=Path(auth).read_bytes()
    check(digest(raw)==pin,'authorization_pin')
    a=json.loads(raw.decode('utf8'),object_pairs_hook=unique)
    check(type(a)==dict and set(a)=={'version','device','before_sha256','interfaces','changes'}
          and a['version']=='ios-pair/1' and re.fullmatch('[A-Za-z0-9_.-]+',a['device']),'authorization')
    names=a['interfaces']
    check(type(names)==list and names and all(re.fullmatch(PORT,n) for n in names)
          and len(set(names))==len(names),'inventory')
    initial=Path(before).read_bytes()
    proposed=Path(after).read_bytes()
    check(digest(initial)==a['before_sha256'],'baseline_pin')
    old,new=[snapshot(buf,names,IOSConfigParser,vlanconfig_to_list) for buf in (initial,proposed)]
    wanted=copy.deepcopy(old)
    seen=set()
    check(type(a['changes'])==list,'assignments')
    for entry in a['changes']:
        check(type(entry)==dict and set(entry)=={'interface','field','value'},'assignment')
        p,k,v=(entry[t] for t in ('interface','field','value'))
        check(p in old and k in FIELDS[old[p]['mode']] and (p,k) not in seen,'unauthorized_field')
        seen.add((p,k))
        if k=='allowed':
            check(type(v)==list and v and len({vlan(n) for n in v})==len(v),'allowed')
            wanted[p][k]=frozenset(v)
        else:
            wanted[p][k]=vlan(v)
    diffs=[(p,k) for p in names for k in wanted[p] if wanted[p][k]!=new[p].get(k)]
    # Mode reversal also changes the key set.
    check(bool(diffs)==(wanted!=new),'comparison')
    return dict(verdict='fail' if diffs else 'pass',interfaces=len(names),assignments=len(seen),
                authorized_mismatches=sum(x in seen for x in diffs),
                protected_mismatches=sum(x not in seen for x in diffs),
                before_sha256=digest(initial),after_sha256=digest(proposed),authorization_sha256=pin)

def guard(event,args):
    if event.startswith(('socket.','subprocess.','os.system','os.spawn','os.exec')):
        raise Hold('external_operation')

if __name__=='__main__':
    sys.addaudithook(guard)
    try:
        result=run(*sys.argv[1:])
    except Exception as exc:
        result=dict(verdict='unverified',reason=str(exc) if isinstance(exc,Hold) else type(exc).__name__)
    print(json.dumps(result,sort_keys=True))
    sys.exit({'pass':0,'fail':1,'unverified':2}[result['verdict']])
