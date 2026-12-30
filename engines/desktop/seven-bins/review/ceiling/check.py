"""Check the finite bound using exponent arithmetic and small Hermite examples."""
from fractions import Fraction
from math import comb, factorial, gcd, prod
import json
import sys


def require(ok):
    if not ok:
        raise ArithmeticError('quantitative separation check failed')


def constants():
    q = 1 << 149
    L = 1 << 1969
    H = 1 << 1984
    K = H + 603
    require(q*q*factorial(12)*(1<<601) < 1<<928)
    require(13*(L+(1<<928))-1 < 14*L < 1<<1973)
    for k in range(12):
        require(factorial(k+1)*factorial(12-k)<=factorial(12))
        require(comb(13,k+1)>=13)
    require(12**12<1<<44 and factorial(12)<1<<29 and 13*q<1<<153)
    require(13*149+29==1966 and L//4==1<<1967)
    require(1966+1==1967 and 44+1967==2011)
    require(12*4**12<1<<28)
    require(2011+601+28==2640 and 2640-L < -1)
    require(1+(1973+153)*14*L < H)
    require(48*4<K<1<<1985 and 2*12<K+1)
    require(3*(1<<601) < 1<<(K-H))
    require(149+1985==2134)
    require(5*(1<<133)*(1<<160)<1<<296)
    require(401*(1<<136)**2*(1<<160)**2<1<<601)
    return dict(nonzero_lower_bound="2^(-2^1984)", 
                dyadic_fractional_bits="2^1984+603",
                taylor_terms_per_power="2^1984+603",
                node_segment_inequalities=12)


def toy():
    # Composite n=25 shows that the modular step only needs coprimality.
    q, d, n = 8, 3, 25
    a = [1,-4,2,-3]
    cases = 0
    for t in (-8,-3,-1,1,3,8):
        for h in range(d+1):
            require(gcd(n,q*abs(t)*factorial(d)*abs(a[h]))==1)
            g = [1]
            for j in range(d+1):
                for _ in range(n-int(j==h)):
                    w = [0]*(len(g)+1)
                    for i,b in enumerate(g):
                        w[i] -= b*j*t
                        w[i+1] += q*b
                    g = w
            require(len(g)==(d+1)*n)
            # Construct (n-1)! F independently via F-F' = f.
            f = g.copy()
            for k in range(len(g)-2,-1,-1):
                f[k] += (k+1)*f[k+1]
            total = 0
            for i in range(d+1):
                x = Fraction(i*t,q)
                v = Fraction(0)
                for b in reversed(f):
                    v = v*x + b
                v /= factorial(n-1)
                require(v.denominator==1)
                if i!=h:
                    require(v.numerator%n==0)
                total += a[i]*v.numerator
            residue = a[h]*q**(n-1)*prod(((h-j)*t)**n for j in range(d+1) if j!=h)
            require(total%n==residue%n and gcd(total,n)==1)
            cases += 1
    return dict(n=n,degree=d,integer_sum_cases=cases,rational_node_checks=cases*(d+1))


if __name__=="__main__":
    print(json.dumps(dict(status='PASS',scope='integer inequalities and toy residues only',
                          python=sys.version.split()[0],bounds=constants(),toy=toy()),
                     sort_keys=True,indent=2))
