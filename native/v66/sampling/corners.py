"""Exhaustive signed scalar witnesses and exact checks for geometric weights."""
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import csv
def require(q):
    if not q:raise ArithmeticError()
def run():
    cases=0
    for m in range(2,8):
        a=[2**i for i in range(m)]
        S=sum(a)
        lo=F(0); hi=F(S)
        def probs(x):return [F(i)/(x+2*i) for i in a]
        for _ in range(60):
            c=(lo+hi)/2
            if sum(probs(c))>1:lo=c
            else:hi=c
        require(sum(probs(lo))>=1>=sum(probs(hi)) and hi-lo<F(1,10**14))
        p=[F(i)/S for i in a]
        peak=[i/sum(probs(hi)) for i in probs(hi)]
        for law in (p,peak,[F(1,m)]*m):
            peak_seen=variance_seen=F(0)
            for signs in product([-1,1],repeat=m):
                x=[i*j for i,j in zip(a,signs)]
                e=[i/j-sum(x) for i,j in zip(x,law)]
                require(sum(i*j for i,j in zip(e,law))==0)
                peak_seen=max(peak_seen,max(map(abs,e)))
                variance_seen=max(variance_seen,sum(i*i*j for i,j in zip(e,law)))
                cases+=1
            require(peak_seen==S+max(i/j-2*i for i,j in zip(a,law)))
            require(variance_seen==sum(i*i/j for i,j in zip(a,law))-1)
            require(variance_seen>=S*S-1)
            require(peak_seen>=S+lo)
            if law==peak:require(peak_seen<=S+hi)
    print('Exact signed corners',cases)
    for path,new in [('sampling.csv','caps'),('planes.csv','geometric')]:
        grouped={}
        for row in csv.DictReader(Path(path).open()):
            k=(row['label'],row['blocks'])
            grouped.setdefault(k,{})[row['mode']]=float(row['stacked_mse'])
        cases=[v for v in grouped.values() if new in v]
        print(path,'stacked MSE better than uniform',sum(v[new]<v['uniform'] for v in cases),'of',len(cases))
if __name__=='__main__':run()
