"""Blind challenge inputs. Standalone Python 3.12. No verifier or output labels."""
from functools import lru_cache
from hashlib import sha256
from math import gcd, isqrt

A = 1 << 149
RAT = [(p, q) for q in range(1, 18) for p in range(q+1, 27*q//10+1)
       if gcd(p, q) == 1]
SURD = [(p, q) for q in range(1, 9) for p in range(q+1, min(19, 7*q)+1)
        if isqrt(p*q)**2 != p*q and gcd(p, q) == 1]


class Stream:
    def __init__(self, seed, index):
        self.key = b'Lantern-29-blind-v1\0' + seed + index.to_bytes(4, 'big')
        self.n = 0
        self.buf = b''

    def __call__(self, bound):
        if not 0 < bound <= 1 << 160:
            raise ValueError('range')
        size = max(1, ((bound-1).bit_length()+7)//8)
        space = 1 << (8*size)
        while True:
            if len(self.buf) < size:
                self.buf += sha256(self.key + self.n.to_bytes(8, 'big')).digest()
                self.n += 1
            v = int.from_bytes(self.buf[:size], 'big')
            self.buf = self.buf[size:]
            if v < space - space % bound:
                return v % bound

    def pick(self, seq):
        return seq[self(len(seq))]

    def sign(self):
        return 1-2*self(2)


@lru_cache(None)
def pivot(p, q, r):
    # Deterministic query definition. Use 288 fractional bits and truncate.
    s = 1 << 288
    y = (p-q)*s//(p+q)
    z, w = y, 0
    for k in range(224):
        w += z//(2*k+1)
        z = z*y*y//(s*s)
    return (2*w*A + r*s//2)//(r*s)


def add(*args):
    return [sum(a[i] for a in args if i < len(a)) for i in range(max(map(len,args)))]


def scale(n, a):
    return [n*x for x in a]


def mul(a, b):
    out = [0]*(len(a)+len(b)-1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i+j] += x*y
    return out


def power(a, k):
    out = [1]
    for _ in range(k):
        out = mul(out, a)
    return out


def paired(a, b):
    return add(mul(a,a), mul(b,b))


def hopf(r, i):
    # A rational pivot and two pairs of cubic forms.
    if i%8 == 0:
        p, q = 1, 1
    elif i%8 <= 3:
        q = 4096+r(12288)
        p = q+1+r(17*q//10)
        div = gcd(p,q)
        p,q = p//div,q//div
    else:
        p,q = r.pick(RAT)
    t = abs(pivot(p,q,1) + r.sign()*r.pick((1,2,3,5,11,31,1+r(1024))))
    u = [-p,q]
    k, ell = ((1,5),(1,6),(2,5),(2,6),(3,5),(3,6))[i//8 % 6]
    def branch():
        return mul(power(u,k), [r.sign()*(1+r(6)) for _ in range(4-k)])
    c, d = branch(), branch()
    if k == 3:
        d = scale(r.sign()*(1+r(7)), power(u,3))
    # A residual linear factor with its own root, inside or outside the interval.
    if ell == 5:
        a2, b2 = r.pick(RAT)
        tail = [-a2,b2] if r(2) else [1+r(9), -1-r(5)]
    else:
        tail = [1]
    w = scale((1, -1, 0, 1, -1)[i//48 % 5]*(1+r(11)), mul(power(u,ell), tail))
    m = 4*(max(map(abs,c+d)) + isqrt(max(map(abs,w))) + 3)
    a = [m*(2+r(3)) for _ in range(4)]
    b = [m*(1+r(4)) for _ in range(4)]
    left = add(paired(a,b), w)
    right = paired(c,d)
    h = add(left,right)
    f = add(left, scale(-1,right))
    g = scale(2, add(mul(a,c),mul(b,d)))
    j = scale(2, add(mul(a,d),scale(-1,mul(b,c))))
    return t,h,f,g,j


def matprod(m, n):
    return [[add(mul(m[i][0],n[0][j]),mul(m[i][1],n[1][j])) for j in range(2)]
            for i in range(2)]


def matrix(r, i):
    p,q = r.pick(SURD)
    t = pivot(p,q,2) + r.sign()*r.pick((0,1,1,2,3,4))
    # The determinant of this pencil is q X^2 - p.
    mat = [[[0,q],[p]],[[1],[0,1]]]
    cube = matprod(matprod(mat,mat),mat)
    # Unimodular shear preserves the determinant while growing the coefficients.
    s = (1 << (34+r(12))) + r(1 << 21)
    shear = [[[1],[s]],[[1],[s+1]]]
    (a,b),(c,d) = matprod(cube,shear)
    # A second integer shear changes the relative weights of the two rows.
    k = r(4)
    a,b = add(a,scale(k,c)),add(b,scale(k,d))
    left,right = paired(a,b),paired(c,d)
    h = add(left,right)
    f = add(left, scale(-1,right))
    g = scale(2, add(mul(a,c),mul(b,d)))
    j = scale(2*(i%3), add(mul(a,d),scale(-1,mul(b,c))))
    return t,h,f,g,j


def encode(r, t, den, cols):
    # Encode exact integer polynomials in minimum-subnormal units. For each bin,
    # emit one sparse word-vector per occupied byte plane and fill the remaining
    # mass with base-256 digits. Zero words with different signs are canonicalized.
    width = max(den).bit_length()
    if not 1 <= width <= 145:
        raise ValueError('mass width')
    base = -144 + r(146-width)
    flip = r(2)
    rows = []
    zero = [0]*64
    for b in range(7):
        slope = 6-b if flip else b
        residue = den[b]
        v = [c[b] for c in cols]
        planes = {}
        for idx, x in enumerate(v):
            a = abs(x)
            shift = 0
            while a:
                digit = a & 255
                if digit:
                    raw = digit << shift
                    e = max(0,raw.bit_length()-8)
                    word = 128*e + (raw >> e)
                    if word > 0x3f80 or (raw >> e) << e != raw:
                        raise ValueError('word')
                    if shift not in planes:
                        planes[shift] = zero.copy()
                    planes[shift][idx] = word + ((x < 0) << 15)
                a >>= 8
                shift += 8
        for _, vec in sorted(planes.items()):
            rows.append((base,slope,vec,1))
            residue -= 1
        if residue < 0:
            raise ValueError('insufficient mass')
        j = base
        while residue:
            if residue & 255:
                rows.append((j,slope,zero.copy(),residue & 255))
            residue >>= 8
            j += 8
    return (-t if flip else t), rows


def spread(r,t,h,f,g,j):
    den = scale(99,h)
    # A random signed coordinate embedding of three orthogonal Walsh columns.
    axis = list(range(64))
    for i in range(63,0,-1):
        u = r(i+1)
        axis[i],axis[u] = axis[u],axis[i]
    cols = [[0]*7 for _ in range(64)]
    for n in range(4 << r(5)):
        cols[axis[n]] = scale(r.sign(), add(scale(100,h),scale(10,f),
                                 scale(10*(-1)**(n&1),g),scale(10*(-1)**((n>>1)&1),j)))
    return encode(r,t,den,cols)


def cancel(r, i):
    # Several independent shifted powers, baseline either integral or halfway.
    p,q = r.pick(RAT)
    t = pivot(p,q,1) + r.sign()*r.pick((1,3,1 << 66,1 << 95,1 << 122))
    den = scale(64, power([p,q],6))
    cols = []
    for k in range(64):
        if k and r(4):
            cols.append([0]*7)
            continue
        order = 3+r(4)
        residual = mul(power([-p,q],order), power([1,1+r(3)],6-order))
        bias = (0,1,2,3)[i%4]
        cols.append(scale(32*r.sign(), add(scale(bias, power([p,q],6)),
                          scale(1 << (57+r(32)), residual))))
    return encode(r,t,den,cols)


def broad(r,i):
    # Control cases span both query endpoints, exactly zero, and random ticks.
    t = (0,A,-A,A-1,1-A,r(2*A+1)-A)[i%6]
    rows = []
    for b in range(7):
        words = []
        for _ in range(64):
            mag = r(0x3f81) if i%4 else r(9)
            words.append(mag+((r(2) if mag else 0)<<15))
        c = 1+r(9000)
        rows.append((-r(145),b,words,c))
    return t,rows


def cases(seed: bytes):
    """Emit (family, unique label, signed T, rows). Seed must be 32 bytes."""
    if type(seed) is not bytes or len(seed) != 32:
        raise ValueError('32-byte seed required')
    for idx in range(2400):
        r = Stream(seed,idx)
        if idx < 1200:
            name = 'cubic'
            t,rows = spread(r,*hopf(r,idx))
        elif idx < 1920:
            name = 'pencil'
            t,rows = spread(r,*matrix(r,idx-1200))
        elif idx < 2160:
            name = 'cancellation'
            t,rows = cancel(r,idx-1920)
        else:
            name = 'control'
            t,rows = broad(r,idx-2160)
        yield name, '%04d'%idx, t, rows


def validate(seed):
    """Check raw legal inputs and canonical uniqueness only."""
    from json import dumps
    seen = set()
    for family,label,t,rows in cases(seed):
        if type(t) is not int or abs(t)>A or {b for j,b,v,c in rows} != set(range(7)):
            raise ValueError('tick or bins',label)
        if not 0 < sum(c for j,b,v,c in rows) <= 65536:
            raise ValueError('capacity',label)
        for j,b,v,c in rows:
            if not (all(type(x) is int for x in (j,b,c)) and -144<=j<=0 and c>=1
                    and type(v) is list and len(v)==64
                    and all(type(x) is int and 0<=x<=65535 and (x&32767)<=0x3f80 for x in v)):
                raise ValueError('row',label)
        key = sha256(dumps([t,sorted(rows)],separators=(',',':')).encode('ascii')).digest()
        if key in seen:
            raise ValueError('duplicate',label)
        seen.add(key)
    if len(seen) != 2400:
        raise ValueError('size')
