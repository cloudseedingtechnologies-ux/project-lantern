"""Audit persisted event rows using a different error test and a closed-form bill."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sources import *
from freeze import METHODS,check,get
from itertools import groupby
from importlib.util import spec_from_file_location,module_from_spec
from collections import Counter
from functools import lru_cache
import math
def review_cost_module():
    # The standalone test harness sets a small sources stub in its own process.
    # Restore this process's module and path after loading the independent functions.
    was=sys.modules['sources'];path=sys.path[:]
    try:
        path1=HOME/'audit2'/'test_review.py'
        spec=spec_from_file_location('cost_review',path1)
        mod=module_from_spec(spec);spec.loader.exec_module(mod)
        return mod
    finally:
        sys.modules['sources']=was;sys.path[:]=path
costs=review_cost_module()
import referee as source_ref
import blind
def nz_flags(h):
    return [any(r[j] for r in h.values()) for j in range(1,5)]
def price_meta(raw):
    h=defaultdict(lambda:[0]*5)
    for k,*v in ROW.iter_unpack(raw):
        for i,x in enumerate((1,*v)):h[k][i]+=x
    occupied=len(h)
    small=sum(1<=w[0]<=40 for w in h.values())
    large=occupied-small
    active=sum(any(x[1:]) for x in h.values())
    flags=nz_flags(h)
    nz=next((j for j,x in enumerate(flags,1) if x),4)
    return dict(n=occupied,small=small,large=large,active=active,flags=flags,nz=nz)
def price(z,t,m,n,small,large,active,flags,nz):
    rom=traffic=0
    cur=0
    if t[0]=='E' or t[0]=='D':cur=1
    elif t=='Pack3':cur=8
    elif t.startswith('Mix'):cur={'projection':3,'zero':1,'wide':2,'split':3}[z['trace'][0]['action']]
    elif t=='Tab32':cur=0
    else:cur=nz+int(bool(active))
    paths=0
    for g in z['trace']:
        a=g['action']
        hp=g['scale']==1<<344
        if a=='echo':
            cur+=270 if m==6 else 289
            rom+=4+m;traffic+=269 if m==6 else 299
        elif a in ('sparse','detail'):
            cur+=25*n+10;rom+=2*n;traffic+=19*n
        elif a in ('wide','packed'):
            cur+=35*n+10;rom+=2*n;traffic+=88*n
            if a=='packed':
                cur+=1+12*(257-n)+50*small+38*large
                rom+=257+small;traffic+=257*4+9*small
        elif a=='projection':
            d=13 if t.startswith('Mix') else int(t[1:])
            cur+=4*(d+2)+5+(1+sum(flags))*(3*(d+1)+4)
            rom+=d+2;traffic+=44*(d+2)
        elif a=='split':
            cur+=60+42+4+8+32*active
            rom+=15+2*active;traffic+=15*44+88*active
        elif a=='bank':cur+=10
        elif a=='zero':pass
        else:raise ValueError(a)
        cur+=costs.gate_cost(g['box'],g['words'],g['ok'],hp)
        need(cur==g['cost'],('gate credits',t,a,cur,g['cost']))
        if hp and not g['ok'] and (a!='projection' or t.startswith('Mix')):
            paths+=1
            cur+=costs.neg_cost(g['box'],g['words'],flags)
            detail=g.get('negative',z.get('negative'))
            need(detail and cur==detail['cost'] and detail['nonzero']==any(flags),'exclusion bill')
            need(detail['impossible']==negative(g['box'],g['words'],flags),'exclusion')
    need(cur==z['credits']<=24576 and z['denied'] is None,('bill',cur,z['credits']))
    need(traffic==z['table_bytes'] and rom==z['units']['rom'],'ROM')
    need((z['outcome']=='IMPOSSIBLE')==bool(paths and z.get('negative',{}).get('impossible')),'negative outcome')
    return paths
def negative(box,w,flags):
    if not any(flags):return False
    dl,dh=box[0]
    need(dl>0,'mass')
    floor=ceiling=0;all_tiny=True
    for (l,h),z in zip(box[1:],w,strict=True):
        # Doubled raw units. Lower distance against any alternative word.
        a,b=l<<126,h<<126
        u=max(-2*a,2*b)
        ceiling+=u*u
        all_tiny&=u<=dl
        best=abs(a+b-(dl+dh)*costs.lift(z))
        e=(b-a)+(dh-dl)*(1<<133)
        floor+=max(0,best-e)**2
    return all_tiny or 100*floor>ceiling
def ck(row,raw_event,ref,t,m,q,pm):
    e=json.loads(raw_event)
    for name in ('panel','name','family','raw','m','q','index','method','tree','keys','reuse'):
        need(str(e[name])==str(row[name]),name+' primary binding')
    need(digest(raw_event.rstrip(b'\n'))==row['proof'],'hash')
    z=e['event']
    for name,v in summary(z).items():need(str(v)==row[name],'summary '+name)
    need(0<=z['credits']==sum(meter.PRICE[k]*n for k,n in z['units'].items())<=24576,'tariff')
    need(len(z['visits'])<=15 and len(z['opens'])<=2 and z['attempts']<=10,'visits')
    counts=Counter()
    if t not in BASE:
        counts['reconstructed_bills']=1
        counts['exclusions']=price(z,t,m,**pm)
        need(len(z['opens'])==0,'raw opens')
        if t.startswith('Mix'):need(len(z['visits'])<=4,'slots')
        if t=='Pack3':need(len(z['visits'])==3,'slots')
    for g in z['trace']:
        scale=g.get('scale',1<<128)
        l,h=zip(*g['box'],strict=True)
        need(ref.contains(l[0],h[0],l[1:],h[1:],scale),'independent box')
        counts['boxes']+=1
        if g['ok']:
            need(z['words']==g['words'],'different delivery')
        if t in BASE:ind.gate_check(g['box'],g['words'],g['ok'])
    if z['words']:
        need(ref.check(z['words'])[0]=='YES' and z['trace'][-1]['ok'],'failed delivery')
        counts['deliveries']=1
    if z.get('outcome')=='IMPOSSIBLE':
        need(costs.impossible(ref),'independent impossible')
        counts['impossibles']=1
    counts['rows']=1
    return counts
def run(folder,dst):
    check()
    meta=json.loads((folder/'meta.json').read_bytes())
    p=meta['panel'];methods=meta['methods']
    need(methods==METHODS,'readers')
    seed=bytes.fromhex(get('seed.json')['hex'])if p=='blind'else None
    need(meta['seed']==(seed.hex()if seed else None),'seed')
    led=iter(rows(folder/'ledger.csv'));checks=Counter()
    neg=set()
    with lzma.open(folder/'events.jsonl.xz','rb')as f:
        for ix,item in enumerate(data(p,seed)):
            part,name,fam,m,raw,qs,uses=item
            meta0=inputs_check(item)
            pm=price_meta(raw)
            rr=list(ROW.iter_unpack(raw))
            for j,q in enumerate(qs):
                ref=source_ref.reference(rr,q)
                votes=set()
                methods_seen=set()
                for _ in methods:
                    r=next(led)
                    need(all(str(r[k])==str(x)for k,x in meta0.items()) and int(r['q'])==q and int(r['index'])==j+1,'workload')
                    t=r['method']
                    methods_seen.add(t)
                    raw_event=f.readline()
                    checks.update(ck(r,raw_event,ref,t,m,q,pm))
                    votes.add((r['feasible'],r['nearest']))
                need(len(votes)==1 and methods_seen==set(methods),'panel coverage')
                feasible,nearest=next(iter(votes))
                if feasible=='IMPOSSIBLE':
                    need(costs.impossible(ref),'impossible label')
                    neg.add((name,q))
                else:
                    need(feasible=='POSSIBLE'and ref.check(tuple(int(w,16)for w in nearest.split()))[0]=='YES','feasibility')
                checks['requests']+=1
        need(next(led,None)is None and not f.read(),'trailing')
    if p=='blind':need(set(blind.BELOW_FLOOR)<=neg,'negative controls')
    res=dict(panel=p,ledger=digest((folder/'ledger.csv').read_bytes()),totals=dict(checks),infeasible=sorted(neg),stage='PASS')
    jwrite(dst,res);print(dump(checks))
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
