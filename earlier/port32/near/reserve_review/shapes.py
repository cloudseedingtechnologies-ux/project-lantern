"""Construct physical reserve payloads covering first, interior and maximal byte lengths."""
from pathlib import Path
import sys,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
from raw_cases import *
from scan import poly,embed
from lens_edge import witness as base
from test_verify import WEIGHT
from fixture import INC


def rows(shape):
    cols=[]
    for degree in shape:
        if degree==0:
            col=[v for k,v,*v2 in base(1)]
        else:
            col=[v//8+int(i<v%8) for v in embed(poly(degree)) for i in range(8)]
        cols.append(col)
    return raw([(i//8-128,*v,*([0]*(4-len(cols)))) for i,v in enumerate(zip(*cols,strict=True))])


def high(q):
    bins=[1<<480]
    for _ in range(255):
        bins.append((bins[-1]*INC)>>480)
    return bins if q>0 else bins[::-1]


def features(n):
    col=embed(poly(n))if n else [sum(x[1] for x in base(1)[i:i+8]) for i in range(0,2048,8)]
    omitted=length=0
    for q in QUERIES:
        if abs(q)==1:
            w=high(q)
            x=(sum(i*j for i,j in zip(col,w))<<352)//(8*sum(w))
            length+=fixtures.narrow(x)
        else:
            w=[WEIGHT[k*q] for k in range(-128,128)]
            v=abs(sum(i*j for i,j in zip(col,w)))
            omitted+=int(0<(v<<128)<8*sum(w))
    return omitted,length


def find():
    pairs={n:features(n)for n in [0,*range(19,42)]}
    cases={}
    for a,b,c in itertools.combinations_with_replacement(pairs,3):
        shape=(0,a,b,c)
        ones,lens=map(sum,zip(*(pairs[x] for x in shape)))
        spare=512-(37+(17*(120-ones)+7)//8+8+lens+104)
        if spare>=0:cases.setdefault(min(spare//8,10),shape)
    return cases


if __name__=='__main__':
    import json
    print(json.dumps(find(),sort_keys=True,indent=2))
