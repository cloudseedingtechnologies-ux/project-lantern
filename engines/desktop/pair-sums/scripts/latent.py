"""Independent input builder, exact BF16 and polynomial arithmetic. No decisions or dense data."""
import random, math, itertools, json, functools
from fractions import Fraction as F
from pathlib import Path
from intake import need,sha
S=1<<133
C=1<<85
K=99*S
E=1+(C*32*3**31-1)//(math.factorial(31)*29)+1
need(E==3206557,'Taylor tail')
FAMILIES=('coherent','signed','paired')
MAIN=(22091,22092,22093)
LADDER=(0,1,2,4,8,16,32,48,64,96,128,160,192,256,320,384,448,480,504,511,512)
def levels(n):return sorted(set([x for x in LADDER if x<=n]+[n-1,n]))
def rows(f,seed,mixed=False):
    rng=random.Random(seed);items=[]
    for i in range(512):
        a=tuple(rng.randint(-8,8) for _ in range(3)); b=[0]*61
        if mixed:
            for j in rng.sample(range(61),4):b[j]=rng.choice((-1,1))
        elif i<61:b[i]=rng.choice((-4,4))
        elif i<64:a=tuple(8 if j==i-61 else 0 for j in range(3))
        else:
            for _ in range(rng.choice((1,2,3,4))):
                j=rng.randrange(61); b[j]+=rng.choice((-1,1))
        v=[rng.randint(-16,16) for _ in range(64)]
        if f==0:v=[rng.randint(-9,9)+5*(-1 if j%2 else 1) for j in range(64)]
        if mixed and i in (1,3):
            a=tuple(-x for x in items[-1][0]);b=[-x for x in items[-1][1]]
        if f==2 and i%2:
            v=[-x for x in items[-1][2]]
            if i>=(4 if mixed else 64):
                a=tuple(max(-8,min(8,x+rng.choice((-1,0,0,1)))) for x in items[-1][0])
                if not mixed:v[i%64]=min(16,v[i%64]+1)
        items.append((a,tuple(b),tuple(v)))
    return items
def queries(prefix,off):
    rng=random.Random(2209400+1000*off+prefix[2])
    for draw in range(6):
        u=[1,1,2];rng.shuffle(u)
        u=tuple(x*rng.choice((-1,1)) for x in u)
        d=tuple(rng.randint(-4,4) for _ in range(61))
        for t in (1,2):
            for g in (0,1,2,4,8,16):
                yield prefix+(draw,t,g),tuple(t*x for x in u),d
def blocks(kind,additional=None):
    if kind=='main':
        for batch in ('initial','plain','two_cell'):
            for i,name in enumerate(FAMILIES):
                challenge=batch!='initial'
                rs=rows(i,923371+i if challenge else MAIN[i],challenge)
                for h in ((128,512) if challenge else (64,128,256,512)):
                    key=(batch,name,h)
                    yield key,[(*r,256 if batch=='two_cell' and j<2 else 1) for j,r in enumerate(rs[:h])],list(queries(key,i+9*challenge))
    else:
        specs=([dict(family='paired',row_seed=23301+j,query_offset=230+j,shuffle_seed=23401+j) for j in range(4)]
            if kind=='sensitivity' else additional)
        need(kind in ('sensitivity','extension','stress') and specs,'seeds')
        for d in specs:
            seed=d['row_seed'];base=rows(FAMILIES.index(d['family']),seed)
            for order in ('original','permuted'):
                rs=list(base)
                if order=='permuted':random.Random(d['shuffle_seed']).shuffle(rs)
                key=(order,seed,512)
                yield key,[(*r,1) for r in rs],list(queries(key,d['query_offset']))
def key_el(x):
    a,b=x
    return a,tuple((j,t) for j,t in enumerate(b) if t)
def coeffs(folder):
    raw=(folder/'v22/poly.json').read_bytes()
    need(sha(raw)=='7c0d7ca025af113a381b60e1b8f2f6c72247cc8217d4b3cdf345e517c462f783','polynomial pin')
    return {(r['radius'],r['degree']):r['coefficients_Q32'] for r in json.loads(raw)['polynomials']}
