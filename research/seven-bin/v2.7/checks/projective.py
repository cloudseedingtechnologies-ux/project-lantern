"""Positive homogeneous reparameterization of an enclosing Q184 triplet.

audit(bank,T,triple) -> (64 BF16 words, pass_bool, total Euclidean steps).
The caller certifies the incoming triplet. All three outputs of project()
are (numerator,denominator) pairs and must remain paired until contraction.
"""
from math import gcd

S = 1 << 184
LIMIT = 1 << 160
UNIT = 1 << 133


def _require(condition, reason):
    if not condition:
        raise ValueError(reason)


def _neighbors(x, limit=LIMIT, scale=S):
    """Lower and upper neighbors of x/scale in positive rationals of bounded denominator."""
    n, d = x, scale
    a, b, c, e = 0, 1, 1, 0
    steps = 0
    while d:
        q, r = divmod(n, d)
        steps += 1
        _require(steps <= 233, 'quotient count')
        if b + q*e > limit:
            k = (limit-b)//e
            a += k*c
            b += k*e
            if a*e > c*b:
                a, b, c, e = c, e, a, b
            _require(a*scale < x*b and x*e < c*scale and c*b-a*e == 1
                     and b+e > limit and 1 <= b <= limit and 1 <= e <= limit,
                     'adjacency')
            return (a,b), (c,e), steps
        a,b,c,e = c,e,a+q*c,b+q*e
        n,d = d,r
    _require(x*e == c*scale and 1 <= e <= limit, 'exact convergent')
    return (c,e), (c,e), steps


def project(triple):
    """Outward lower and upper projection; central nearest, ties to the lower."""
    l, m, h = triple
    _require(all(type(x) is int for x in (l,m,h)) and S <= l <= m <= h <= 3*S,
             'Q184 triplet')
    low, _, k0 = _neighbors(l)
    (a,b), (c,d), k1 = _neighbors(m)
    _, high, k2 = _neighbors(h)
    center = (a,b) if (m*b-a*S)*d <= (c*S-m*d)*b else (c,d)
    _require(low[0]*center[1] <= low[1]*center[0]
             and center[0]*high[1] <= center[1]*high[0], 'ordering')
    return low, center, high, k0+k1+k2


def _word(x,d):
    """Nearest-even BF16 for x/d measured in units of the minimum subnormal."""
    _require(d > 0 and abs(x) <= UNIT*d, 'round domain')
    s = max(0,abs(x).bit_length()-d.bit_length()-7)
    if s and (d << (7+s)) > abs(x):
        s -= 1
    m,r = divmod(abs(x),d << s)
    m += int(2*r > d << s or (2*r == d << s and m%2))
    code = (s << 7) + m
    sign = -1 if x < 0 and m else 1
    return code + (32768 if sign < 0 else 0), sign*(m << s)


def _columns(low,center,high):
    a,b = low
    c,d = high
    y,z = center
    yp,zp = [1,y],[1,z]
    for _ in range(5):
        yp.append(yp[-1]*y)
        zp.append(zp[-1]*z)
    nominal = tuple(yp[j]*zp[6-j] for j in range(7))
    columns = []
    for j in range(7):
        poly = [1]
        for i in range(6):
            u,v = (a,c) if i < j else (b,d)
            poly = [poly[0]*u] + [poly[k]*u+poly[k-1]*v for k in range(1,len(poly))] + [poly[-1]*v]
        columns.append(poly)
    return (nominal, *zip(*columns))


def _dot(x,y):
    return sum(i*j for i,j in zip(x,y) if i)


