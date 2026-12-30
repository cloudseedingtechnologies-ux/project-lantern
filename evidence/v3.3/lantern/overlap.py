"""Additional freshness diagnostics using the two already public draw digests."""
from pathlib import Path
from fractions import Fraction
from statistics import median
from collections import Counter
import sys,csv,json,runpy,hashlib
R=Path(__file__).resolve().parent
def h(x):return hashlib.sha256(x).hexdigest()
def need(x):
    if not x:raise ValueError('cross-panel identity')
gen=runpy.run_path(str(R/'fresh/generate.py'))['streams']
a=runpy.run_path(str(R/'fresh/oracle.py'))
def derive(seed,check=False):
    sets={}
    stats={}
    for name,fam,b,order in gen(bytes.fromhex(seed)):
        groups=a['grouped'](b)
        def canon(r):
            g=groups[::r]
            keys=tuple((abs(k-g[0][0]),c)for k,c,t in g)
            lanes=[tuple(v[j] for k,c,v in g)for j in range(4)]
            return keys,tuple(sorted(min(v,tuple(-x for x in v)) for v in lanes))
        # Rational functions are equal exactly iff their exact values at
        # X=2**31 agree. After cross multiplication each coefficient is
        # bounded by 2 * (2048*128) * 2048 = 2**30. Reduce from the low end.
        def point(orientation):
            d=sum(c << (31*(128+k*orientation))for k,c,_ in groups)
            return tuple(Fraction(sum((t[j]>>126) << (31*(128+k*orientation))for k,c,t in groups),d)for j in range(4))
        exact=point(1)
        normalized=min(tuple(sorted(map(abs,v)))for v in (exact,point(-1)))
        vs=[]
        for q in aqs:
            row=a['decide'](b,q)
            vs.append((q,row['verdict'],row['words']))
        if check:need(all(ref[h(b),q]==(v,words)for q,v,words in vs))
        stats[name]=dict(raw=h(b),function=exact,normalized_function=normalized,grouped=h(str(groups).encode()),symmetry=h(str(min(canon(1),canon(-1))).encode()),words_decisions=h(str(vs).encode()))
    return stats
aqs=tuple(i for i in range(-16,17)if i)
ref={(r['raw'],int(r['q'])):(r['verdict'],r['words'])for r in csv.DictReader((R/'fresh/truth.csv').read_text().splitlines())}
prior=derive('5895e30b4365b2c3becaa603bff292a6ce4f7012a7cad5aed206feae5d7bc7f3')
need([j['raw'] for j in prior.values()]==(R/'v32raw.txt').read_text().splitlines())
cur=derive(json.loads((R/'draw.json').read_bytes())['seed'],True)
out={}
for k in ('raw','grouped','symmetry','words_decisions','function','normalized_function'):
    x={j[k] for j in prior.values()};y={j[k]for j in cur.values()}
    out[k]=dict(classes_v32=len(x),classes_v33=len(y),common_classes=len(x&y),
                overlapping_v33=[i for i,t in cur.items()if t[k] in x])
need(out['raw']['common_classes']==0)
def rows(file):
    return list(csv.DictReader((R/(file+'.csv')).read_text().splitlines()))
foldclock=rows('fold-time')
need(len(foldclock)==36)
sizes=rows('sizes')
pack=rows('snapshots')
costs=rows('costs')
clocks=rows('paired-time')
bills=rows('calls')
setup=rows('setup')
def summary(key):
    use=set(cur)
    if key!='all':use.difference_update(out['normalized_function']['overlapping_v33'])
    if key in ('strict','distinct'):use.difference_update(out['words_decisions']['overlapping_v33'])
    if key=='distinct':
        selected={}
        for i in sorted(use):selected.setdefault(cur[i]['normalized_function'],i)
        use=set(selected.values())
    uids={cur[n]['raw']for n in use}
    count=Counter(v for (u,q),(v,words)in ref.items()if u in uids)
    fixed=[a for a in sizes if a['raw']in uids and a['order']=='draw' and a['horizon']=='32']
    sf=[a for a in pack if a['raw']in uids and a['order']=='draw' and a['horizon']=='32']
    need(len(sf)==len(fixed)==len(uids)==len(use))
    pt=[a for a in pack if a['raw']in uids]
    charges={m:1316+sum(int(a['setup'])for a in setup if a['raw']in uids and a['method']==m)+sum(int(a['credits'])+int(a['extra'])for a in bills if a['raw']in uids and a['method']==m)for m in ['Strand','EagerReuse','Branch102']}
    cpu={p:median(sum(int(a['cpu']) for a in clocks if a['policy']==p and a['order']=='draw' and a['rep']==str(rep) and a['raw']in uids)for rep in range(3))for p in ['six','three','fold']}
    width_counts=Counter(a['width']for a in sf)
    return dict(streams=len(use),calls=sum(count.values()),outcomes=count,checks=6*len(pt),snapshots=len(pt),full_widths=width_counts,
                full_flat=sum(int(a['flat'])for a in fixed),full_selected=sum(int(a['length'])for a in sf),full_credits=charges,
                cpu_draw32_ns=cpu)
out['subsets']={k:summary(k)for k in ('all','new_normalized','strict','distinct')}
out['export_cpu_ns']={p:median([int(a['cpu_ns'])for a in foldclock if a['method']==p])for p in ['six','three','fold']}
need(out['subsets']['all']['full_selected']>10624)
print(json.dumps(out,indent=2))
