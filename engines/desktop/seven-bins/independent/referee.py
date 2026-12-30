"""Independent, offline integer referee for the seven-bin BF16 model.

Public API: make_bank(physical_rows), solve(bank, T, delivered=None).
Pass the original 7-by-65 bank ordered by increasing slope, even for negative T.
All coordinates are signed integers in minimum BF16 units. All comparisons are
exact consequences of integer bounds. Runtime and memory adapt to the input.
No archived program, coefficient table, decisions or numerical package required.
"""
from bisect import bisect_right
from functools import lru_cache

A = 1 << 149
ONE = 1 << 133
MAX_INDEX = 0x3f80
WIDTH = 64

def need(test, reason):
    if not test:
        raise ValueError(reason)

# Index 0 is canonical zero. Signs are encoded only when emitting a raw word.
# In minimum subnormal units, segment E has spacing 2^(E-1) when E>0.
POS = tuple(i if i < 128 else (128+(i % 128)) << (i//128-1)
            for i in range(0x7f80))
need(POS[MAX_INDEX] == ONE and POS[1] == 1, "BF16 scale")

def units(w):
    need(type(w) is int and 0 <= w < 65536 and (w & 0x7fff) < 0x7f80, "finite BF16 word")
    return -POS[w-32768] if w >= 32768 else POS[w]

def signed_index(i):
    return -POS[-i] if i < 0 else POS[i]

def raw(i):
    return 32768-i if i < 0 else i

def make_bank(rows):
    """Parse raw [exponent, slope, BF16[64], count] records, preserving slope order."""
    out = [[0]*65 for _ in range(7)]
    count = 0
    for a,j,words,m in rows:
        need(type(a) is type(j) is type(m) is int and -144 <= a <= 0 and 0 <= j < 7
             and 0 < m <= 65536 and len(words) == WIDTH, "physical row")
        count += m
        need(count <= 65536, "count overflow")
        mass = m << (144+a)
        dest = out[j]
        dest[0] += mass
        for k,w in enumerate(words,1):
            v = units(w)
            need(abs(v) <= ONE, "input word above one")
            dest[k] += mass*v
    need(count, "empty stream")
    return tuple(map(tuple,out))

def normalize(bank,T):
    need(type(T) is int and -A <= T <= A, "tick")
    rows = tuple(tuple(r) for r in bank)
    need(len(rows) == 7 and all(len(r)==65 and all(type(q) is int for q in r)
        and r[0] >= 0 and all(abs(n)<=ONE*r[0] for n in r[1:]) for r in rows), "bank shape/range")
    d,*n = zip(*rows)
    need(1 <= sum(d) <= 1<<160, "total mass")
    return d,n

@lru_cache(maxsize=256)
def weight_box(T,bits):
    """Each returned pair bounds 2^bits*exp(j*T/A), 0<=j<=12."""
    s = 1 << bits
    if T == 0:
        return ((s,s),)*13
    x = abs(T)
    # Lower Taylor terms. At step i the exact term minus the stored one is
    # < 2 units: the first loss is < 1, thereafter the ratio is <= 1/2.
    i = 0
    term = total = s
    while term:
        i += 1
        term = term*x // (A*i)
        total += term
    # First dropped term < 2; the remaining ratios are <= 1/2. Previous
    # i-1 nonconstant terms lost <2 each, including all inherited floors.
    a,b = total,total+2*(i-1)+4
    if T < 0:
        a,b = s*s//b, -((-s*s)//a)
    assert a > 0 and b >= a
    power = [(s,s)]
    for _ in range(12):
        left,right = power[-1]
        power.append((left*a >> bits, -((-right*b) >> bits)))
    return tuple(power)

def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))

def enclosure(c,w):
    lo = hi = 0
    for v,(l,h) in zip(c,w,strict=True):
        if v > 0:
            lo += v*l
            hi += v*h
        elif v < 0:
            lo += v*h
            hi += v*l
    return lo,hi

