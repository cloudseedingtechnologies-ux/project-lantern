"""python3 -IBS confirm/confirm.py STAGE/parent STAGE/swarm NEW_OUT"""
from pathlib import Path
from hashlib import sha256
import json,csv,sys
from collections import Counter
B=Path(__file__).resolve().parent
def h(f):return sha256(f.read_bytes()).hexdigest()
d=json.loads((B/'draw.json').read_bytes())
if h(B/'freeze.json')!=d['sha256']:raise ValueError('freeze')
for p,v in json.loads((B/'freeze.json').read_bytes()).items():
    if h(B/p)!=v:raise ValueError(p)
sys.path[:0]=[str(B),str(B.parent/'scalar')]
import panel,fold
from replay import seal25,r,engine,parent,require,cobalt,audit,O
def main():
    O.mkdir()
    fold.prove()
    rom=engine.meter.table();results=[]
    for fam,i,m,rows,qs in panel.panel(d['seed']):
        raw=engine.wire(rows)
        tree=engine.build(raw,m)[0]
        for mode in ('weighted','centered'):
            t=seal25.validate(raw,m,r.seal(tree,mode),mode)
            for q in qs:
                ref=parent.referee.reference(rows,q)
                z=r._read(t,rom,q);upper=audit(z,ref)
                first=z['trace'][0]['cost']
                extra=z['credits']-first
                base=' '.join('%04x'%w for w in z['words'])
                if z['reason']=='root':
                    y=dict(stage='root',words=base,credits=first,div=z['units']['FloorDiv'],upper=upper)
                else:
                    y=fold.retry(t,rom,q,ref)
                    require(y['base_credit']==first,'prefix cost')
                detail=0 if y['stage']in('root','fold')else extra
                retry=y['credits']-first-detail
                require(0<=retry and y['credits']<=24576,'cap')
                if y['stage']not in ('root','fold'):require(y['words']==base,'same fallback')
                impossible=False
                if not y['words']:impossible=cobalt.check_subnormal_impossibility(rows,q)=='PROVABLY_IMPOSSIBLE'
                results.append(dict(family=fam,index=i,q=q,m=m,mode=mode,raw=engine.digest(raw),tree=engine.digest(t),
                    ordinary=z['reason'],folded=y['stage'],orig_words=base,words=y['words'],orig_err=upper,err=y['upper'],
                    first_cost=first,ordinary_detail=extra,retry=retry,folded_detail=detail,orig_cost=z['credits'],cost=y['credits'],
                    orig_div=z['units']['FloorDiv'],div=y['div'],impossible=int(impossible),
                    changed=int(bool(base and y['words'] and base!=y['words'])),lost=int(bool(base and not y['words'])),added=int(bool(not base and y['words']))))
    require(len(results)==1024,'sample')
    with (O/'paired.csv').open('x',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    table={}
    for m in ('centered','weighted'):
        table[m]={}
        for g in ('all','adjacent','strided','duplex','epsilon'):
            v=[x for x in results if x['mode']==m and g in('all',x['family'])]
            a={k:sum(x[k]for x in v)for k in ('first_cost','ordinary_detail','retry','folded_detail','orig_cost','cost','orig_div','div','impossible','changed','lost','added')}
            a.update(n=len(v),ordinary=Counter(x['ordinary']for x in v),folded=Counter(x['folded']for x in v),peak=max(x['cost']for x in v),worst=max(x['err']or 0 for x in v))
            table[m][g]=a
        print(m,table[m]['all'])
    (O/'summary.json').open('x').write(json.dumps(table,sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main()
