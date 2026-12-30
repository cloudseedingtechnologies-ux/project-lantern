"""Synthetic BF16 feasibility pair adapted from ../codec_review/boundary.py.

Only the integer construction is used. This file does not run a reader.
"""
from bisect import bisect_right
from collections import Counter
from hashlib import sha256
from math import comb, factorial
from pathlib import Path
import os
import sys

assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
assert os.sched_getaffinity(0)=={1}
HERE=Path(__file__).resolve().parent
Q=1<<320
T=range(-128,129)
DEN=tuple(512**i*factorial(i) for i in range(81))
E={k:sum((Q*k**i)//d for i,d in enumerate(DEN)) for k in T}


def difference(p,h):
    return [b-a for a,b in zip(p+[0]*h,[0]*h+p)]


def exchange(p,h,a):
    # z^a (z^h-1) times the product of z^i-1 for 1 <= i < p.
    c=[1]
    for i in range(1,p):
        c=difference(c,i)
    c=difference(c,h)
    return record(a,c)


def record(a,c):
    assert -128<=a and a+len(c)-1<=128 and sum(c)==0
    d=sum(v*E[a+i] for i,v in enumerate(c))
    assert d>0
    return d,a,c


def ladder():
    options=[]
    for p in range(1,14):
        prefix=[1]
        for i in range(1,p):
            prefix=difference(prefix,i)
        for h in range(1,258-len(prefix)):
            c=difference(prefix,h)
            options.append(record(-(len(c)//2),c))
    options.sort()
    sizes=[x[0] for x in options]
    chosen=[]
    total=0
    while total<Q//100:
        d,a,c=options[bisect_right(sizes,total+sizes[0])-1]
        total+=d
        # Translate toward the target average, clipping the right edge.
        chosen.append(record(min(a+6,129-len(c)),c))
    return chosen


def numerator():
    rows=[]
    for j in range(14):
        v=4*(-1)**(13-j)*comb(13,j)
        m=(abs(v)+127)//128
        rows.extend((-55+j,0,*([(v+i)//m]*4)) for i in range(m))
    assert len(rows)==264
    return rows


def apply(counts,op):
    _,a,c=op
    result=Counter(counts)
    result.update({a+i:v for i,v in enumerate(c)})
    assert min(result.values())>=0 and sum(result.values())==sum(counts.values())
    return +result


def mass_pair(rows):
    chosen=ladder()
    N=sum(E[row[0]]*row[2] for row in rows)
    target=11*(N<<126)//10
    z=Counter()
    for _,a,c in chosen:
        z.update({a+i:-v for i,v in enumerate(c) if v<0})
    left=2048-len(rows)-sum(z.values())
    assert len(chosen)==85 and left==19
    start=sum(E[row[0]] for row in rows)+sum(count*E[k] for k,count in z.items())
    k=max(i for i in T if start+left*E[i]<=target)
    count,residual=divmod(target-start-left*E[k],E[k+1]-E[k])
    assert 0<=count<=left
    z[k]+=left-count
    z[k+1]+=count
    for op in reversed(chosen):
        if residual>=op[0]:
            z=apply(z,op)
            residual-=op[0]
    assert 0<=residual<chosen[0][0]
    # These two choices need no search at replay time. Their decrements
    # are paid from the nonnegative counts already present in the ladder.
    e14=exchange(14,28,-49)
    e15=exchange(15,1,-59)
    assert e14[0]<residual<e14[0]+e15[0]
    lo=apply(z,e14)
    hi=apply(lo,e15)
    assert lo.keys()==hi.keys() and sum((lo-hi).values())==41
    return lo,hi


def fixture():
    shared=numerator()
    lo,hi=mass_pair(shared)
    common=lo & hi
    for x,n in sorted(common.items()):
        # This signed cloud projects to zero column by column at q=(1,0).
        for j in range(n//2):
            v=(1,1+j%2,1+x%3,-1)
            shared.extend(((x,128-j,*v),(x,-128+j,*(-w for w in v))))
        if n%2:
            shared.append((x,128 if n==1 else 64,0,0,0,0))
    assert len(shared)==2007
    pair=[]
    for counts in (lo,hi):
        rest=[(x,128,0,0,0,0) for x,n in sorted((counts-common).items()) for _ in range(n)]
        rows=tuple(shared+rest)
        assert len(rows)==2048 and all(-128<=c<=128 for r in rows for c in r)
        pair.append(rows)
    return pair


def encode(rows):
    data=b''.join(sum((t+128)<<(9*i) for i,t in enumerate(row)).to_bytes(7,'little')
                  for row in rows)
    return data.ljust(20480,b'\0')


if __name__=='__main__':
    for label,rows in zip(("lower","upper"),fixture()):
        data=encode(rows)
        (HERE/(label+'.bin')).write_bytes(data)
        print(label,sha256(data).hexdigest())
