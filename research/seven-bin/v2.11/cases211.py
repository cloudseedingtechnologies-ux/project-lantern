"""Input construction only. Call cases(seed) with 32 bytes. Python 3.12."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from math import factorial, gcd, isqrt
from random import Random

A = 1 << 149
UNIT = 1 << 144
PLAN = (('pencil',256), ('wedge',192), ('horizon',192), ('normal',192),
        ('codim',160), ('matched',128), ('sphere',96), ('knots',80),
        ('ties',72), ('sparse',64))

# Centered moment null vectors, positive orientation of the first surviving term.
# For i >= 0, K[r][i] is the coefficient polynomial in ascending powers of t.
K = {
    20: ((-19600000,0,-2400000), (11221875,-3543750,1012500),
         (-1439424,498960,-64800), (17549,-4410,300)),
    19: ((0,-1600000,0), (2559375,-506250,337500),
         (-793296,289440,-43200), (16079,-4210,300)),
    13: ((0,4000), (-2625,2250), (-924,360), (-49,10)),
    12: ((4000,0), (-375,2250), (-1488,720), (-137,30)),
    10: ((0,0), (4125,2250), (-3072,2880), (-1053,270))
}

# T = u * 2**(149-k). Reuse magnitudes across distinct vectors.
DEEP = ((133,1),(132,1),(132,3),(131,1),(131,3),(130,5),(130,1),(129,3))
HIGH = ((129,1),(128,1),(128,3),(127,1),(126,5),(126,1),(125,3),(124,1),
        (123,1),(122,3),(121,1),(120,5),(119,1),(118,1),(116,3),(115,1))
LOW = ((114,1),(110,3),(105,5),(100,1),(95,3),(93,7),(90,1),(89,1))
SMALL = (1,2,3,5,7,11,13,15,16,17,18,23,29,31,32,33,47,63,64,65,127,
         255,257,321,322,1023,(1<<16)-1,(1<<34)-1,1<<34,(1<<34)+1,
         (1<<60)-1,1<<60)
BROAD = (1,17,33,255,1<<34,1<<60,(1<<60)+1,1<<104,1<<123,1<<145,
         A//7,A//3,A//2,A-1,A)


def _coeff(order,j):
    return tuple(-v if j<0 and (order+i)%2 else v
                 for i,v in enumerate(K[order][abs(j)]))


def _field(order,tick,raw=False):
    d = gcd(tick,A)
    u,b = tick//d, A//d
    m = len(K[order][0])-1
    F = [sum(v*u**i*b**(m-i) for i,v in enumerate(_coeff(order,j)))
         for j in range(-3,4)]
    if raw:
        return F
    g = gcd(*F)
    return [v//g for v in F]


def _tick(spec):
    k,u = spec
    return u << (149-k)


def _bf(v):
    a = abs(v)
    s = max(0,a.bit_length()-8)
    assert a <= 1<<133 and (a>>s)<<s == a
    return (32768 if v<0 else 0) | ((a>>s)+128*s)


def _read(w):
    a = w & 32767
    e,frac = divmod(a,128)
    value = ((128+frac)<<(e-1)) if e else frac
    return -value if w >= 32768 else value


def _paint(tick,rng,rows):
    """Sign symmetry, shared permutation, reflected bins, randomized row order."""
    p = list(range(64))
    rng.shuffle(p)
    bits = [rng.getrandbits(1)<<15 for _ in p]
    out = Counter()
    for e,j,words,m in rows:
        if not m:
            continue
        key = e,(j if tick>=0 else 6-j),tuple(words[i]^bits[i] if words[i] else 0 for i in p)
        out[key] += m
    result = [(e,j,list(w),m) for (e,j,w),m in out.items()]
    rng.shuffle(result)
    return result


def _words(v):
    assert len(v)<=64
    return [_bf(x) for x in v]+[0]*(64-len(v))


def _digits(values,rng,fixed):
    """Common radix slices. Clip the rounded leading byte, keeping its remainder."""
    r = max(0,max(abs(x).bit_length() for x in values)-8)
    x = values[:]
    while True:
        high = [max(-255,min(255,(a+((1<<r)>>1))>>r)) for a in x]
        if any(high):
            lo,hi = max(0,min(125,r-144)),min(125,r)
            shift = (hi if r<144 else lo) if fixed else rng.randint(lo,hi)
            power = r-shift
            yield min(0,power-144), _words([d<<shift for d in high]), 1<<max(0,power-144)
        x = [a-(d<<r) for a,d in zip(x,high)]
        if not r:
            assert not any(x)
            break
        r = max(0,r-8)


def _fill(mass):
    """Return an exact positive count representation of the spare mass."""
    assert mass>=0
    q,low = divmod(mass,UNIT)
    if q:
        yield 0,q
    e = -144
    while low:
        if low % 16:
            yield e,low%16
        low >>= 4
        e += 4


def _pack(rng,tick,base,s,fields,audit,desired=None):
    """N_j = (base/s) D_j + sum_l field_l[j] direction_l, exactly."""
    n = len(base)
    assert s in (2,9,11) and all(len(v)==n and len(f)==7 for f,v in fields)
    zeros,anchor = [0]*64,_words(base)
    rows = []
    for j in range(7):
        values = [sum(f[j]*v[i] for f,v in fields) for i in range(n)]
        payload = list(_digits(values,rng,desired is not None))
        used = sum(c<<(e+144) for e,w,c in payload)
        if desired is None:
            cap = 289 if s==2 else 286
            assert max(abs(x).bit_length() for x in values)<=cap
            extra = (rng.randint(31,312 if s==2 else 140)<<144) + (rng.randint(3,47)<<rng.randrange(144))
        else:
            extra = desired[j]-used
        payload.extend((e,zeros,c) for e,c in _fill(extra))
        mirrors = Counter()
        for e,w,c in payload:
            rows.append((e,j,w,c))
            mirrors[e] += c
        for e,c in mirrors.items():
            rows.append((e,j,anchor,c))
            if s>2:
                rows.append((e,j,zeros,(s-2)*c))
        if audit:
            z = [0]*64
            d = 0
            for e,b,w,c in rows:
                if j==b:
                    m = c<<(144+e)
                    d += m
                    for i,u in enumerate(w):
                        z[i] += m*_read(u)
            assert d==s*(used+extra)
            assert z==[b*(used+extra)+x for b,x in zip(base,values)]+[0]*(64-n)
    return _paint(tick,rng,rows)


def _half(rng,delta):
    n = rng.choice((4,8,12,16,24,32,48))
    odds = [rng.randrange(1,10,2) for _ in range(n)]
    base = odds+[2]*4
    rest = (100*n-sum(x*x for x in base))//4 + delta
    while rest:
        r = isqrt(rest)
        base.append(2*r)
        rest -= r*r
    assert sum(b*b for b in base)==100*n+4*delta and len(base)<=64
    return base,n


def _chart(rng):
    z = [1]*5+[rng.randint(0,4) for _ in range(rng.randint(1,59))]
    return [10*q for q in z]


def _direction(base,*entries):
    d = [0]*len(base)
    for i,q in entries:
        d[i] += q
    return d


def _amp(rng,F,bits):
    spare = bits-max(abs(x).bit_length() for x in F)
    assert spare>=0
    q = rng.randint(1,(1<<min(6,spare))-1) if spare else 1
    s = max(0,spare-q.bit_length())
    s -= rng.randint(0,min(12,s))
    return [x*q<<s for x in F]


def _half_fields(rng,name,h):
    short = h%4==0
    if short:
        t = SMALL[(h//4)%len(SMALL)]
        a,b = 13,12
    else:
        pool = {'pencil':DEEP+HIGH[:8], 'wedge':HIGH+LOW, 'horizon':HIGH}[name]
        t = _tick(pool[(h-1-h//4)%len(pool)])
        a,b = 20,19
    F,G = _field(a,t),_field(b,t)
    delta = (0,1,0,-1,0,0,1,-1)[(h//4)%8] if name!='horizon' else 0
    base,n = _half(rng,delta)
    v,w = [0]*len(base),[0]*len(base)
    if name=='pencil':
        for j in rng.sample(range(n),rng.randint(1,n)):
            v[j] = rng.choice((-1,1))
        return t,base,2,[(_amp(rng,F,289),v)]
    if name=='wedge':
        for j in range(n):
            v[j],w[j] = rng.randint(-3,3),rng.randint(-3,3)
        v[:4],w[:4] = [1,0,3,-2],[0,-1,-1,-2]
        for j in range(n,n+3):
            v[j],w[j] = rng.randint(-5,5),rng.randint(-5,5)
        return t,base,2,[(_amp(rng,F,285),v),(_amp(rng,G,285),w)]
    u,p,q = (rng.choice((-1,1)) for _ in range(3))
    v[0],v[1],w[0],w[2] = u,p,u,q
    v[n] = -(200+base[0]*u+base[1]*p)//2
    w[n+1] = -(200+base[0]*u+base[2]*q)//2
    v[n+2],w[n+2] = rng.choice((-3,-2,1,2)),rng.choice((-2,-1,1,2))
    # Split the shared anchor's component off again to keep both tangencies.
    v[n] -= v[n+2]
    w[n+1] -= w[n+2]
    v[n+3] = (0,-1,0,1)[(h//4)%4]
    return t,base,2,[(_amp(rng,F,282),v),(_amp(rng,G,282),w)]


def _chart_fields(rng,name,h):
    if h%5==0:
        t = SMALL[(h//5+7)%len(SMALL)]
        a,b,c = 13,12,10
    else:
        pool = DEEP[3:]+HIGH[:11]
        t = _tick(pool[(h-1-h//5)%len(pool)])
        a,b,c = 20,19,13
    base = _chart(rng)
    s = rng.choice((9,11))
    v = _direction(base,(0,1),(1,-1))
    w = _direction(base,(0,1),(2,-1))
    u = _direction(base,(1,1),(3,-1))
    if name=='normal':
        v[1] = 0
        if (h//5)%2:
            v[0] = -1
    fields = [(_amp(rng,_field(a,t),285),v),(_amp(rng,_field(b,t),284),w)]
    if (h//5)%3==1:
        fields.append((_amp(rng,_field(c,t),280),u))
    return t,base,s,fields


def _matched(rng,h):
    pool = ((126,1),(125,1),(125,3),(124,1),(123,1),(122,3),(120,5),(116,3))
    t = _tick(pool[h%8])
    base = _chart(rng)
    v = _direction(base,(0,1),(1,-1))
    w = _direction(base,(0,1),(2,1),(3,-1))
    fields = [([x<<70 for x in _field(10,t,True)],v),
              ([323*x for x in _field(20,t,True)],w)]
    m3 = rng.randint(23,45)
    m2 = rng.randint(72,125)
    m1 = 1287-4*m2-9*m3
    m0 = 3861-2*(m1+m2+m3)
    m = [m3,m2,m1,m0,m1,m2,m3]
    u = (0,1,-1,0,0,0,0,0)[h//8]
    v2 = (0,0,0,1,-1,0,0,0)[h//8]
    m[2] += v2
    m[3] -= u+2*v2
    m[4] += u+v2
    target = [a*UNIT+(b<<19) for a,b in zip(m,(2,-5,2,2,2,-5,2))]
    assert sum(target)==3861*UNIT
    assert sum((j-3)*d for j,d in enumerate(target))==u*UNIT
    assert sum((j-3)**2*d for j,d in enumerate(target))==(2574+u+2*v2)*UNIT
    return t,base,11,fields,target


def _mul(a,b):
    f = [0]*(len(a)+len(b)-1)
    for i,x in enumerate(a):
        for j,y in enumerate(b):
            f[i+j] += x*y
    return f


def _sphere(rng,h):
    base = _chart(rng)
    t = (1,3,16,17,31,33,127,255,1<<34,1<<60,1<<104,1<<123,1<<140,1<<145,A//8,A//4)[h%16]
    S = rng.choice(((3,3,3,3),(2,3,3,3),(3,2,3,2),(3,4,3,4),(2,4,3,3),(3,3,2,3)))
    p = rng.choice((-1,0,1))
    delta = (0,-1,1)[h//16]
    V = _direction(base,(0,1),(1,-1))
    W = _direction(base,({1:0,-1:1,0:2}[p],1))
    U = [-1,3,-3,1]
    f,g,q = _mul(U,S),_mul(U,U),_mul(S,S)
    mass = [9*(2*a+2*p*b+c)+delta*c for a,b,c in zip(q,f,g)]
    rows = []
    for j in range(7):
        y = [20*(f[j]*v+g[j]*w) for v,w in zip(V,W)]
        # Split into signed bytes without changing the target mass.
        parts = []
        rem = y[:]
        while any(rem):
            chunk = [max(-255,min(255,x)) for x in rem]
            parts.append((0,_words(chunk),1))
            rem = [x-d for x,d in zip(rem,chunk)]
        assert all(sum(_read(w[i])*c for _,w,c in parts)==x for i,x in enumerate(y))
        left = mass[j]-sum(c for _,w,c in parts)
        assert left>=0
        rows.extend((0,j,w,c) for _,w,c in parts)
        rows.append((0,j,_words(base),mass[j]))
        rows.append((0,j,[0]*64,left+9*mass[j]))
    return t,rows


def _knots(rng,h):
    t = BROAD[h%len(BROAD)]
    lows = [0,1,126,127,128,254,255,256,257,0x3f7f,0x3e7f,0x3f00]
    lows += [128*rng.randint(3,125)+rng.choice((0,1,126,127)) for _ in range(rng.randint(5,52))]
    rng.shuffle(lows)
    powers = [rng.choice(((1,1,1,1,1,1),(2,1,2,1),(3,2,1),(3,3),(4,2),(5,1))) for _ in lows]
    diffs = []
    for i,steps in enumerate(powers):
        p = [rng.choice((-7,-5,3,5,7)) if i%5 else 0]
        for d in steps:
            p = _mul(p,[-1]+[0]*(d-1)+[1])
        diffs.append(p)
    rows = []
    e = rng.randint(-144,0)
    for j in range(7):
        m = rng.randint(1101,3576)
        upper = [m+f[j] for f in diffs]
        cuts = sorted({0,2*m,*upper})
        for lo,hi in zip(cuts,cuts[1:]):
            w = [a+int(lo<u) for a,u in zip(lows,upper)]+[0]*(64-len(lows))
            rows.append((e,j,w,hi-lo))
    return t,rows


def _ties(rng,h):
    if h%6<3:
        base,n = _half(rng,(0,-1,1)[h%6])
        s = 2
    elif h%6==3:
        base,s = [0]*64,2
    else:
        base,s = _chart(rng),rng.choice((9,11))
    fields = []
    for _ in range(3):
        a = [rng.randint(-3000,3000) for _ in range(6)]
        r = rng.randint(0,262)
        fields.append(([(x-y)<<r for x,y in zip(a+[0],[0]+a)],
                       [rng.randint(-4,4) for _ in base]))
    return 0,base,s,fields


def _sparse(rng,h):
    t = BROAD[(h+5)%len(BROAD)] if h%2 else rng.randint(1,A)
    rows = []
    use = rng.sample(range(7),rng.randint(2,6))
    for j in use:
        e = rng.choice((-144,-143,-83,-49,-12,-7,-1,0))
        for _ in range(rng.randint(2,6)):
            y = [0]*64
            for i in rng.sample(range(64),rng.randint(2,23)):
                y[i] = rng.randint(-35,35)
            m = rng.randint(96,800)
            z = [-x for x in y]
            i = rng.randrange(64)
            z[i] += rng.choice((-1,1))
            rows.append((e,j,_words(y),m))
            rows.append((e,j,_words(z),m+rng.randint(-2,2)))
    return t,rows


def _cases(seed,audit):
    if type(seed) is not bytes or len(seed)!=32:
        raise ValueError('expected 32 bytes')
    for name,count in PLAN:
        for i in range(count):
            tag = f'{name}-{i:04d}'
            key = sha256(b'Lantern blind 211 input v1\0'+seed+tag.encode('ascii')).digest()
            rng = Random(int.from_bytes(key,'big'))
            h,sign = i//2,(-1 if i%2 else 1)
            if name in ('knots','sparse','sphere'):
                t,rows = {'knots':_knots,'sparse':_sparse,'sphere':_sphere}[name](rng,h)
                rows = _paint(sign*t,rng,rows)
            else:
                target = None
                if name=='matched':
                    t,base,s,fields,target = _matched(rng,h)
                elif name=='ties':
                    t,base,s,fields = _ties(rng,h)
                elif name in ('pencil','wedge','horizon'):
                    t,base,s,fields = _half_fields(rng,name,h)
                else:
                    t,base,s,fields = _chart_fields(rng,name,h)
                rows = _pack(rng,sign*t,base,s,fields,audit,target)
            assert 1<=sum(r[3] for r in rows)<=65536
            yield name,tag,sign*t,rows


def cases(seed:bytes):
    """Yield family, unique serial, signed tick and compressed rows in order."""
    yield from _cases(seed,False)


def validate():
    """Input-only structural check, on one disjoint development seed."""
    for r in K:
        for m in range(r+1):
            v = sum(Fraction(a*j**(m-i),factorial(m-i))
                    for j in range(-3,4) for i,a in enumerate(_coeff(r,j)) if i<=m)
            assert (v>0 if m==r else v==0)
    serials,raw,banks,ticks = set(),set(),set(),set()
    sizes,masses = [],[]
    seed = sha256(b'211 private construction test seed, excluded from trial').digest()
    for fam,tag,t,rows in _cases(seed,True):
        assert tag not in serials and type(t) is int and abs(t)<=A
        serials.add(tag)
        ticks.add(abs(t))
        sizes.append(len(rows))
        masses.append(sum(m for e,j,w,m in rows))
        bank = [[0]*65 for _ in range(7)]
        for e,j,w,m in rows:
            assert all(type(v) is int for v in (e,j,m))
            assert -144<=e<=0 and 0<=j<=6 and 1<=m<=65536
            assert type(w) is list and len(w)==64
            b = bank[j if t>=0 else 6-j]
            c = m<<(144+e)
            b[0] += c
            for k,q in enumerate(w,1):
                assert type(q) is int and 0<=q<=65535 and (q&32767)<=0x3f80
                assert _bf(_read(q))==q
                b[k] += _read(q)*c
        for collection,item in ((raw,(t,sorted(rows))),(banks,bank)):
            d = sha256(repr(item).encode('ascii')).digest()
            assert d not in collection
            collection.add(d)
    assert len(serials)==sum(n for name,n in PLAN)
    print('Requests, distinct absolute ticks',len(serials),len(ticks))
    for name,values in [('Rows',sizes),('Tokens',masses)]:
        print(name,'min, upper median, max, sum',min(values),sorted(values)[len(values)//2],max(values),sum(values))
