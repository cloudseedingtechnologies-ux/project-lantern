"""Independent offline reference. No candidate imports, binary floats or variable external data."""
import struct
from functools import cache, lru_cache
from hashlib import sha256
from math import factorial

QUERIES = tuple(q for q in range(-16, 17) if q)
ROM_SHA = '6e5f22d611ec3c28f723b5690540acfb2edb210d789998ffa0670413d3fdaa09'

def check(ok, why):
    if not ok:
        raise ValueError(why)

@cache
def exp656(t):
    """Directed Taylor intervals at Q704. Remainder at |t/512| <= 4 is < 2^-704."""
    check(-2048 <= t <= 2048 and 55*4**193 << 704 < factorial(193), 'tail')
    if not t:
        return 1 << 656
    u = l = h = 1 << 704
    for j in range(192, 0, -1):
        a,b = sorted((t*l, t*h))
        l,h = u + a//(512*j), u - (-b)//(512*j)
    z = (l-1) >> 48
    check(z == (h+1) >> 48, ('exp floor',t))
    return z

@cache
def table():
    prods = [k*j for k in range(1,129) for j in range(1,17)]
    ranks = {k:i for i,k in enumerate(sorted(set(prods)))}
    p = bytearray(struct.pack('<2048H', *(ranks[k] for k in prods)))
    for t in ranks:
        a,b = exp656(t) >> 406, exp656(-t) >> 406
        p.extend((a+b).to_bytes(32,'little') + (a-b).to_bytes(32,'little'))
    check(len(p)==65280, 'constants')
    p.extend(b''.join(exp656(j).to_bytes(83,'little') for j in range(1,17)))
    p = p.ljust(69410,b'\0') + (exp656(1)>>176).to_bytes(61,'little')
    rom = bytes(p).ljust(69649,b'\0')
    check(sha256(rom).hexdigest()==ROM_SHA, 'independent ROM')
    return rom

@cache
def powers(m):
    w = [1 << 656]
    for _ in range(256):
        w.append(w[-1]*exp656(m) >> 656)
    return tuple(w)

def grouped(raw):
    check(len(raw)==20480,'raw length')
    g = {}
    for k,*v in struct.iter_unpack('<5h',raw):
        check(max(map(abs,[k,*v]))<=128,'domain')
        s = g.setdefault(k,[0]*5)
        for i,x in enumerate([1,*v]):
            s[i] += x
    return g

def totals(g, weight):
    a = [0]*5
    for k,v in g.items():
        w = weight(k)
        for i,x in enumerate(v):
            a[i] += w*x
    return a[0],a[1:]

@lru_cache(1)
def survey(raw):
    g = grouped(raw)
    mask = sum(1<<j for j in range(4) if not any(v[1+j] for v in g.values()))
    data = {}
    for q in QUERIES:
        d,n = totals(g, lambda k:exp656(k*q)>>406)
        peak = max(map(abs,n)) << 126
        marked = d <= 4*peak and peak < 16*d
        if marked:
            w = powers(abs(q))
            d,n = totals(g, lambda k:w[128+k if q>0 else 128-k])
        f = 498 if marked else 102
        z = tuple((v << (126+f)) // d for v in n)
        check(not marked or max(map(abs,z)) < (17<<498),'marked width')
        data[q] = (z, f, 2, mask), (None if marked else (d,tuple(n)))
    return mask,data

def short(buf, row, mask):
    """Reconstruct compact lanes and require canonical Port32 fields, including sign and sticky bit."""
    d,n = row
    bits = int.from_bytes(buf,'little')
    out = [0]*4
    high = 0
    for i,x in enumerate(n):
        if mask >> i & 1:
            continue
        bits,code = divmod(bits,1<<18)
        h = max(0,((abs(x)<<129)//d).bit_length()-10)
        mant,rem = divmod(abs(x)<<129,d<<h)
        check(code == ((int(x<0)<<17) | (h<<10) | mant | bool(rem)),'ordinary code')
        high = max(high,h)
        out[i] = (-1 if code>>17 else 1) * ((code%1024)<<h)
    check(not bits,'unused ordinary bits')
    return tuple(out),3,2<<high,mask

def layout(raw,packet,rom,kind):
    """Check the entire physical packet against raw data. Return box and one-based visits by q."""
    check(kind in ('Duplex498','Sign498'),'kind')
    check(len(packet)==15872 and len(rom)==69649 and rom==table(),'length or ROM')
    mask,data = survey(bytes(raw))
    used = bytearray(15872)
    def take(i,n):
        check(0<=i<=i+n<=len(used) and not any(used[i:i+n]),'overlap')
        used[i:i+n] = bytes([1])*n
        return packet[i:i+n]
    def fixed(i,q):
        b = take(i,252)
        z = tuple(int.from_bytes(b[j:j+63],'little',signed=True) for j in range(0,252,63))
        check(z==data[q][0][0],('centers',q))
        return data[q][0]
    out = {}
    if kind=='Duplex498':
        for q in QUERIES:
            i = (abs(q)-1)*512 + 256*(q>0)
            check(take(i,2)==bytes([mask,int(data[q][1] is None)]),('slot',q))
            out[q] = fixed(i+2,q),[abs(q)]
    else:
        stride = (18*(4-mask.bit_count())+7)//8
        first = 3
        neg = sum(data[q][1] is None for q in QUERIES if q<0)//2
        for sign,root in [(-1,1),(1,2)]:
            at = 512*(root-1)
            qs = [sign*j for j in range(1,17)]
            flags = sum(1<<k for k,q in enumerate(qs) if data[q][1] is None)
            check(take(at,4)==struct.pack('<BBH',mask,neg,flags),('header',root))
            ordinary = [q for q in qs if data[q][1] is not None]
            marked = [q for q in qs if data[q][1] is None]
            for j,q in enumerate(ordinary):
                buf = take(at+4+j*stride,stride)
                out[q] = short(buf,data[q][1],mask),[root]
            for j,q in enumerate(marked):
                if j==0:
                    out[q] = fixed(at+4+len(ordinary)*stride,q),[root]
                else:
                    page = first+(j-1)//2
                    out[q] = fixed(512*(page-1)+252*((j-1)%2),q),[root,page]
            first += len(marked)//2
        check(first<=19,'overflow')
    check(not any(x for x,y in zip(packet,used) if not y),'padding')
    return {q:out[q] for q in QUERIES}
