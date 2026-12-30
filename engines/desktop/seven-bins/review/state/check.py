"""Independent exact checks for the state review. Standard library and synthetic data."""
from fractions import Fraction as F
from itertools import product, combinations
from math import comb, factorial, prod, isqrt
from random import Random
import json
import sys

A, M, U, B, P = (1 << k for k in (149,144,133,277,160))
K, CUT, LO = 32288, 33003, 16384
EP = [8*i for i in range(35)]
CONST = 1+16*M+sum(1 << (8*i-1) for i in range(1,19))
CONTACT = [(-1)**i*comb(6,i) for i in range(7)]


def require(ok):
    if not ok:
        raise ArithmeticError("state review")


def ceil_bits(n):
    return (n-1).bit_length()


def counts():
    old = prod(67*M*(2*m*B-P+1)**64 for m in [4405]+[4404]*6)
    old_label = (67*M*(1 << (156*64)))**7
    require(ceil_bits(old) == 131018 and ceil_bits(old_label) == 70939)
    require(7*35+470+K == CUT and CUT+7*35+K == 65536)
    require(7*144 == 126+882 and K+LO > F(7*65536,10))
    h = (1 << 126)*sum(comb(882,i) for i in range(471))
    factor = h*(2*B-P+1)**448
    num = factor*factorial(64)**7*((K-7)**455-LO**455)
    den = factorial(455)
    require(num*100000 > (den << 131072)*120099)

    # Independent discrete count of the weighted shell. The generating series
    # for m^a is obtained by applying x*d/dx to the one for m^(a-1).
    p = [1]
    for degree in range(1,65):
        p = [0]+[i*p[i]+(degree+1-i)*p[i-1] for i in range(1,len(p))]+[1]
    require(sum(p)==factorial(64))
    for v in range(1,70):
        require(sum(c*comb(v-j+64,64) for j,c in enumerate(p))==v**64)
    poly = [1]
    for _ in range(7):
        out = [0]*(len(poly)+len(p)-1)
        for i,x in enumerate(poly):
            for j,y in enumerate(p):
                out[i+j] += x*y
        poly = out
    def total(k):
        return sum(c*comb(k+455-i,455) for i,c in enumerate(poly))
    discrete = factor*(total(K)-total(LO-1))
    require(discrete*den >= num and ceil_bits(discrete)==131073)
    upper_num = 256*(2*U)**448*factorial(64)**7*((65537*M+14)**456-14**456)
    upper_den = factorial(456)*M
    require((upper_den << 131552) < upper_num < (upper_den << 131553))
    require((P+7)**7 < 7**7 << 1101 and (2*U*P+7)**7 < 7**7 << 2039)
    shift = [16384]+[8192]*6
    mixed = [9363]*2+[9362]*5
    require(sum(shift)==sum(mixed)==65536)
    require(sum((2*c*B).bit_length() for c in shift)==2045)
    require(ceil_bits(prod(2*c*B+1 for c in mixed))==2039)
    return dict(original_bits=[ceil_bits(old),ceil_bits(old_label)],
                cut=CUT, lower_bits=ceil_bits(discrete), lower_bytes=16385,
                lower_ratio_over_16KiB_floor_times_1e9=num*10**9//(den << 131072),
                envelope_upper_bits=131553, mixed_bytes=16457, shift_bytes=16505)


def valid(x):
    s = max(0,abs(x).bit_length()-8)
    return abs(x) <= U and x % (1 << s) == 0


