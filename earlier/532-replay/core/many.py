"""Designed, boundary-paired raw 64D experiments, no timing claims."""
from pathlib import Path
import sys,json,csv
from collections import Counter,defaultdict
from random import Random
from math import isqrt
from itertools import product
base=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(base/'core'),str(base/'stream')]
from gram import split,assess,prepare
from bands import bands
from stream import gate

def need(ok,msg):
    if not ok:raise ArithmeticError(msg)
def active(a):return (2*a,2*a,(-1,)*64,80)
def generate(n,kind,seed):
    rng=Random(seed)
    dirs=rng.sample(range(1,64),n)
    old=[]
    for i in range(n):
        l=rng.randrange(2)
        k=rng.choice((16,24,32,48,64))
        h=8*rng.choice((10,6,-2))
        sign=rng.choice((-1,1))
        if kind=='orth':
            x=tuple(sign*k*(-1)**((j&dirs[i]).bit_count()&1) for j in range(64))
        elif kind=='dense':
            x=tuple(rng.choice((k,-k)) for j in range(64))
        elif kind=='opposed' and i%2:
            x=tuple(-v if rng.randrange(12) else v for v in old[-1][2])
        elif kind=='cone':
            x=tuple(sign*k*(-1 if rng.randrange(10)==0 else 1) for j in range(64))
        else:x=tuple(rng.choice((k,-k)) for j in range(64))
        old.append((l,2,x,h))
    return old

def minimum_safe(omitted):
    # Traverse all corners in Gray order, updating the ORIGINAL vector
    # and ORIGINAL headroom rather than a quadratic interaction graph.
    n=len(omitted)
    X=[sum(l*x[j] for l,u,x,h in omitted) for j in range(64)]
    H=sum(l*h for l,u,x,h in omitted)
    step=[([k*(u-l) for k in x],h*(u-l)) for l,u,x,h in omitted]
    worst=0;witness=None;g=0
    for pos in range(1<<n):
        if pos:
            bit=pos&-pos
            k=bit.bit_length()-1
            g^=bit
            v,h=step[k]
            if g&bit:
                X=[a+b for a,b in zip(X,v)];H+=h
            else:
                X=[a-b for a,b in zip(X,v)];H-=h
        c=sum(v*v for v in X)
        r=sum(X)
        # Increasing A improves the norm margin by >=144 per step.
        def good(A):
            return H+160*A>=0 and c-4*r*A+256*A*A<=(H+160*A)**2
        if not good(worst):
            a=worst;b=max(1,a+1)
            while not good(b):b*=2
            while a+1<b:
                mid=(a+b)//2
                if good(mid):b=mid
                else:a=mid
            worst=b;witness=g
    if worst<2:return 1,witness
    w=[u if witness>>i&1 else l for i,(l,u,x,h) in enumerate(omitted)]
    for a,ok in ((worst,True),(worst-1,False)):
        h=160*a+sum(m*r[3] for m,r in zip(w,omitted))
        c=sum((sum(m*r[2][j] for m,r in zip(w,omitted))-2*a)**2 for j in range(64))
        need((h>=0 and c<=h*h)==ok,'bad witness')
    return worst,witness

def score(rows):
    data=prepare(rows)
    stream=gate(*data[0],data[1:])
    dyn=bands(rows)
    raw=assess(rows)
    zero=raw['verdict']=='PASS'
    depths=[zero]
    for depth in (2,4):
        if depths[-1]:depths.append(True)
        else:
            proof=assess(rows,depth)
            depths.append(proof['verdict']=='PASS')
    return dict(old=split(rows),stream=stream,gram0=zero,gram2=depths[1],gram4=depths[2],
                bands=dyn is not None and dyn['passed'],raw=raw.get('raw',1)<=0)

def main(path):
    cnt=Counter();table=defaultdict(Counter); kinds=defaultdict(Counter)
    file=path.open('x',newline='')
    writer=None
    for n,reps in [(3,48),(4,48),(8,48),(12,24),(16,6)]:
        for i,kind in enumerate(('orth','dense','opposed','cone')):
            for s in range(reps):
                seed=53200000+10000*n+100*i+s
                om=generate(n,kind,seed)
                a,w=minimum_safe(om)
                cnt['boxes']+=1
                cnt['oracle_corners']+=1<<n
                for what,A in (('outside',a-1),('edge',a),('room',a+(a+3)//4)):
                    if A==0:cnt['no_positive_lower_neighbor']+=1;continue
                    flags=score([active(A)]+om)
                    good=A>=a
                    need(not any(flags.values()) or good,'false positive')
                    if kind=='orth':need(flags['bands']==good,'orthogonality')
                    if n==3:need(flags['gram0']==good,'three')
                    cnt['tests']+=1
                    if not good:cnt['unsafe']+=1
                    union=flags['old'] or flags['stream'] or flags['bands'] or flags['gram4']
                    row=dict(n=n,kind=kind,seed=seed,A=A,first_safe=a,lower_failure_bits=w,group=what,
                             safe=int(good),**{k:int(v) for k,v in flags.items()},union=int(union))
                    if writer is None:
                        writer=csv.DictWriter(file,fieldnames=list(row),lineterminator='\n')
                        writer.writeheader()
                    writer.writerow(row)
                    f=dict(rows=1,**flags,union=union, old_plus_stream=flags['old'] or flags['stream'],
                           old_plus_gram=flags['old'] or flags['gram4'], extra=union and not flags['old'],
                           safe_held=good and not union)
                    for R in [table[(what,n)],table[(what,'all')],kinds[(what,kind)]]:R.update(f)
    file.close()
    fmt=lambda T:{k+'_'+str(j):dict(v) for (k,j),v in T.items()}
    print(json.dumps(dict(counts=dict(cnt),by_count=fmt(table),by_family=fmt(kinds)),indent=2,sort_keys=True))
if __name__=='__main__':main(Path(sys.argv[1]))
