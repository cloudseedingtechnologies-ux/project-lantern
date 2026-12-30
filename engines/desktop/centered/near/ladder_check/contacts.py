"""Deterministic polynomial-only fallthroughs. No legal physical bank asserted."""
from fractions import Fraction
from math import factorial,comb,gcd,lcm
def confluent(order,k):
    # Partial fractions for 1/prod(X-j)^m_j. Its exponential pairing has first
    # nonzero coefficient at the specified order, before specialization.
    nodes=tuple(range(-6,7))
    q,r=divmod(order+1,len(nodes))
    mult={x:q+int(i<r) for i,x in enumerate(nodes)}
    parts=[]
    for x in nodes:
        n=mult[x]
        jet=[Fraction(1)]+[Fraction() for _ in range(n-1)]
        for z in nodes:
            if z==x:continue
            for _ in range(mult[z]):
                for h in range(len(jet)):
                    jet[h]=(jet[h]-(jet[h-1] if h else 0))/(x-z)
        parts.append(tuple(y/factorial(h)for h,y in enumerate(reversed(jet))))
    for h in range(order+1):
        assert sum(y*comb(h,m)*factorial(m)*x**(h-m)
                   for x,row in zip(nodes,parts)for m,y in enumerate(row)if m<=h)==int(h==order)
    coeff=[sum(y/Fraction(1<<(k*m))for m,y in enumerate(row))for row in parts]
    c=lcm(*(p.denominator for p in coeff))
    nums=[int(p*c)for p in coeff];g=gcd(*nums)
    out=tuple(p//g for p in nums)
    assert sum(map(abs,out)) < 1<<601
    return out
