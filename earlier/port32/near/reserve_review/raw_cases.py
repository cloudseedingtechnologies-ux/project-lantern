"""Physical candidate-independent test-only construction. Exact unbounded Fractions."""
from pathlib import Path
from fractions import Fraction as F
from functools import cache
from struct import iter_unpack
import sys, math
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"trim_s_review")]
from examples import paired,slim,raw,witness,low_marks,check_real,fixtures,QUERIES
from check_real import hold, sha
from fixture import values_for
from proofs import cases as regular_cases


@cache
def constant(j):
    x=F(j,512)
    s=sum(x**i/math.factorial(i) for i in range(85))
    h=s+2*x**85/math.factorial(85)
    c=s*(1<<560)//1
    hold(c==h*(1<<560)//1,'constant')
    return c


@cache
def rom(kind):
    b=paired()
    if kind=='Extra338':return b
    take=b''.join(constant(j).to_bytes(71,'little')for j in range(1,17))
    return b[:65280]+take+b[66416:]


def end_of(packet):
    m,w,t=packet[:3]
    n=m&63
    a=4-(t&15).bit_count()
    mcount=n*a
    if m&128:
        num=(32-n)*a
        b=(num+7)//8
        small=sum(int(packet[7+i]).bit_count()for i in range(b))
        start=7+2*b+(17*(num-small)+7)//8
    else:
        start=7+(32-n)*((18*a+7)//8)
    return (start+(mcount*(1+(t>>4))+sum(packet[start:start+mcount]) if t>=16 else mcount*w))


def vals(keys,live,q):
    weights=[1<<560]
    for _ in range(max(keys)-min(keys)):
        weights.append((weights[-1]*constant(abs(q)))>>560)
    anchor=min(keys)if q>0 else max(keys)
    row=[weights[abs(k-anchor)]for k in keys]
    return [F(sum(v*w for v,w in zip(col,row,strict=True))<<126,sum(row))for col in live]


def serialize(data,prior,kind):
    n=prior[0]&63
    mask=prior[2]&15
    a=4-mask.bit_count()
    if n==0 or prior[1]+(prior[2]>>4)!=42:return prior
    pos=end_of(prior)
    flags=int.from_bytes(prior[3:7],'little')
    qs=[q for k,q in enumerate(QUERIES) if flags>>k&1]
    count=n*a
    r=min(10,(512-pos)//count)
    if not r or (kind=='Extra338' and max(map(abs,qs))>2):return prior
    rows=list(iter_unpack('<5h',data))
    keys,*columns=zip(*rows,strict=True)
    live=[v for i,v in enumerate(columns)if not mask>>i&1]
    msg=bytearray(prior[:pos])
    msg[0]+=64
    for q in qs:
        base=values_for(keys,live,q,True)
        if kind=='Extra338':
            for z in base:msg.append((z*(1<<338)//1)%256)
        else:
            bit=8*r-2
            for z,u in zip(base,vals(keys,live,q),strict=True):
                delta=(u*(1<<(330+bit))//1)-((z*(1<<330)//1)<<bit)
                msg.extend(delta.to_bytes(r,"little",signed=True))
    hold(len(msg)<=512,'fit')
    return bytes(msg).ljust(15872,b'\0')
