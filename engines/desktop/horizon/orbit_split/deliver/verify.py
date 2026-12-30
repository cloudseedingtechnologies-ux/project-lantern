"""Self-check the Split bridge only on included, independently pinned historical fixtures."""
import csv
import hashlib
import importlib.util
import json
import lzma
from pathlib import Path
import sys
from types import ModuleType
from collections import Counter

HOME=Path(__file__).resolve().parent

def sha(b):
    return hashlib.sha256(b).hexdigest()

def need(ok,label):
    if not ok:
        raise ValueError(label)

def fail(f,*args):
    try:
        f(*args)
    except ValueError:
        return 1
    raise ValueError('invalid control passed '+f.__name__)

def load():
    """An intentionally conflicting module map should be untouched after loading and reading."""
    path=list(sys.path)
    names='prepare522 visit522 cache store visit prism layers refine sparse builder'.split()
    occupied={n:ModuleType(n) for n in names}
    stash={n:sys.modules[n] for n in names if n in sys.modules}
    spec=importlib.util.spec_from_file_location('split_bridge_test',HOME/'baseline.py')
    b=importlib.util.module_from_spec(spec)
    try:
        sys.modules.update(occupied)
        spec.loader.exec_module(b)
        b.initialize()
        need(sys.path==path and all(sys.modules[k] is v for k,v in occupied.items()),'module conflict')
    finally:
        for k in occupied:
            sys.modules.pop(k,None)
        sys.modules.update(stash)
    return b

def main():
    b=load()
    public=b.initialize()
    need(len(public)==69649 and sha(public)=='d2b414ade74de30f2a099662fc0ae2fc1baad64b52cfaf2acb8e6ac37a34d8d6','public table')
    blob=lzma.decompress((HOME/'fixtures.json.xz').read_bytes())
    pins=json.loads((HOME/'sources.json').read_bytes())
    need(sha(blob)==pins['fixtures_decoded'],'historical inputs')
    records=json.loads(blob)
    need(len(records)==6,'fixture count')
    seen=set()
    by_stream=[]
    pivots=[]
    totals=Counter()
    limits=set()
    for rec in records:
        name=rec['name']
        need(name not in seen,'duplicate fixture')
        seen.add(name)
        raw=bytes.fromhex(rec['raw'])
        rows=b.unpack(raw)
        need(raw==b.pack(rows) and sha(raw)==rec['wire'],'wire '+name)
        state=b.prepare_wire(raw)
        info=b.describe(state)
        for k in ('packet','route','setup','tails'):
            need(info[k]==rec[k],name+' '+k)
        calls=rec['calls']
        queries=[(v['a'],v['b'])for v in calls]
        expected={(i,j) for i in range(-16,17) for j in range(-16,17) if 0<abs(i)+abs(j)<=16}
        need(len(queries)==544 and set(queries)==expected,'address set')
        result=b.run(rows,queries)
        need(result==dict(**info,calls=calls),'archived metered calls '+name)
        votes=Counter()
        for event in calls:
            p=(event['a'], event['b'])
            expected=event['decision'],tuple(event['words'])
            need(b.ask_plain(state,*p)==expected,'unmetered '+name+str(p))
            votes[expected[0]]+=1
            totals['calls']+=1
            totals['credits']+=event['credits']
            totals['visits']+=event['visits']
            totals['public_reads']+=event['public_reads']
            if name in ('c02_pivot','c03_pivot') and p in ((-7,9),(7,-9)):
                pivots.append(dict(name=name,**event))
            sig=(event['route'],event['bits'],event['decision'])
            if sig not in limits:
                limits.add(sig)
                cost=event['credits']
                need(b.ask(state,*p,cap=cost)==event,'exact cap')
                totals['exact_cap']+=1
                for cap in (0,cost-1):
                    cut=b.ask(state,*p,cap=cap)
                    need(cut['decision']=='HOLD' and cut['credits']<=cap and cut['words']==[],'denied')
                    totals['denials']+=1
        totals.update(votes)
        totals['setup']+=info['setup']
        by_stream.append(dict(name=name,wire=rec['wire'],calls=len(calls),votes=votes,**info))
    need(Counter(p['decision']for p in pivots)==Counter(YES=2,IMPOSSIBLE=2),'legacy pivots')
    need(totals['calls']==3264 and totals['IMPOSSIBLE']>0 and totals['YES']>0,'counts')
    for q in ((0,0),(14,-3),(True,0),(0.0,1),(1,None)):
        totals['invalid']+=fail(b.ask,state,*q)
        totals['invalid']+=fail(b.ask_plain,state,*q)
    for cap in (True,-1,24577):
        totals['invalid']+=fail(b.ask,state,1,0,cap)
    for x in (raw[1:],raw+b'\0',raw[:-1]+b'\1',bytes([255,255])+raw[2:],raw[:6]+b'\xc0'+raw[7:]):
        totals['invalid']+=fail(b.prepare_wire,x)
    for x in (rows[:-1],rows+rows[:1],((129,0,0,0,0,0),)+rows[1:],((True,0,0,0,0,0),)+rows[1:]):
        totals['invalid']+=fail(b.pack,x)
        totals['invalid']+=fail(b.prepare,x)
    need(totals['invalid']==26,'invalid controls')
    info=b.run_wire(raw,[(-7,9), (7,-9), (-7,9)])
    need(info['calls']==[next(r for r in calls if (r['a'],r['b'])==q) for q in [(-7,9),(7,-9),(-7,9)]],'repeat and order')
    print(json.dumps(dict(baseline=sha((HOME/'baseline.py').read_bytes()), verifier=sha(Path(__file__).read_bytes()),
        original_archive=pins['archive'], source_list=sha((HOME/'sources.json').read_bytes()), rom=sha(public),
        totals=totals, pivots=pivots, fixtures=by_stream, status='PASS'),sort_keys=True,indent=2))

if __name__=='__main__':
    main()
