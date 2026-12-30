"""Secondary tabs from the frozen per-request ledgers. No fitting."""
import json,csv,math,itertools,statistics,sys
from collections import Counter
from pathlib import Path
def need(x,why):
    if not x:raise ValueError(why)
def parse(d,key):
    with (d/(key+'.csv')).open()as f:return list(csv.DictReader(f))
def pcts(xs):
    ys=sorted(xs)
    return [ys[math.ceil(p*len(ys)/100)-1] for p in (50,95,99,100)]
def totals(rs):
    def add(key):return sum(r[key]for r in rs)
    ks='yes root split open_win structural nodes pages gates completed cost div sqrt rom wide bytes rom_requested first_correct held_last_accurate completion with_dense_cost with_dense_bytes dense_cost dense_yes'.split()
    h={k:add(k) for k in ks}
    h.update(n=len(rs),stops=dict(Counter(r['stop'] for r in rs)),
             distribution={k:pcts([r[k] for r in rs]) for k in ('cost','pages','nodes','with_dense_cost')},
             peak_error=max([float(r['upper']) for r in rs if r['yes']],default=None))
    need(h['yes']==h['root']+h['split']+h['open_win'],'funnel')
    return h
def analyze(d):
    rs=parse(d,'requests')
    for row in rs:
        for k in row:
            if k not in ('stream','family','method','stop','upper'):row[k]=int(row[k])
        need(row['yes']<=row['structural'] and row['nodes']<=15 and row['pages']<=2 and row['gates']<=10 and row['cost']<=24576,'caps')
        need(row['yes']==bool(row['upper']) and (not row['yes'] or float(row['upper'])<=0.1),'error display')
    methods=['A','B','C','A2','B0']
    keys={(r['stream'],r['q'])for r in rs}
    need(len(keys)==384 and len(rs)==len(keys)*5,'row count')
    tab={a:{(r['stream'],r['q']):r for r in rs if r['method']==a}for a in methods}
    need(all(set(t)==keys for t in tab.values()),'panel join')
    def groups(by,allrows=False):
        return {str(f):{a:totals([r for r in t.values() if by(r)==f]) if allrows else sum(r['yes']for r in t.values()if by(r)==f)for a,t in tab.items()} for f in sorted(set(map(by,rs)))}
    dist=groups(lambda r:r['family'],True)
    pair={}
    for a,b in itertools.combinations(methods,2):
        deltas=[sum(tab[a][key]['yes']-tab[b][key]['yes'] for key in keys if tab[a][key]['block']==j)for j in range(12)]
        pair[a+'_'+b]=dict(votes=dict(Counter(str(tab[a][key]['yes'])+str(tab[b][key]['yes']) for key in keys)),block_delta=deltas)
    masks=Counter(''.join(str(tab[a][key]['yes']) for a in methods[:3]) for key in keys)
    local={}
    for lhs,rhs in (('one','one_spread'),('two','two_spread')):
        subs={}
        for a,t in tab.items():
            votes=Counter()
            for (stream,q),r in t.items():
                if r['family']==lhs:
                    other=t[(stream.replace(lhs,rhs),q)]
                    need((r['root'],r['first_correct'])==(other['root'],other['first_correct']),'same target root')
                    votes[str(r['yes'])+str(other['yes'])]+=1
            need(sum(votes.values())==48,'family pairs')
            subs[a]=dict(votes)
        local[lhs+'_'+rhs]=subs
    return dict(overall={a:totals(list(t.values()))for a,t in tab.items()},by_family=dist,by_m=groups(lambda r:r['m']),by_q=groups(lambda r:abs(r['q'])),by_block=groups(lambda r:r['block']),masks=dict(masks),pair=pair,locality=local)
def timing(d):
    rs=parse(d,'local_timings')
    return {str(key):dict(n=len(xs),total_ns=sum(xs),p50_95_99_max=pcts(xs)) for key in sorted({(r['method'],r['mode']) for r in rs})for xs in [[int(r['ns']) for r in rs if (r['method'],r['mode'])==key]]}
if __name__=='__main__':
    d=Path(sys.argv[1])
    print(json.dumps((timing if '--timings' in sys.argv else analyze)(d),indent=2,sort_keys=True))