def audit(bank,T,triple):
    _require(type(T) is int and abs(T) <= 1 << 149 and len(bank)==7,'controls')
    _require(all(len(row)==65 and type(row[0]) is int and row[0]>=0
                 and all(type(v) is int and abs(v) <= row[0] << 133 for v in row[1:])
                 for row in bank) and 0 < sum(r[0] for r in bank) <= 1 << 160, 'bank')
    l,c,h,steps = project(triple)
    nominal,*corners = _columns(l,c,h)
    weights,*cols = zip(*(bank[::-1] if T<0 else bank))
    # Exact reuse in the emulator only; all 64 coordinates charged.
    D = _dot(weights,nominal)
    repeated = {}
    for col in cols:
        repeated[col] = repeated.get(col,0)+1
    z = {col:_word(_dot(col,nominal),D) for col in repeated}
    passed = True
    for row in corners:
        D = _dot(weights,row)
        _require(0 < D < 1 << 1134 and max(row) < 1 << 974, 'mass width')
        lhs,rhs = 0,0
        for col,n in repeated.items():
            N = _dot(col,row)
            lhs += n*(D*z[col][1]-N)**2
            rhs += n*N*N
        _require(max(100*lhs,rhs) < 1 << 2549, 'comparison width')
        passed &= (100*lhs <= rhs)
    return tuple(z[col][0] for col in cols), passed, steps


def _exp_triplet(t):
    """Test-only positive Taylor sum with exact two-term-factor tail majorant."""
    from math import factorial
    a=b=1
    for j in range(128,0,-1):
        b *= j << 149
        a = b+t*a
    l = a*S//b
    h = -(-(a*factorial(129)+2*b)*S//(b*factorial(129)))
    return (l,l+(2*(a*S%b)>b),h)


def selftest():
    from fractions import Fraction as F
    from bisect import bisect_left,bisect_right
    import random
    n = 0
    for limit in range(1,34):
        grid = sorted({F(p,q) for q in range(1,limit+1) for p in range(q,3*q+1)})
        for x in range(257,772):
            target = F(x,257)
            l,h,_ = _neighbors(x,limit,257)
            _require(grid[bisect_right(grid,target)-1] == F(*l) and
                     grid[bisect_left(grid,target)] == F(*h),'brute force')
            n += 1
    rng = random.Random(2703)
    for i in range(256):
        x = rng.randrange(S,3*S)
        l,c,h,k = project((x,x,x))
        _require(l[0]*S<=x*l[1] and h[0]*S>=x*h[1] and
                 abs(F(*c)-F(x,S))==min(abs(F(*l)-F(x,S)),abs(F(*h)-F(x,S))) and k<=699,'large')
        for pair in (l,c,h):
            _require(gcd(*pair)==1 and pair[1]<=LIMIT and pair[0]<=3*LIMIT,'bits')
    t = 407510960938781792102614973228054261146878280
    e = _exp_triplet(t)
    bank = [[0]*65 for _ in range(7)]
    bank[0][0],bank[0][64],bank[1][0],bank[1][64] = 154,-154*UNIT,87,87*UNIT
    low,mid,high,k = project(e)
    threshold = F(154*(11*UNIT+10),87*(11*UNIT-10))
    _require(F(e[0]>>24,LIMIT) < threshold < F(*low), 'strict cutoff')
    words,ok,steps = audit(bank,t,e)
    _require(steps==k and ok and words==(0,)*63+(1,), 'counterexample')
    _require(audit(bank[::-1],-t,e)==(words,ok,steps),'negative')
    bank = [[0]*65 for _ in range(7)]
    bank[4][0] = LIMIT
    bank[4][1:] = [UNIT*LIMIT]*64
    _require(audit(bank,0,(S,S,S))==((0x3f80,)*64,True,3),'capacity')
    bank[4][1:] = [0]*64
    _require(audit(bank,0,(S,S,S))==((0,)*64,True,3),'zero')
    for bad in ((S,S,S-1),(S-1,S,S),(S,S,3*S+1),(S,1.0,S)):
        try:
            project(bad)
        except ValueError:
            continue
        raise ArithmeticError('invalid triplet')
    return dict(small=n,large=256,restored_154_87=True,euclidean_steps=steps,
                lo=low,center=mid,hi=high,width_checks=True,rejections=4)

if __name__=='__main__':
    import json
    print(json.dumps(selftest(),indent=2,sort_keys=True))
