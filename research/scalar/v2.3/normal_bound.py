"""Sharpen the difference-family proof using the first midpoint of a BF16 binade."""
from fractions import Fraction as Q
for lo,hi,u in [(1,1,Q(4,3)),(2,16,Q(55))]:
    d=u/2**128
    K=(1+Q(1024,lo))**11
    eta=(K+1)*d/(1-d)
    if (1-eta)/(128*K)<=Q(1,2**126):raise ArithmeticError('subnormal')
    b=(2*eta+(1+eta)/257)/(1-eta)
    if not 0<b<Q(1,256):raise ArithmeticError('bound')
    print(lo,hi,'upper trillionths',-(-b.numerator*10**12//b.denominator))
