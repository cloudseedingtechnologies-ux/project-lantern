"""Balanced, dense, nearly zero-margin regime. Independent corner scan."""
from pathlib import Path
from math import isqrt
from random import Random
from collections import Counter,defaultdict
import json,sys
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'core'))
from gram import assess,split
from count import count
def generate(n,seed):
    rng=Random(seed)
    cols=[]
    for _ in range(64):
        v=[1]*(n//2)+[-1]*(n//2)
        rng.shuffle(v);cols.append(v)
    return list(zip(*cols))

def threshold(vecs):
    # Global complement negates this sum, so fix one bit at zero.
    x=[0]*64
    best=-1
    for k in range(1<<(len(vecs)-1)):
        if k:
            j=(k&-k).bit_length()-1
            if ((k^(k>>1))>>j)&1:x=[a+b for a,b in zip(x,vecs[j])]
            else:x=[a-b for a,b in zip(x,vecs[j])]
        score=sum(y*y for y in x)
        if score>best:best=score;witness=k^(k>>1)
    p=sum(sum(v[j] for i,v in enumerate(vecs) if witness>>i&1)**2 for j in range(64))
    if not best==p:raise ValueError('witness')
    return isqrt(best-1)+1,best,witness

def main():
    table=defaultdict(Counter)
    rows=[]
    for n in (8,12,16):
        for i in range(12):
            seed=92000+100*n+i
            dirs=generate(n,seed)
            t,peak,mask=threshold(dirs)
            for h in (t,t-1):
                pages=[(1,1,(0,)*64,h)]+[(0,1,v,0) for v in dirs]
                cert={str(d):assess(pages,d)['upper'] for d in [0,2,4]}
                cert['count']=count(pages)
                if min(cert.values())<4*(peak-h*h):raise ArithmeticError('bad upper')
                flags={k:w<=0 for k,w in cert.items()}
                flags['old']=split(pages)
                if h<t and any(flags.values()):raise ArithmeticError('false pass')
                table[str(n)+('_safe' if h==t else '_unsafe')].update(dict(n=1,**flags))
                rows.append(dict(n=n,seed=seed,H=h,maxnorm2=peak,witness=mask,uppers=cert,old=flags['old']))
    print(json.dumps(dict(table=table,rows=rows),indent=2,sort_keys=True))
if __name__=='__main__':main()
