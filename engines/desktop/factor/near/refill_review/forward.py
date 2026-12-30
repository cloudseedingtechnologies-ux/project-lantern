"""Independent test-only serialization and physical controls. No candidate imports."""
import sys,math,struct
from pathlib import Path
from fractions import Fraction as Q
from functools import cache
from collections import Counter
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"reserve_review")]
from raw_cases import hold,sha,paired,slim,raw,check_real,QUERIES,serialize,rom as reserve_rom
from lens_edge import witness
from scan import poly,embed


@cache
def constant(j):
    x=Q(j,512)
    w=sum(x**i/math.factorial(i) for i in range(91))
    y=w+2*x**91/math.factorial(91)
    v=w*(1<<656)//1
    hold(y*(1<<656)//1==v,'constant')
    return v


@cache
def rom():
    t=paired()
    return t[:65280]+b''.join(constant(i).to_bytes(83,'little') for i in range(1,17))+t[66608:]


def table(data):
    cols=[[0]*5 for _ in range(257)]
    for k,*vals in struct.iter_unpack('<5h',data):
        for i,x in enumerate([1,*vals]):
            cols[k+128][i]+=x
    return cols


def build(data):
    _,root=slim(data)
    if not root[0]&63:return root,root
    out=bytearray(root[:512])
    for n,*v in table(data):
        if n>=255:out.extend([255,n%256,n//256])
        else:out.append(n)
        if n:
            b=n.bit_length()+8
            t=sum((x%(1<<b))<<(b*i) for i,x in enumerate(v))
            out.extend(t.to_bytes((4*b+7)//8,'little'))
    hold(len(out)<=512+1884,'payload')
    return root,bytes(out).ljust(15872,b'\0')


@cache
def weights(p):
    v=[1<<656]
    for j in range(256):
        v.append((v[-1]*constant(p))>>656)
    return v


def target(data,q):
    lst=weights(abs(q))
    rows=list(struct.iter_unpack('<5h',data))
    w=[lst[128+(k if q>0 else -k)]for k,*_ in rows]
    m=sum(w)
    return tuple((sum(a*b for a,b in zip(w,col,strict=True))<<624)//m
                 for col in list(zip(*rows,strict=True))[1:])


def split(groups):
    rows=[]
    for j,(n,*v) in enumerate(groups):
        hold(all(abs(x)<=128*n for x in v),'physical counts')
        for k in range(n):
            rows.append((j-128,*(x//n+int(k<x%n) for x in v)))
    hold(len(rows)==2048,'length')
    return raw(rows)


def maximum():
    # All 257 primary bytes occupied. Choose larger counts at heavier sums.
    rows=table(raw(witness(1)))
    ranked=sorted(range(257),key=lambda i:max(map(abs,rows[i][1:])),reverse=True)
    for j,i in enumerate(ranked):
        rows[i][0]=16 if j<85 else 4
    return split(rows)
