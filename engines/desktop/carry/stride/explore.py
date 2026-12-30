"""Structural diagnostic. No reader selects data by a result."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from divide import *
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import oblique.study as S
def main():
    g,s=S.matrix('blind')
    rows=[]
    for name,fam,raw,qs in g.generate(s):
        P=coalesce(raw)
        params=dict(name=name,family=fam,colors=len(colors(raw)),keys=len(P))
        need(directions(P,S.c.bank.RAYS)==sum(1<<S.c.bank.RAYS.index(p) for p in S.old.judge.zero_flags(raw)),'rays')
        for method in ('wide','forest','line'):
            X,fail=components(raw,method)
            need(expand(X)==P,'identity')
            params.update({method+'_'+k:v for k,v in dict(speed=cost(X),groups=len(X),
                  support=sum(len(Y)for _,Y in X),failures=fail,depth=sum(len(K)for K,_ in X)).items()})
        rows.append(params)
        if len(rows)%16==0:print(len(rows),flush=True)
    S.save(Path(sys.argv[1]),rows)
    for fam in g.FAMILIES:
        v=[r for r in rows if r['family']==fam]
        print(fam,*(f'{k} {min(r[k+"_support"]for r in v)}-{max(r[k+"_support"]for r in v)} @{sum(r[k+"_speed"]<17000 for r in v)}'for k in ['wide','forest','line']))
if __name__=='__main__':main()
