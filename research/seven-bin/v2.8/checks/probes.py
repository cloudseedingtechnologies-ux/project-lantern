"""Deterministic Q184 two-sided probes. No solver imports or decision labels."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json

A = 1 << 149
Q = 1 << 184
S = 1 << 416
DEPTHS = (194, 200, 224, 250, 268, 275)
INSIDE = (200, 250, 275)

def require(x, reason):
    if not x:
        raise ValueError(reason)

@lru_cache(None)
def exp_bounds(u):
    """Outward bounds for S*exp(u/A), with all rounding directed."""
    require(0 < u <= 6*A, 'query range')
    lo = hi = a = b = S
    for k in range(1, 257):
        a = a*u//(A*k)
        b = -((-b*u)//(A*k))
        lo += a
        hi += b
        if k >= 12 and b <= 1:
            # Subsequent ratios at most 6/13. Omitted total < one tick.
            return lo, hi+1
    raise ArithmeticError('unexpected Taylor depth')

def coeff(kind, d):
    if kind == 'power':
        return ((d, 1),)
    if d == 1:
        return ((1, 3),)
    return ((d, 2), (d-1, 1))

@lru_cache(None)
def bracket(t, kind, d, depth):
    poly = coeff(kind, d)
    l, h = exp_bounds(t)
    m = l*Q//S
    require(m*S < l*Q <= h*Q < (m+1)*S, 'Q184 floor')
    a = sum(c*exp_bounds(j*t)[0] for j, c in poly) << depth
    b = sum(c*exp_bounds(j*t)[1] for j, c in poly) << depth
    K = a//S
    require(K*S < a <= b < (K+1)*S, 'contact floor')
    def scaled(x):
        return sum(c*x**j * Q**(d-j) for j, c in poly) << depth
    require(scaled(m) < K*Q**d < (K+1)*Q**d < scaled(m+1), 'contact inside')
    return K

def chunks(x):
    """Yield (exponent, magnitude word, repeat count) for one positive coefficient."""
    q, r = divmod(x, 1 << 277)
    if q:
        yield 0, 0x3f80, q
    for k in range(0, 277, 8):
        byte = (r >> k) & 255
        if not byte:
            continue
        j = min(k-144, 0)
        mag = byte << max(0, k-144)
        shift = max(0, mag.bit_length()-8)
        require(mag % (1 << shift) == 0, 'exact encoding')
        yield j, 128*shift+(mag >> shift), 1

def shapes(kind, d, depth, p, salt):
    i = (7*salt+11*d+depth+5*p) % 64
    v = [0]*64
    w = [0]*64
    v[i] = w[i] = 1 if (salt+d) % 2 else -1
    if kind == 'mixed':
        # A skew perturbation with one shared axis and two transverse coordinates.
        for k in range(1, 1+(salt+d+depth)%11+1):
            v[(i+k)%64] = 1-2*(k%2)
        w[(i-1)%64], w[(i-2)%64] = 1, -1
    mu = 1+(salt+depth+d+(kind=='mixed'))%4
    return mu, v, w

def pack(mag, axis):
    return [0 if not a else mag+(32768 if a < 0 else 0) for a in axis]

def encode(kind,d,depth,p,salt,K,negative):
    mu,v,w = shapes(kind,d,depth,p,salt)
    out = []
    z = [0]*64
    primary = pack(10*mu,v)
    terms = [(j,c<<depth) for j,c in coeff(kind,d)] + [(0,-K)]
    for slope,coef in terms:
        axis = w if coef>0 else [-a for a in w]
        b = 6-slope if negative else slope
        for j,mag,count in chunks(abs(coef)):
            out.extend([(j,b,primary[:],count), (j,b,pack(mag,axis),count), (j,b,z[:],count*(p-2))])
    return out[::-1] if negative else out

def interior():
    for num,den in [(1,2),(1,4),(3,4),(1,8),(3,8),(5,8),(7,8),(15,16)]:
        yield 'dyadic', num*A//den
    for r in (1,2,3,17,(1<<31)+1,(1<<67)-1,(1<<106)+3,(1<<132)+1):
        yield 'rim', A-r
    for num,den in [(1,3),(2,3),(3,5),(5,7),(37,41),(22,97),(157,1139),(8123,65537)]:
        yield 'interior', num*A//den

def schedule():
    for kind in ('power','mixed'):
        for d in range(1,7):
            for depth in DEPTHS:
                for p in (9,11):
                    yield 'endpoint',A,kind,d,depth,p,0
    for salt,(group,t) in enumerate(interior(),1):
        for kind in ('power','mixed'):
            for j,depth in enumerate(INSIDE):
                d = 1+(salt+j+2*(kind=='mixed'))%6
                p = 9+2*((salt+j+(kind=='mixed'))%2)
                yield group,t,kind,d,depth,p,salt

def _all():
    for group,t,kind,d,depth,p,salt in schedule():
        K = bracket(t,kind,d,depth)
        for negative in (False,True):
            T = -t if negative else t
            for offset in (0,1):
                key = f'{salt:02d}/d{d}/s{depth}/p{p}/neg{int(negative)}/k{offset}'
                rows = encode(kind,d,depth,p,salt,K+offset,negative)
                yield group+'_'+kind,key,T,rows,(kind,d,depth,p,salt,K+offset)

def cases():
    for family,label,T,rows,_ in _all():
        yield family,label,T,rows

def check():
    seen,setnames = set(),set()
    sizes = Counter()
    chain = sha256()
    largest = 0
    for family,label,T,rows,meta in _all():
        kind,d,depth,p,salt,K = meta
        mu,v,w = shapes(kind,d,depth,p,salt)
        require(sum(x*y for x,y in zip(v,w)) == 1, 'axis')
        mass = [0]*7
        value = [[0]*64 for _ in range(7)]
        n = 0
        for j,b,words,c in rows:
            require(-144<=j<=0 and 0<=b<=6 and len(words)==64 and c>=1, 'row')
            n += c
            i = 6-b if T<0 else b
            scale = c << (j+144)
            mass[i] += scale
            for z,word in enumerate(words):
                k = word & 32767
                require(0<=word<=65535 and k<=16256, 'BF16')
                mag = k if k<256 else (128+(k&127)) << ((k>>7)-1)
                value[i][z] += (-mag if word>>15 else mag)*scale
        largest = max(largest,n)
        require(1<=n<=65536, 'capacity')
        term = dict(coeff(kind,d))
        for i in range(7):
            a = (term.get(i,0)<<depth) if i else -K
            require(mass[i]%p==0,'mass')
            require(value[i] == [10*mu*(mass[i]//p)*x+a*y for x,y in zip(v,w)],'polynomial')
        key = sha256(json.dumps([T,sorted(rows)],separators=(',',':')).encode('ascii')).digest()
        require(key not in seen and (family,label) not in setnames, 'duplicate')
        chain.update(key)
        seen.add(key)
        setnames.add((family,label))
        sizes[family] += 1
    require(len(seen)==1152,'coverage')
    return dict(cases=len(seen),families=dict(sizes),ordered_input_sha256=chain.hexdigest(),maximum_total=largest)

if __name__=='__main__':
    print(json.dumps(check(),sort_keys=True,indent=2))