def dot(a,b):
    need(len(a)==len(b),'dot dimension')
    return sum(x*y for x,y in zip(a,b))
def sq(a):return sum(x*x for x in a)
def ceilroot(x):
    y=math.isqrt(x)
    return y+(y*y<x)
def cast(a,d):
    """One nearest-even step on the exact quotient. Return integer multiples of 2^-133."""
    need(d>0,'denominator')
    if not a:return 0
    sign=-1 if a<0 else 1
    num=abs(a)<<133
    unit=1<<max(0,(num//d).bit_length()-8)
    q,r=divmod(num,d*unit)
    rounded=(q+(r*2>d*unit or (r*2==d*unit and q%2==1)))*unit
    need(rounded<=255<<253,'outside BF16')
    return sign*rounded
def word(z):
    b=abs(z);e=max(0,b.bit_length()-8)
    need(b<=255<<253 and b%(1<<e)==0,'BF16 grid')
    return (int(z<0)<<15)+(e<<7)+(b>>e)
def payload(z):
    need(len(z)==64,'output dimension')
    return ''.join('%04x'%word(v) for v in z)
def unword(w):
    e=(w&32767)>>7
    need(e<255,'nonfinite BF16')
    return (-1 if w&32768 else 1)*((w&127)+(128 if e else 0))*(1<<max(e-1,0))
def readhex(s):
    need(len(s)==256 and s==s.lower(),'length or case')
    z=tuple(unword(int(s[i:i+4],16)) for i in range(0,256,4))
    need(s==payload(z),'encoding')
    return z
@functools.lru_cache(None)
def expgrid(i):
    need(type(i) is int and -768<=i<=768,'score')
    # 30! 256^30 * T30(i/256), evaluated from the highest power down.
    y=1;f=1
    for t in range(30,0,-1):
        f*=256*t
        y=y*i+f
    return (y*C)//f
@functools.lru_cache(None)
def tangent(i):
    # Bound exp(i/64)-1-i/64 by direct alternating or positive series.
    need(abs(i)<=64,'axis')
    x=F(i,64)
    a=term=F(1)
    for j in range(1,47):term=term*x/j;a+=term
    err=2*abs(term*x/47)
    lo=(a-err-1-x)*(1<<20);hi=(a+err-1-x)*(1<<20)
    need(lo//1==hi//1,'ambiguous axis')
    return lo//1
def kernel(c,u):
    m=len(c)-1
    return [c[sum(p)]*math.factorial(sum(p))*32**(m-sum(p))*math.prod(x**a for x,a in zip(u,p))
            //math.prod(math.factorial(x) for x in p) for p in powers(m)]
@functools.lru_cache(None)
def powers(m):return [p for p in itertools.product(range(m+1),repeat=3) if sum(p)<=m]
def mono(a,deg):
    x,y,z=a
    return [x**i*y**j*z**k for i,j,k in powers(deg)]
def scalar_poly(c,x):
    y=0
    for j,t in enumerate(reversed(c)): y=y*x+t*(32**j)
    return y
def lift(sparse):
    vals=[]
    for j,x in sparse:
        vals.append((j,x))
        vals.append((j+(61 if x>0 else 122),abs(x)*(2 if abs(x)==4 else 1)))
    return vals
def axis(g,d):
    return [g*x*(1<<15) for x in d]+[tangent(g*x) for x in d]+[tangent(-g*x) for x in d]
def pair_slots(keys,rule,weights):
    counts={}
    for (_,s),m in zip(keys,weights):
        for (i,x),(j,y) in itertools.combinations(s,2):
            counts[i,j]=counts.get((i,j),0)+m*abs(x*y)
    order=list(counts) if rule=='first' else sorted(counts,key=lambda k:(-counts[k],k))
    return {k:idx for idx,k in enumerate(order[:64])}
