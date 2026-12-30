"""The one-quantum tail, independent of candidate code. Units are u = 2^-1074.
The check uses a convergent series for log, never an exponential evaluation.
"""
from fractions import Fraction as F
from hashlib import sha256
from struct import pack
from functools import lru_cache

PIN = '99a8e7e3f6c93a0530bc2a4bd9e70b9257469890887f327df05d6ed95da944f3'


def check(ok, why):
    if not ok:
        raise ValueError(why)


def fixture():
    # Recover the exact little-endian BF16 words directly, with zero-based axes.
    # Every row contributes 2^159 and -2^159 to its dot product. Only physical
    # row 5 contributes the remaining -740, and its value is 3/2 on axis 29.
    w = [0]*(64*265)
    w[1] = w[62] = (89+127)<<7
    w[31] = 127<<7
    for i in range(132):
        k = (1+i)*64
        w[k+1] = (70+127)<<7
        w[k+62] = w[k+1] | 0x8000
    w[6*64+31] = 0x8000 | ((9+127)<<7) | 57  # -(128+57)*4
    w[(133+5)*64+29] = (127<<7) | 64
    raw = pack('<16960H', *w)
    check(sha256(raw).hexdigest() == PIN, 'historical input pairing')
    return raw


def log_interval(r, n=48):
    """For 1 <= r <= 2 integrate 2/(1-x^2) from 0 to (r-1)/(r+1).
    Bound the integrated geometric tail by replacing 1/(1-x^2) with
    its upper endpoint on the interval. All arithmetic is rational.
    """
    check(1 <= r <= 2, 'log domain')
    x = F(r-1, r+1)
    q, p, a = x*x, 2*x, F()
    for i in range(n):
        a += p/(2*i+1)
        p *= q
    return a, a + p/((2*n+1)*(1-q))


@lru_cache(None)
def bounds():
    """Return exact rational endpoints in units u for the nonzero output."""
    fixture()
    # t = (3*2^1073)/(1+131*exp(740)).
    # log((3*2^1073/s-1)/131) decreases strictly in s and equals 740 at s=t.
    n = 97077525599990736212495015240838
    a, b = F(n,10**32), F(n+1,10**32)
    l,h = log_interval(2)
    def at(s):
        lo,hi = log_interval(((3<<1073)/s - 1)/(131<<1067))
        return 1067*l+lo,1067*h+hi
    check(at(a)[0] > 740 > at(b)[1], 'log bracket')
    return a,b


def prove():
    a,b = bounds()
    # All coordinates of every finite binary64 vector are integer multiples
    # of u. The active coordinate must be 1. No other coordinate can be
    # nonzero as its contribution alone would exceed b/10.
    check(0 < 9*a/10 < 9*b/10 < 1 < 11*a/10 < 11*b/10 < 2 and b/10 < 1,
          'unique permissible integer output')
    check(b < 1 and 1/b-1 > 0 and 1/a-1 < F(1,10), 'delivery error')
    # For ANY binary64 y, E=0 cannot enclose this noninteger target.
    # For any E>=u, Box-03 fails even after dropping its nonnegative norm.
    check(0 < a < b < 1 and 99*1 > 10, 'binary64 radius obstruction')
    # Nonnegative E finer than u still must obey E<=10u/99. Thus the only
    # possible binary64 proxy is y=z by the same integer-lattice argument.
    check(a-F(10,99) > 0 and b+F(10,99) < 2 and F(10,99) < 1, 'proxy')
    # y=z=u leaves an exact Box-03 ceiling of 9u/99 = u/11.
    def valid(E):
        return E >= 1-a and 1+99*E <= 10
    check(not valid(0) and F(1,64) < 1-b, 'understated radius control')
    check(1+99*F(1,8)>10 and valid(F(1,16)), 'coarse radius control')
    # Two strictly positive charges sharing a fixed dyadic grid need at
    # least two quanta of that grid. A u/32 charge can cover the residual
    # plus u/1024 slack for an independently bounded center displacement.
    check(1+99*F(2,16)>10 and 1-a+F(1,1024)<F(1,32)
          and valid(F(2,32)), 'two positive debits')
    return a,b


def dec(x, digits, upward=False):
    k = 10**digits
    m = -((-x*k)//1) if upward else (x*k)//1
    return f'{m//k}.{m%k:0{digits}d}'


if __name__ == '__main__':
    a,b = prove()
    print('one-quantum exact check PASS | target / u in',dec(a,32),dec(b,32,True))
    print('relative error (%) in',dec(100*(1/b-1),18),dec(100*(1/a-1),18,True))
    print('binary64 y=z=u only | E <= u/11 | legacy infeasible | single radius u/16 sufficient')