def digits():
    checks = 0
    for r in EP:
        choices = {min(144,r)}
        if 8 <= r <= 144:
            choices.add(r-1)
        if r in (16,24):
            choices.update(range(10))
        for e in choices:
            for a in range(32 if r==272 else 256):
                v = a << (r-e)
                require(valid(v) and (v << e) == a << r)
                checks += 1
    require({((1 << a)+(1 << b))%11 for a,b in product(range(10),repeat=2)}==set(range(11)))
    require(2*U*84*1000 < 3*A and 10*603 < 7*1000*10//11)
    require(F(24*8*U,A)+F(10,7*P) < F(3,1000))
    require((F(1,256)+F(3,1000))/(1-F(3,1000)) < F(1,100))
    require(2*42**11 < 11*A)
    return checks


def exp_bounds(tick):
    # All seven exact exponentials at the same 10! A^10 scale.
    def one(q):
        lo = sum((factorial(10)//factorial(j))*q**j*A**(10-j) for j in range(11))
        return lo, lo+int(q!=0)
    return [one(tick*j) for j in range(7)]


def bounds(row,powers):
    lo=hi=0
    for v,(a,b) in zip(row,powers):
        lo += v*(a if v>=0 else b)
        hi += v*(b if v>=0 else a)
    return lo,hi


def nearest_units(x):
    q = abs(x)
    step = 1 << max(0,q.bit_length()-8)
    a,b = divmod(q,step)
    i = a+int(2*b > step or (2*b == step and a%2))
    return i*step*(1 if x>=0 else -1)


def witnesses():
    # Scalar coefficients suffice for the contact probes. The large family
    # separately exercises 64 simultaneous output coordinates.
    cells = [4612]*6+[4616]
    require(sum(cells)==K)
    prefix = [m*M+CONST+64 for m in cells]
    baseline = sum(1 << min(144,r) for r in EP if r not in (16,24))
    tail = []
    for m,d,r in zip(cells,prefix,CONTACT):
        choices = (m*M+baseline+(1 << a)+(1 << b)
                   for a,b in product(range(10),repeat=2))
        tail.append(next(t for t in choices if (10*(d+t)+r)%11==0))
    combined = [a+b for a,b in zip(prefix,tail)]
    top = [(10*d+r)//11 for d,r in zip(combined,CONTACT)]
    require(all(0 <= v <= P for v in top))
    zero = [0]*7
    high = cells[0]*B-P
    tests = [(CONTACT,zero),(zero,[-r for r in CONTACT]),(zero,[high,-high]+[0]*5)]
    small = 0
    for dm,dn in tests:
        require(all(0 <= 64+v < M for v in dm) and abs(sum(dn))*5 <= 3*P)
        require(all(-m*B <= v <= m*B-P for v,m in zip(dn,cells)))
        for tick in range(1,8):
            x = exp_bounds(tick)
            d,e = bounds(combined,x)
            u,v = bounds(top,x)
            require(0 < u <= v < d and (10*(e-u) << 1059) < u*((1 << 1059)-10))
            da,_ = bounds([a+b for a,b in zip(combined,dm)],x)
            a,b = bounds([a+b for a,b in zip(top,dn)],x)
            require(0 < a <= b and 11*b < 10*da)
            small += 1
    d = sum(combined)
    powers = exp_bounds(1)
    dlow,_ = bounds(combined,powers)
    big,forced = 0,0
    for axis in ([d]*64,[-d]*64,[3*P//5+1]+[0]*63,
                 [(-1)**i*(high//(i+1)) for i in range(64)]):
        require(max(map(abs,axis))*5 > 3*P and max(map(abs,axis)) <= high)
        zs = [(2*a+d)//(2*d) for a in axis]
        p = [d*z-a for a,z in zip(axis,zs)]
        if not any(p):
            p[0] = 1
            forced += 1
        require(any(p) and all(2*abs(t)<=d for t in p))
        lower,upper = 0,0
        for i,(a,z,w) in enumerate(zip(axis,zs,p)):
            require(11*abs(w)*powers[0][0] < 10*dlow)
            word = nearest_units(z)
            require(valid(word))
            coeffs = [w]+[0]*6
            coeffs[i%7] += a
            l,h = bounds(coeffs,powers)
            lower += max(0,l,-h)**2
            l,h = bounds([n-word*q for n,q in zip(coeffs,combined)],powers)
            upper += max(abs(l),abs(h))**2
        require(10000*upper < lower)
        big += 1
    return dict(small_pair_ticks=small,large_vectors=big,zero_residual_replacements=forced)


def positive():
    n = 65536
    potential = sum(n-min(n,n*(5*((924*n+484*i)//(5*n))-756)//396) for i in range(n))
    require(potential==595369496 and
            9820*(2*n+1-9820)//2 < potential <= 9821*(2*n+1-9821)//2)
    for c,d,adv in [(7,6,F(1,4)),(3,34,F(1,2))]:
        require(198**2*(d-3) < 119*(c*d)**2)
        require(F(33,4)+F(99,c) < 91*adv)
    def test(n,d,c,j,k):
        m = n//(2*c*d)
        pivot = max(range(d),key=lambda i:abs(j[i]-k[i]))
        if j[pivot]>k[pivot]:
            j,k=k,j
        order = [pivot]+[i for i in range(d) if i != pivot]
        j,k = ([v[i] for i in order] for v in (j,k))
        mid = [(a+b)//2 for a,b in zip(j,k)]
        disc = 119*n*n-198**2*sum(q*q for q in mid[3:])
        require(disc > 0)
        center = [(9*n+1)//2,(400*n+isqrt(disc)+99)//198,(100*n+49)//99]
        tail = [a-b for a,b in zip(center,mid)]+[0]*(d-3)
        require(min(tail)>=0 and max(tail)<=5*(n-m))
        for start,right in [(j,4),(k,5)]:
            v = [a+b for a,b in zip(start,tail)]
            require(8*n < 2*v[0] < 10*n and 3*n < 2*v[1] < 5*n and
                    n < 2*v[2] < 3*n and all(2*x<n for x in v[3:]))
            for w in (4,5):
                z = [w,2,1]+[0]*(d-3)
                loss = 100*sum((a-n*b)**2 for a,b in zip(v,z))-sum(a*a for a in v)
                require(loss < 0 if w==right else loss > 0)
    tests = 0
    for n in [84,85]:
        for j,k in combinations(product((0,2,4),repeat=3),2):
            test(n,3,7,j,k)
            tests += 1
    seed = 136617
    rng = Random(seed)
    for n,d,c in [(204,34,3),(65536,64,3),(65535,64,7),(2**256,64,3)]:
        m = n//(2*c*d)
        for i in range(64):
            j = [2*rng.randint(0,m) for _ in range(d)]
            k = [2*rng.randint(0,m) for _ in range(d)]
            if i == 0:
                j,k = [0]*d,[2*m]*d
            if i == 1:
                j,k = [2*m]*d,[2*m-2]*d
            test(n,d,c,j,k)
            tests += 1
    require(ceil_bits(171**64)==475)
    return dict(positive_states=9821,nonnegative_pairs=tests,seed=seed,nonnegative_64_bits=475)


if __name__=="__main__":
    print(json.dumps(dict(status="PASS",python=sys.version.split()[0],
                          counts=counts(),digit_checks=digits(),
                          probes=witnesses(),alphabet=positive()),indent=2,sort_keys=True))
