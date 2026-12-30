"""Synthetic controls for the seven-bin BF16 model, independent of the tested reader."""
import hashlib, math
from fractions import Fraction as Q
from math import comb, gcd, lcm, prod
from physical import (trio,signed,need,Z,M,A,U,TMAX,compress)

def fifth(j):
    return (comb(5,j-1)*(-1)**(6-j) if j else 0)+(comb(5,j)*(-1)**(5-j) if j<6 else 0)

def threshold(d):
    r=[]
    for j in range(7):
        p=comb(6,j)
        r.extend(compress(j,d*p,[x*(10*p+fifth(j))for x in Z],-144))
    return r

def zero(no=False):
    w=[0x3f80 | (i%2<<15)for i in range(64)]
    if not no:return [[0,3,w,32768],[0,3,[x^32768 for x in w],32768]]
    return [[0,j,[x^(j%2<<15) for x in w],comb(6,j)] for j in range(7)]

def lows(ladder):
    if ladder:
        anchors=(0,1,2,3,126,127,128,129,253,254,255,256,257,383,511,512,
                  513,639,767,1023,2047,4095,8191,8192,8193,0x377f,0x37ff,0x3800,
                  0x3d7f,0x3eff,0x3f00,0x3f7f)
        return (anchors+anchors[::-1])
    odds=[1]*6+[9]*30+[11]*16+[13]*12
    need(sum(t*t for t in odds)==6400,'shell')
    return tuple(t//2 for t in odds)
def half(ladder,shift):
    low=lows(ladder)
    r=[]
    for j in range(7):
        p=comb(6,j)
        for inc in (0,1):
            words=[(i%2<<15)|v+inc for i,v in enumerate(low)]
            r.append([-144,j,words,32*p+(2*inc-1)*shift*fifth(j)])
    return r
def expected_half(ladder,shift,t):
    sign=(t>0)-(t<0)
    return tuple(signed((-1)**i*(v+int(sign*shift>0 or (not sign*shift and v%2)))) for i,v in enumerate(lows(ladder)))

def fixed():
    for delta in (-1,0,1):yield 'd12_%s'%delta,trio(delta)
    for d in (9,11):yield 'd5_%s'%d,threshold(d)
    for i,l in enumerate(('shell','ladder')):
        for j,shift in enumerate(('tie','split')):
            yield f'{l}_{shift}',half(bool(i),j)
    yield 'zero_max',zero()
    yield 'only_zero_at_origin',zero(True)

def target(tag,t):
    if tag.startswith('d12_'):
        sign=int(tag.split('_')[-1]) if t else 0
        return tuple(map(signed,Z)),sign,0,False
    if tag.startswith('d5_'):
        sign=((t>0)-(t<0))*(1 if tag.endswith('11') else -1)
        return tuple(map(signed,Z)),sign,0,False
    if tag.startswith(('shell_','ladder_')):
        ladder=tag.startswith('ladder')
        s=int(tag.endswith('split'))
        tie=not s*t
        return expected_half(ladder,s,t),int(ladder or not tie),64 if tie else 0,False
    if tag in ('zero_max','only_zero_at_origin'):
        nonzero=bool(t and tag!='zero_max')
        return (0,)*64,-int(nonzero),0,not nonzero
    raise ValueError(tag)

def places(slots):
    s={1,2,3,4,5,7,10,16,31,63,112,113,126,127,128,129,3822,3823,3824,4095,4096,4097,4175,4176,5457,TMAX}
    # Extremes among positive ticks and odd parts, including every reached order change.
    for b in sorted({q[2] for q in slots.values()}):
        region=[t for t,(_,_,size,_) in slots.items()if b==size]
        s.update([min(region),max(region),max(t for t in region if t%2)])
    for k in range(64,150):
        # One representative per dyadic exponent, including any gaps in the list.
        s.add(1<<(149-k))
    need(s<=slots.keys(),'placement outside')
    return sorted(s)
def outside(slots):
    hi=((1<<41)-1)//6
    s={4177,5459,10921,10923,hi-1,hi,hi+1,hi+2,TMAX-1,TMAX+1}
    # New odd stride bit sizes that do not appear in the certified list.
    for b in range(16,42):
        a=((1<<(b-1))+5)//6
        s.add(a|1)
    need(not s & slots.keys(),'outside mismatch')
    return sorted(s)

class Draw:
    def __init__(self,seed):
        self.seed=seed;self.n=0
    def __call__(self,m):
        need(type(m)==int and 1<=m<=1<<128,'draw range')
        self.n+=1
        return int.from_bytes(hashlib.sha256(self.seed+self.n.to_bytes(8,'big')).digest(),'big')%m

def mixed(seed,slots):
    draw=Draw(seed)
    pool=sorted(slots)
    for index in range(64):
        tick=pool[draw(len(pool))]
        if index%2:tick=-tick
        rows=[]
        for i in range(3+draw(12)):
            family=index%4
            e=-draw(145) if family in (0,3) else -135-draw(10)
            j=draw(7)
            k=draw(128) if family!=0 else draw(4000)
            c=k+1
            words=[]
            for lane in range(64):
                if family==0:v=draw(0x3f81)
                elif family==1:v=draw(10)
                elif family==2:v=draw(3)
                else:v=(0,0,0,0x3f80,0x3f7f,1,3,127,128,255)[draw(10)]
                words.append(v|(draw(2)<<15))
            rows.append([e,j,words,c])
        yield 'mixed%02d'%index,tick,rows

def repeated(a,k):
    # Partial fractions of 1 / prod_{r=0}^6 (z-r)^3 at the seven triple poles.
    x=Q(a,1<<k)
    vals=[]
    for j in range(7):
        recip=[Q(1,j-i) for i in range(7) if i!=j]
        vals.append(prod(recip)**3*((x-3*sum(recip))**2+3*sum(v*v for v in recip)))
    L=lcm(*(v.denominator for v in vals))
    ints=[int(L*v) for v in vals]
    g=gcd(*ints)
    return [x//g for x in ints]

def one(b):
    """Power of two 2^b, measured in minimum BF16 subnormal units."""
    need(0<=b<=133,'bit')
    return 1<<b if b<=7 else (b-6)<<7

def intense(a,k):
    # A radial equality with one extra, tiny, orthogonal numeral.
    # Its squared norm represents the strict side of the 10% test.
    p=repeated(a,k)
    rows=[]
    for j,v in enumerate(p):
        mass=0
        def add(h,c,w):
            if c:rows.append([h-144,j,[1,w]+[0]*62,c])
        n=abs(v);neg=32768 if v<0 else 0
        add(144,n>>277,neg|0x3f80);mass+=(n>>277)<<144
        for b in range(277):
            if n>>b&1:
                h=max(0,b-133)
                add(h,1,neg|one(b-h));mass+=1<<h
        unit=(mass+10*(1<<144)-1)//(10*(1<<144))
        r=10*(unit<<144)-mass
        add(144,r>>144,0)
        for h in range(144):
            if r>>h&1:add(h,1,0)
        rows.append([0,j,[0]*64,unit])
    need(0<sum(r[3] for r in rows)<=65536,'count')
    t=a<<(149-k)
    return t,rows,p
def contacts():
    for a,k in ((1,130),(1,133),(3,133),(7,133),(15,133),(21,133),(63,133),(127,133),
                (255,133),(511,133),(1023,133),(1279,133),(2001,133),(3823,133),(4177,133)):
        t,rows,p=intense(a,k)
        for sign in (1,-1):
            rr=rows if sign==1 else [[e,6-j,w,c] for e,j,w,c in rows]
            yield 'pole_%s_%s'%(a,k),sign*t,rr,p
