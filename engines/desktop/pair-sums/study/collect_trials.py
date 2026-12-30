"""Inventory of exploratory CPU probes on known cases. A withdrawn trial is never credited."""
from pathlib import Path
import sys,collections,gzip,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from baseline import read,save,dump,jlines,sha,need
from collections import Counter

def collect(work,dst):
    bins=[];records=[];seen={}
    for g in ('probe','second','third','fourth'):
        folders=[work/(g+'-main'),work/(g+'-sens')] if g!='fourth' else [work/g]
        source=[w for f in folders for p in sorted(f.glob('*.jsonl')) for w in read(p)]
        for a in ('main','original','permuted'):
            rows=[q for q in source if (q['key'][0] if q['key'][0] in ('original','permuted') else 'main')==a]
            if not rows:continue
            for b in sorted({q['bits'] for q in rows}):
                q=[x for x in rows if x['bits']==b and x.get('tight',True)]
                need(len(q)==(1728 if a=='main' else 288),'sweep sizes')
                bins.append(dict(stage=g,cohort=a,bits=b,original=dict(Counter(d['old'] for d in q)),
                   route=dict(Counter(d['method'] for d in q)),withdrawn=(g=='second')))
            for x in rows:records.append([g,x])
        seen[g]=source
    old=seen['second'];new=seen['third']
    need(len(old)==len(new)==8064,'changing trial shape')
    diff=[(p,t) for p,t in zip(old,new,strict=True) if p!=t]
    need(len(diff)==56 and all(p['key']==t['key'] and p['bits']==t['bits'] for p,t in diff),'trial mismatch')
    for name in ('hybrid-pilot','half-pilot','half-lite','ols-half','trial-delta'):
        for path in sorted((work/name).glob('*.jsonl')):
            records.extend([name,x] for x in read(path))
    # Preserve the old trial rows and the affected outputs as evidence, not release logic.
    for name in ('pair1','pairbase','quality1','quality2'):
        for doc in read(work/name/'decisions.jsonl'):
            records.append([name,{k:doc[k] for k in ('key','hex','original','method','terms','attempted')}])
    raw=jlines(records)
    save(dst/'trial_rows.jsonl.gz',gzip.compress(raw,mtime=0))
    dump(dst/'trial_inventory.json',dict(counts=Counter(v[0] for v in records),changed_after_bugfix=56,
        sums=bins,content_sha256=sha(raw),notes='All are developmental. Second sweep withdrawn. Prior 56 affected records are kept.'))
    print('logged',len(records),sha(raw))
if __name__=='__main__':collect(Path(sys.argv[1]),Path(sys.argv[2]))
