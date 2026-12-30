"""Supplement. Exact post-score size bound for all 1 <= |q| <= 16."""
from fractions import Fraction as F
from math import factorial
def sharp(q):
    # Envelope exp(q/4) from a degree-24 Taylor polynomial and geometric tail.
    t=F(q,4)
    cap=sum(t**j/factorial(j)for j in range(25))+t**25/factorial(25)/(1-t/26)
    d=cap/2**128
    # exp(q/512) >= 1 + q/512
    k=F(1024+q,q)**11
    eta=(k+1)*d/(1-d)
    b=(2*eta+(1+eta)/256+F(128,2**133)*k)/(1-eta)
    if not 0<eta<1 or not 0<b<F(1,254):raise ArithmeticError(q)
    return b
if __name__=='__main__':
    b=max(sharp(q)for q in range(1,17))
    print('upper bound in trillionths',-(-b.numerator*10**12//b.denominator), 'strictly below 1/254')
