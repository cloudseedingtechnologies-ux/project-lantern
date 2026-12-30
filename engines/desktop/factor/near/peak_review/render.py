"""Test-only encoding by direct raw means and exhaustive choice of actual width."""
from fractions import Fraction as Q
from pathlib import Path
from functools import cache
from struct import iter_unpack
import sys,math
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'refill_review')]
import forward
from forward import hold,QUERIES,rom,sha
from fixtures import build
from fixture import values_for
from examples import bits


@cache
def step(j):
    # Direct independent Q499 constant enclosure, not a ROM prefix.
    x=Q(j,512)
    total=sum(x**i/math.factorial(i) for i in range(76))
    hi=total+2*x**76/math.factorial(76)
    a=total*(1<<499)//1
    hold(a==hi*(1<<499)//1,'Q499')
    return a


@cache
def power(j):
    a=[1<<499]
    for i in range(256):
        a.append(a[-1]*step(j)//(1<<499))
    return a


def values(keys,cols,q,hi):
    if not hi:return values_for(keys,cols,q,False)
    base=min(keys) if q>0 else max(keys)
    weights=[power(abs(q))[abs(k-base)] for k in keys]
    d=sum(weights)
    return [Q(sum(x*v for x,v in zip(weights,col,strict=True))<<126,d)for col in cols]


def candidates(xs,room,hi):
    upper=45 if hi else 13
    for w in reversed(range(1,upper+1)):
        f=8*w-(6 if hi else 5)
        numbers=[x*(1<<f)//1 for x in xs]
        if len(numbers)*w<=room:
            return w,False,b''.join(x.to_bytes(w,'little',signed=True)for x in numbers)
        lengths=[next(t for t in range(1,w+1) if -(1<<(8*t-1))<=x<(1<<(8*t-1))) for x in numbers]
        if len(numbers)+sum(lengths)<=room:
            out=bytes(lengths)
            out+=b''.join(x.to_bytes(t,'little',signed=True) for x,t in zip(numbers,lengths,strict=True))
            return w,True,out
    raise ArithmeticError('width')


def body(data,port,quick=False):
    n,_,mask=port[:3]
    if not n:return port[:512]
    a=4-mask.bit_count()
    stride=(18*a+7)//8
    stop=7+stride*(32-n)
    ordinary=port[7:stop]
    codes=[]
    for j in range(0,len(ordinary),stride):
        pack=int.from_bytes(ordinary[j:j+stride],'little')
        for i in range(a):codes.append(pack>>(18*i)&262143)
    mags=[x&131071 for x in codes]
    compact=bits([m==1 for m in mags],1)+bits([x>>17 for x in codes],1)
    compact+=bits([m for m in mags if m!=1],17)
    sparse=len(compact)<len(ordinary)
    selected=compact if sparse else ordinary
    room=505-len(selected)
    hi=not quick and room>=14*n*a
    k,*columns=zip(*iter_unpack('<5h',data),strict=True)
    live=[v for i,v in enumerate(columns) if not mask>>i&1]
    xs=[]
    flags=int.from_bytes(port[3:7],'little')
    for j,q in enumerate(QUERIES):
        if flags>>j&1:xs.extend(values(k,live,q,hi))
    w,var,payload=candidates(xs,room,hi)
    result=bytes([n+128*sparse+64*var,w,mask+16*hi])+port[3:7]+selected+payload
    hold(len(result)<=512,'overflow')
    return result.ljust(512,b'\0')


def four(data):
    p,_=build(data)
    _,full=forward.build(data)
    for quick in (False,True):
        page=body(data,p,quick)
        yield quick,False,page+bytes(15360)
        yield quick,True,page+full[512:]
