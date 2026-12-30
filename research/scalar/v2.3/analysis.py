"""Join on request identities, not totals. All rate displays are descriptive."""
from collections import Counter,defaultdict
import json,sys,lzma,csv,hashlib
from pathlib import Path
def need(a):
    if not a:raise ValueError("receipt mismatch")
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
def summary(r):
    t=dict(n=len(r),yes=sum(int(x['yes'])for x in r),stage=dict(Counter(x['stage']for x in r)),
           condition=dict(Counter(x['condition']for x in r)),max_error_bound=max(float(x['upper']or 0)for x in r))
    for k in ['cost','visits','gates','completed','pages','div','rom','bytes']:
        v=[int(x[k]) for x in r]
        t[k]=[sum(v),max(v)]
    return t
def group(rows):
    d=defaultdict(dict)
    for r in rows:
        k=(r['panel'],r['raw'],r['name'],r['q'])
        need(r['method'] not in d[k])
        d[k][r['method']]=r
    for a in d.values():
        need(set(a)==set('GPX') and len({x['condition'] for x in a.values()})==1)
    return list(d.values())
def score(rows):
    pairs=group(rows)
    t={m:summary([r[m] for r in pairs]) for m in 'GPX'}
    for u,v in ('GP','GX','PX'):
        t[u+v]=dict(Counter(('kept' if p[u]['words']==p[v]['words'] else 'changed') if p[u]['words'] and p[v]['words']
          else 'gained' if p[v]['words'] else 'lost' if p[u]['words'] else 'neither' for p in pairs))
        t[u+v+'_credit_compare']=dict(Counter('cheaper' if int(p[u]['cost'])<int(p[v]['cost'])else 'dearer' if int(p[u]['cost'])>int(p[v]['cost'])else 'same' for p in pairs))
    return t
def run(out):
    rr=read(out/'ledger.csv');b=read(out/'trees.csv');f=read(out/'recovery50.csv')
    need(len(rr)==3456 and len(f)==50 and len(b)==288)
    sig=lambda r:(r['panel'],r['name'],r['raw'],r['q'])
    goal=[g['P']for g in group(rr)if g['G']['panel']=='confirm' and g['G']['yes']=='0']
    need([(sig(x),x['words'])for x in goal]==[(sig(x),x['P_word'])for x in f])
    z={'target':summary(goal),'by_target':dict(Counter(r['family']for r in goal)), 'panels':{'all':score(rr)}}
    for p in ('primary','stress','confirm','fresh'):
        t=[x for x in rr if x['panel']==p];s=score(t)
        z['panels'][p]=s
        y=[x for x in b if x['panel']==p]
        s['streams']=len(y);s['tighter']=sum(int(x['root_tightened']) for x in y)
        if p in ('confirm','fresh'):
            s['families']={k:score([x for x in t if x['family']==k]) for k in sorted(set(x['family']for x in t))}
            # permutation invariance of root, accesses, words for exact repeat multisets
            m={x['name']:x['multiset'] for x in y}
            def eq(rs,key,val):
                d=defaultdict(set)
                for x in rs:d[key(x)].add(val(x))
                need(all(len(v)==1 for v in d.values()))
                return len(rs)-len(d)
            s['repeat_roots']=eq(y,lambda x:(x['multiset'],x['m']),lambda x:x['root'])
            s['repeat_requests']=eq([x for x in t if x['method']=='P'],lambda x:(m[x['name']],x['q'],x['m']),lambda x:(x['words'],x['cost'],x['stage']))
    proofs=Counter();H=hashlib.sha256()
    with lzma.open(out/'events.jsonl.xz','rb')as file:
        for line,r in zip(file,rr,strict=True):
            a=json.loads(line);h=a['event']
            need(all(str(a[k])==r[k]for k in ('panel','name','family','m','raw','tree','method','q')))
            need(' '.join('%04x'%v for v in h['words'])==r['words'] and h['credits']==int(r['cost']))
            for tr in h['trace']:
                proofs[r['method']+'_'+('yes' if tr['ok'] else 'hold')]+=1
                need(not tr['ok'] or tr['verdict']=='YES')
            H.update(line)
    z.update(proofs=dict(proofs),events_uncompressed_sha256=H.hexdigest())
    return z
if __name__=='__main__':print(json.dumps(run(Path(sys.argv[1])),sort_keys=True,indent=2))
