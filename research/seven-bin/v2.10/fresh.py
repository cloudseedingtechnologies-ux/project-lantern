"""Lantern blind stress inputs. Only integer and rational input construction."""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from math import comb, factorial, gcd, isqrt, lcm
from random import Random

A = 1 << 149
ONE = 0x3f80
_VERIFY_PACK = False


@lru_cache(maxsize=512)
def spine(mult, h):
    """Primitive integer coefficients for the residues of h(z) exp(tz) / Q(z)."""
    rows = []
    for j, n in enumerate(mult):
        # Truncate the regular factor at the pole, in powers of (z-j).
        p = [Fraction(sum(v*comb(i,r)*j**(i-r)
                          for i,v in enumerate(h) if i >= r)) for r in range(n)]
        for k, m in enumerate(mult):
            if k == j or not m:
                continue
            q = [Fraction((-1)**r * comb(m+r-1,r), (j-k)**(m+r)) for r in range(n)]
            p = [sum(p[i]*q[r-i] for i in range(r+1)) for r in range(n)]
        rows.append([v/factorial(i) for i,v in enumerate(reversed(p))])
    scale = lcm(*(v.denominator for row in rows for v in row))
    common = gcd(*(int(v*scale) for row in rows for v in row))
    return tuple(tuple(int(v*scale)//common for v in row) for row in rows)


def raw(mult, h, tick):
    # Homogenize at tick/A in reduced form.
    u, d = tick // gcd(tick,A), A // gcd(tick,A)
    deg = max(mult)-1
    out = [sum(v*(u**i)*(d**(deg-i)) for i,v in enumerate(row))
           for row in spine(mult,h)]
    common = gcd(*out)
    return [v//common for v in out]


def polynomial(mult, h, tick, rng, cap):
    out = raw(mult,h,tick)
    # A small odd factor and a binary shift vary the amplitude without filling
    # the large gaps between homogeneous terms.
    space = cap-max(abs(v).bit_length() for v in out)
    assert space >= 0, (mult,h,tick,cap,space)
    factor = rng.randrange(1, 1 << max(1,min(5, space)), 2)
    shift = max(0, space - factor.bit_length())
    shift -= rng.randrange(min(shift+1,32))
    return [v*factor*(1<<shift) for v in out]


def bf(v):
    """Exact scaled integer to BF16 word, no rounding."""
    x = abs(v)
    e = max(0,x.bit_length()-8)
    assert x <= (1<<133) and (x >> e) << e == x
    return ((x >> e) + (e << 7)) | (0x8000 if v < 0 else 0)


def pieces(x):
    """Balanced odd digits with at most eight significant bits."""
    while x:
        e = (x & -x).bit_length()-1
        u = x >> e
        if abs(u) <= 255:
            yield u,e
            break
        a = u % 512
        a -= 512 if a >= 256 else 0
        yield a,e
        x -= a << e


def pack(tick, base, fields, rng):
    """base is twice the target center, fields are (polynomial, direction)."""
    n = len(base)
    assert n <= 64 and all(len(direction) == n for f,direction in fields)
    bwords = [bf(q) for q in base] + [0]*(64-n)
    order = list(range(64))
    rng.shuffle(order)
    sign = [rng.choice((0,32768)) for _ in order]
    def paint(w):
        return [w[i]^sign[i] if w[i] else 0 for i in order]
    bwords = paint(bwords)
    rows = []
    for b in range(7):
        slope = b if tick>=0 else 6-b
        payload = Counter()
        ballast = rng.randrange(96,697)
        payload[144,(0,)*64] = ballast
        mirror = Counter({144:ballast})
        for f,vec in fields:
            top = max(abs(v).bit_length()-1 for v in vec)
            assert all(not v or abs(v)&(abs(v)-1)==0 for v in vec)
            for digit,r in pieces(f[b]):
                last = r + abs(digit).bit_length()-1+top
                e = next(v for v in (0,96,128,144,r) if v<=r and last-v<=132)
                assert e<=144
                row = [bf(digit*v << (r-e)) for v in vec]+[0]*(64-n)
                payload[e,tuple(paint(row))] += 1
                mirror[e] += 1
        for (e,w),count in sorted(payload.items()):
            rows.append((e-144,slope,list(w),count))
        for e,count in sorted(mirror.items()):
            rows.append((e-144,slope,bwords.copy(),count))
    if _VERIFY_PACK:
        for b in range(7):
            target = [sum(f[b]*v[i] for f,v in fields) for i in range(n)] + [0]*(64-n)
            reconstructed = [0]*64
            for e,s,w,c in rows:
                if s != (b if tick>=0 else 6-b):
                    continue
                weight = c << (144+e)
                for i,value in enumerate(w):
                    reconstructed[i] += weight*(2*decode(value)-decode(bwords[i]))
            assert reconstructed == [(-2 if sign[i] else 2)*target[i] for i in order]
    return rows


def surface(rng, mode):
    # Four half-integers contribute an integral squared length.
    n = rng.choice((4,4,8,12,16))
    while True:
        odds = [rng.randrange(1,16,2) for _ in range(n)]
        spare = (100*n - sum(v*v for v in odds)) // 4
        if spare >= 12:
            break
    # Nine unit anchors are reserved for tangent and transverse directions.
    base = odds + [2]*9
    spare += {'inside':1,'outside':-1}.get(mode,0) - 9
    while spare:
        a = rng.randint(max(1,isqrt(spare)-2),isqrt(spare))
        spare -= a*a
        base.append(2*a)
    vec = [0]*len(base)
    if mode in ('graze','inward','outward'):
        vec[0],vec[1] = rng.choice((-1,1)),rng.choice((-1,1))
        k = (200+odds[0]*vec[0]+odds[1]*vec[1])//2
        for i in range(8):
            vec[n+i] = -((1<<i)&k)
        vec[n+8] = {'graze':0,'inward':1,'outward':-1}[mode]
    else:
        for i in range(rng.choice((1,2,n//2,n))):
            vec[i] = rng.choice((1,-1,2,-2,4,-4))
    return base,vec


def numerator(rng,slot):
    if slot in (0,1,2,6):
        return (1,)
    if slot in (3,4):
        return (rng.randint(0,11),rng.randrange(1,12,2))
    return (rng.randint(1,13),rng.randint(0,9),rng.randint(1,5))


def build(rng,name,i):
    direction = (1,-1)[i%2]
    slot = (i//2)%8
    h = numerator(rng,slot)
    mode = ('exact','outside','exact','inside','exact','outside','exact','outside')[(i//16+i%2)%8]
    if name == 'double':
        ticks = (1,2,3,5,7,9,11,12,13,14,15,16,17,18,19,20,
                 21,23,25,27,29,31,32,33,47,63,64,65,127,255,256,257)
        tick = ticks[(i//2 + i//64*7) % len(ticks)]
        mult = (2,)*7
    elif name == 'triple':
        k = rng.randint(99,121)
        tick = rng.randrange(1,34,2) << (149-k)
        mult = (3,)*7
    elif name == 'mixed':
        m = rng.choice((2,3,4,5))
        k = rng.randint(*{2:(32,145),3:(29,118),4:(32,74),5:(19,50)}[m])
        tick = rng.randrange(1,32,2) << (149-k)
        mult = [m]*7
        for j in rng.sample(range(7),rng.choice((1,2,3))):
            mult[j] = rng.randrange(m)
        mult = tuple(mult)
    elif name == 'contact':
        k = rng.randint(73,111)
        tick = rng.randrange(1,128,2) << (149-k)
        mult = (2,)*7
        mode = ('graze','inward','outward')[(i//2)%3]
    elif name == 'cross':
        k = rng.randint(47,149)
        tick = rng.randrange(1, min(63,1 << (149-k))+1,2) << (149-k)
        mult = (2,)*7
    elif name == 'far':
        k = rng.choice((6,9,15,22,29))
        tick = rng.randrange(1,1<<k,2) << (149-k)
        if i < 8:
            tick = (1<<149) if i<4 else (1<<148)
        mult = (2,)*7
    else:
        raise ValueError(name)
    base,vec = surface(rng,mode)
    cap = 139 if name=='far' else 270
    if name=='mixed':
        cap = min(270,140+(sum(mult)-len(h))*max(0,k-6))
    while max(abs(v).bit_length() for v in raw(mult,h,tick)) > cap:
        tick *= 2
        assert tick <= A
    poly = polynomial(mult,h,tick,rng,cap)
    fields = [(poly,vec)]
    if name=='cross':
        other = polynomial(mult,(rng.randrange(1,23),1,1),tick,rng,cap)
        vec[0],vec[1],vec[2],vec[3] = 1,0,1,-2
        aux = [0]*len(base)
        aux[1],aux[2],aux[3] = -1,-1,4
        fields.append((other,aux))
    return direction*tick, pack(direction*tick,base,fields,rng)


def ties(rng,i):
    mode = ('exact','exact','outside','inside')[i%4]
    base,vec = surface(rng,mode)
    # Vanishing sum across slopes, not coefficientwise proportional.
    g = [rng.randrange(-4095,4096) for _ in range(6)]
    u = rng.randrange(0,246)
    f = [(a-b)<<u for a,b in zip([0]+g,g+[0])]
    return 0, pack(0,base,[(f,vec)],rng)


def edges(rng,i):
    # Low and high are raw BF16 endpoints. The two rows in each active
    # bin have a signed count imbalance whose coefficients form (x-1)^p x^a.
    s = (1,-1)[i%2]
    k = (i//2)%12
    tick = s*(0,1,15,16,17,18,255,1<<60,1<<127,A//3,A-1,A)[k]
    p = rng.randint(2,6)
    a = rng.randrange(7-p)
    mag = rng.randint(1,23)
    endpoints = [0,1,126,127,128,254,255,256,257,0x3f7f,0x3eff,0x3f00]
    endpoints += [128*rng.randint(3,125)+rng.choice((-1,0,1,126,127))
                  for _ in range(rng.randint(3,16))]
    rng.shuffle(endpoints)
    slots = rng.sample(range(64),len(endpoints))
    neg = [rng.choice((0,32768)) for _ in slots]
    side = [rng.choice((-1,0,1)) for _ in slots]
    side[0],side[1],side[2] = -1,0,1
    rows = []
    e = rng.randint(-144,0)
    for j in range(7):
        d = mag*comb(p,j-a)*(-1)**(p-j+a) if a<=j<=a+p else 0
        m = rng.randrange(480,1801)
        # side == 0 has one of each endpoint per mass unit for every j.
        for w in (-1,1):
            for split in (-1,1):
                words = [0]*64
                for pos,h,bit,drift in zip(slots,endpoints,neg,side):
                    word = h + ((drift*w if drift else split)>0)
                    words[pos] = word|bit if word else 0
                rows.append((e,j if tick>=0 else 6-j,words,m+w*d))
    return tick,rows


def controls(rng,i):
    # Pairs of opposite subnormal signals, sparse anchors and noise.
    tick = (1,-1)[i%2] * rng.randint(1,A)
    rows = []
    use = rng.sample(range(64),rng.randint(3,16))
    for j in range(7):
        e = rng.randrange(-10,1)
        for _ in range(rng.randint(2,5)):
            w = [0]*64
            for pos in use:
                w[pos] = bf(rng.randint(-24,24))
            m = rng.randint(128,600)
            for sign in (0,32768):
                q = [u^sign if u else 0 for u in w]
                if i%4<2:
                    q[use[0]] = rng.choice((3,5,9))
                rows.append((e,j,q,m+(rng.randrange(-2,3) if sign else 0)))
    return tick,rows


PLAN = (('double',448),('triple',384),('mixed',192),('contact',192),
        ('cross',96),('far',64),('ties',96),('edges',96),('controls',64))


def cases(seed:bytes):
    """Yield (family, serial, signed tick, compressed raw rows), Python 3.12."""
    if type(seed) is not bytes or len(seed)!=32:
        raise ValueError('32 bytes required')
    for name,n in PLAN:
        for i in range(n):
            serial = f'{name}-{i:04d}'
            key = sha256(b'Lantern 17 blind input v1\0'+seed+serial.encode('ascii')).digest()
            rng = Random(int.from_bytes(key,'big'))
            if name in ('ties','edges','controls'):
                tick,rows = {'ties':ties,'edges':edges,'controls':controls}[name](rng,i)
            else:
                tick,rows = build(rng,name,i)
            yield name,serial,tick,rows


def decode(word):
    mag = word & 0x7fff
    assert mag<=ONE
    e = max(0,(mag>>7)-1)
    v = (mag-128*e)<<e
    return -v if word&32768 else v


def validate():
    """Input-only development check. No exponentials, candidate, or score."""
    global _VERIFY_PACK
    _VERIFY_PACK = True
    dev = sha256(b'Lantern panel development seed, not for scoring').digest()
    labels,canonical,banks = set(),set(),set()
    lengths = []
    for name,serial,tick,rows in cases(dev):
        assert type(tick) is int and abs(tick)<=A
        assert 1<=sum(r[-1] for r in rows)<=65536
        assert serial not in labels
        labels.add(serial)
        lengths.append(len(rows))
        bank = [[0]*65 for _ in range(7)]
        for e,j,words,count in rows:
            assert all(type(v) is int for v in (e,j,count)) and count>0
            assert -144<=e<=0 and 0<=j<=6 and len(words)==64
            row = bank[j if tick>=0 else 6-j]
            weight = count<<(144+e)
            row[0] += weight
            for k,w in enumerate(words,1):
                assert type(w) is int and 0<=w<=65535 and bf(decode(w))==w
                row[k] += weight*decode(w)
        # Exclude even duplicate banks under different ticks or reversal.
        for seen,key in [(canonical,(tick,sorted(rows))),(banks,bank)]:
            digest = sha256(repr(key).encode('ascii')).digest()
            assert digest not in seen
            seen.add(digest)
    assert len(labels)==sum(n for _,n in PLAN)
    _VERIFY_PACK = False
    print('Validated',len(labels),'inputs. Rows min/median/max',
          min(lengths),sorted(lengths)[len(lengths)//2],max(lengths))


if __name__ == '__main__':
    validate()
