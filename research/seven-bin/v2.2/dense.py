"""Independent dense oracle for 64-dimensional stored-input attention.

Scores are integers in units of 1/256, values in 1/16, returned coordinates
in 2^-133. The reader assesses the vector supplied, without generating it
or assuming it was rounded correctly. No floating-point arithmetic.
"""
from functools import lru_cache
from math import isqrt

_DIM = 64
_Q = 1 << 133
_K = 1 << 320


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


@lru_cache(maxsize=1537)
def _weight(score):
    """Return C,A such that |2*K*exp(score/256)-C| <= A."""
    _require(type(score) is int and -768 <= score <= 768, 'score range')
    if score == 0:
        return 2*_K, 0
    a = abs(score)
    p = d = power = 1
    n = 128
    # After k terms, p/d = sum_{j=0}^k (a/256)^j/j!, d=256^k k!.
    for k in range(1, n+1):
        power *= a
        p = (256*k)*p + power
        d *= 256*k
    # Sum a geometric upper bound starting at term n+1, with
    # ratio a/[256*(n+2)]. Express both series endpoints over M.
    b = (n+1)*(256*(n+2)-a)
    M = d*b
    l = p*b
    h = l + power*a*(n+2)
    _require(0 < l < h and b > 0, 'Taylor interval')
    if score > 0:
        low, high = (_K*l)//M, -((-_K*h)//M)
    else:
        low, high = (_K*M)//h, -((-_K*M)//l)
    _require(0 < low < high <= low+2, 'outward exponential width')
    return low+high, high-low


class _Oracle:
    __slots__ = ('_n','_e','_d','_a','_tl','_th','_last','_answer')

    def __init__(self, c, e, d, a):
        # y = N/(16D). A common positive scaling of N and D cancels.
        # T = Q*N. Account for the true target norm on both sides.
        _require(d > a >= 0 and min(e) >= 0, 'invalid enclosure')
        self._n = tuple(_Q*x for x in c)
        self._e = tuple(_Q*x for x in e)
        self._d, self._a = 16*d, 16*a
        self._tl = sum(max(abs(x)-r, 0)**2 for x,r in zip(self._n,self._e))
        self._th = sum((abs(x)+r)**2 for x,r in zip(self._n,self._e))
        self._last = None
        self._answer = None

    def _assess(self, z):
        z = tuple(z)
        _require(len(z)==_DIM and all(type(v) is int for v in z), 'return vector')
        if z == self._last:
            return self._answer
        # Residual R = Q*N - 16*D*z. Independent interval propagation
        # only enlarges its possible range, even when N and D covary.
        rl = rh = 0
        for x, r, v in zip(self._n,self._e,z):
            t = abs(x-self._d*v)
            w = r+self._a*abs(v)
            rl += max(t-w,0)**2
            rh += (t+w)**2
        if 100*rh <= self._tl:
            answer = 1
        elif 100*rl > self._th:
            answer = -1
        else:
            answer = 0
        self._last = z
        self._answer = answer,rh
        return self._answer

    def check(self, z):
        """1 proves accurate, -1 proves inaccurate, 0 means undecided."""
        return self._assess(z)[0]

    def radius(self, z):
        """Upper bound on relative error in 1e-9 units, or None at zero lower norm."""
        rh = self._assess(z)[1]
        if not self._tl:
            return None
        if not rh:
            return 0
        return 1 + isqrt((rh*10**18 - 1)//self._tl)


def prepare(scores, values):
    """Group exact integer value sums before enclosing the exponentials."""
    n = len(scores)
    _require(0 < n <= 1024 and n == len(values), 'input length')
    groups = {}
    for s, row in zip(scores, values):
        _require(type(s) is int and -768 <= s <= 768, 'integer score in [-768,768]')
        _require(len(row)==_DIM, 'value dimension')
        if s not in groups:
            groups[s] = [0, [0]*_DIM]
        group = groups[s]
        group[0] += 1
        acc = group[1]
        for j,v in enumerate(row):
            if type(v) is not int or not -16 <= v <= 16:
                raise ValueError('integer value in [-16,16]')
            acc[j] += v

    # If every score group has the same value mean, the weights
    # cancel exactly. Includes single-score inputs and exact zeros.
    n0, row0 = next(iter(groups.values()))
    if all(all(t*n0 == r*m for t,r in zip(row,row0)) for m,row in groups.values()):
        return _Oracle(row0, [0]*_DIM, n0, 0)

    c, e = [0]*_DIM, [0]*_DIM
    d = a = 0
    for s,(count,row) in groups.items():
        w, u = _weight(s)
        d += w*count
        a += u*count
        for j,v in enumerate(row):
            if v:
                c[j] += w*v
                e[j] += u*abs(v)
    return _Oracle(c,e,d,a)


def _self_test():
    def vec(a):
        return (a,)+(0,)*63

    # Confirm the width check and monotonicity across the entire score grid.
    last = 0
    for i in range(-768,769):
        w,u = _weight(i)
        _require(w-u>last, 'strict exponential ordering')
        last = w+u
    zero = prepare([-768,768,-768,768], [vec(5),vec(-1),vec(-5),vec(1)])
    _require(zero.check(vec(0))==1 and zero.check(vec(1))==-1, 'zero case')
    _require(zero.radius(vec(0)) is None, 'relative zero')
    same = prepare([57,57,-93], [vec(3),vec(7),vec(5)])
    z = vec(9*_Q//32)
    _require(same.check(z)==1 and same.radius(z)==100000000, 'exact equality')
    _require(same.check(vec(z[0]-1))==-1, 'one tick beyond')
    _require(same.radius(vec(5*_Q//16))==0, 'perfect output')
    # An asymmetric two-score case for which sign splitting fails.
    split = prepare([256,-256], [vec(2),vec(-16)])
    z = vec(-37*_Q//2048)
    _require(split.check(z)==-1 and split.radius(z)==984602453, 'signed split')
    # Exercise all coordinates and a nearly cancelling positive target.
    q = prepare([0,1], [(-16,)*64, (16,)*64])
    _require(q.check((0,)*64)==-1 and q.check((_Q//512,)*64)==1, 'tiny mean')
    _require(0 < q.radius((_Q//512,)*64) < 2000, 'tiny mean radius')
    test = prepare([-768,768], [(-16,)*64,(16,)*64])
    _require(test.check((_Q,)*64)==1 and test.check((-_Q,)*64)==-1, 'endpoints')
    _require(4_900_000 < test.radius((_Q,)*64) < 5_000_000, 'endpoint radius')
    print('PASS dense oracle, 1537 exponential intervals and exact vector controls')


if __name__ == '__main__':
    _self_test()