def nearest_index(n,d):
    # Exact rational nearest-even. Use full-grid bracketing, including
    # the asymmetric neighbor at a power of two and the subnormal region.
    a = abs(n)
    i = bisect_right(POS,a//d)-1
    need(0 <= i <= MAX_INDEX, "grid index")
    gap = 2*a-(POS[i]+POS[i+1])*d
    if gap > 0 or (gap == 0 and i % 2):
        i += 1
    need(i <= MAX_INDEX, "rounded value")
    return -i if n < 0 else i

def rounded(n,d,w):
    """Prove both neighboring midpoint inequalities, including exact ties."""
    powers = w[:7]
    scaled = tuple(a for a,b in powers)
    den = dot(d,scaled)
    gap = sum(m*(b-a) for m,(a,b) in zip(d,powers,strict=True))
    ties = []
    grid = []
    for k,row in enumerate(n):
        v = dot(row,scaled)
        i = nearest_index(v,den)
        z = signed_index(i)
        for step in (-1,1):
            # Oriented slack is positive inside the rounding cell.
            m = z+signed_index(i+step)
            slack = step*(m*den-2*v)
            need(slack >= 0, "rational midpoint")
            if slack > (abs(m)+2*ONE)*gap:
                continue
            c = tuple(step*(m*x-2*y) for x,y in zip(d,row,strict=True))
            low,high = enclosure(c,powers)
            if low > 0:
                continue
            if low == high == 0:
                need(i%2 == 0, "midpoint parity")
                ties.append((k,step))
                continue
            return None
        grid.append(i)
    return tuple(grid),ties

def residual_margin(n,d,z):
    """Direct coordinate convolution of N_i^2 - 100(N_i - Z_i D)^2."""
    f = [0]*13
    for c,v in zip(n,z,strict=True):
        if v == 0 and not any(c):
            continue
        err = tuple(y-v*x for x,y in zip(d,c,strict=True))
        for i in range(7):
            a,b = c[i],err[i]*100
            if not (a or b):
                continue
            for j in range(7):
                f[i+j] += a*c[j]-b*err[j]
    return tuple(f)

def sign(bounds):
    l,h = bounds
    return 1 if l > 0 else -1 if h < 0 else 0 if l==h==0 else None

def solve(bank,T,delivered=None):
    """Return nearest words and feasibility. Optionally judge a specific vector.

    proof.exp, proof.margin and proof.delivered_margin use denominator 2^bits.
    Exact equality is decided by a polynomial identity at nonzero T, or exact
    evaluation at T=0. At a nonzero algebraic tick the exponential is
    transcendental, so all nonidentity polynomials eventually separate.
    """
    d,n = normalize(bank,T)
    if delivered is not None:
        delivered = tuple(units(w) for w in delivered)
        need(len(delivered)==64, "delivery dimension")
    bits = 0 if T == 0 else 256
    certified = target = other = None
    attempts = 0
    while True:
        attempts += 1
        w = weight_box(T,bits)
        if certified is None:
            certified = rounded(n,d,w)
            if certified is not None:
                grid,ties = certified
                rounded_at = bits
                z = tuple(signed_index(i) for i in grid)
                target = residual_margin(n,d,z)
                if delivered is not None:
                    other = target if delivered==z else residual_margin(n,d,delivered)
        if certified is not None:
            margin = enclosure(target,w)
            good = sign(margin)
            if delivered is not None:
                actual = enclosure(other,w)
                judged = sign(actual)
            if good is not None and (delivered is None or judged is not None):
                zero = (all(not any(r) for r in n) if T else all(sum(r)==0 for r in n))
                ans = dict(words=[raw(k) for k in grid], feasible=good>=0, equality=good==0,
                           bits=bits,zero=zero,proof=dict(exp=w[1],margin=margin,ties=ties,
                           rounded_at=rounded_at,attempts=attempts))
                if delivered is not None:
                    need(not (good < 0 <= judged), "delivery beat nearest")
                    ans.update(delivered_pass=judged>=0,delivered_equality=judged==0)
                    ans["proof"]["delivered_margin"] = actual
                return ans
        need(T != 0, "rational tick did not terminate")
        bits *= 2
