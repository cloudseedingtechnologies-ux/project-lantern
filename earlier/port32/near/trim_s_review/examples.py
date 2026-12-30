"""Test-only forward construction using old physical fixtures and exact Fractions."""
from pathlib import Path
from fractions import Fraction as Q
from struct import iter_unpack
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'trim_safety')]
import fixtures, witness, low_marks, check_real
from fixtures import ROM, QUERIES, build, raw
from test_verify import WEIGHT


def paired():
    pairs=[k*q for k in range(1,129) for q in range(1,17)]
    idx={x:i for i,x in enumerate(sorted(set(pairs)))}
    out=b''.join(idx[t].to_bytes(2,'little') for t in pairs)
    for t in idx:
        for sign in (1,-1):
            out+=(WEIGHT[t]+sign*WEIGHT[-t]).to_bytes(32,'little')
    return out.ljust(69410,b'\0')+ROM[69410:]


def bits(fields,w):
    x=sum(int(f)<<(j*w) for j,f in enumerate(fields))
    return x.to_bytes((w*len(fields)+7)//8,'little')


def slim(data, force=False):
    """Direct forward calculation from physical raw rows. Does not use slim_ref."""
    port,trim=build(data)
    n,w,mask=port[:3]
    if not n:return trim,trim
    d0=trim[2]>>4
    flags=int.from_bytes(port[3:7],'little')
    a=4-mask.bit_count()
    stride=(18*a+7)//8
    ordinary=[]
    off=7
    for i in range(32-n):
        val=int.from_bytes(port[off:off+stride],'little')
        ordinary.extend((val>>(18*k))&0x3ffff for k in range(a))
        off+=stride
    omit=[(x&0x1ffff)==1 for x in ordinary]
    block=bits(omit,1)+bits([x>>17 for x in ordinary],1)
    block+=bits([x&0x1ffff for x,skip in zip(ordinary,omit,strict=True) if not skip],17)
    lengths=[]
    for i in range(a*n):
        field=port[off:off+w];off+=w
        lengths.append(fixtures.narrow(int.from_bytes(field,'little',signed=True)))
    m=len(lengths)
    d1=max(0,min(15,(13 if w<=13 else 42)-w,(505-len(block)-m-sum(lengths))//m))
    if d1<=d0 and not force:return trim,trim
    if not d1:raise ValueError('no room for forced sparse mode')
    values=bytearray([n+128,w,mask+(d1<<4)])+port[3:7]+block+bytes(lengths)
    keys,*cols=zip(*iter_unpack('<5h',data),strict=True)
    active=[v for j,v in enumerate(cols) if not mask>>j&1]
    digits=iter(lengths)
    f=(w+d1)*8-(5 if w<=13 else 6)
    for index,q in enumerate(QUERIES):
        if flags>>index&1:
            for x in fixtures.values_for(keys,active,q,w>=14):
                values.extend((x*2**f//1).to_bytes(next(digits)+d1,'little',signed=True))
    if len(values)>512:raise ArithmeticError('overflow')
    return trim,bytes(values).ljust(15872,b'\0')
