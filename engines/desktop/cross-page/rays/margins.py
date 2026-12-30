"""Rational constants for the exception-bank margin proof."""
from fractions import Fraction as R
import math,json
def check(x):
    if not x:raise ValueError('inequality')
def proof():
    Q=2**344
    H=R(1,10)
    e4=sum(R(4**i,math.factorial(i))for i in range(33))+R(4**33,math.factorial(33))*R(34,30)
    check(e4<55)
    D=R(Q*2048,55)
    M=D/2**128
    ec=29*262144
    check((ec,29*2048)==(7602176,59392))
    wd=R(2*(2**261+29*2048),D)
    wn=4*(R(1+ec,M)+R(1,2**98)*(1+R(ec,M)))
    a=R(1,2**87);b=R(1,2**95)
    check(wd<a and wn<b and a<1)
    check((1+b)<2*(1-a))
    check(2048*55*Q+29*2048<2**361)
    check(2048*55*Q*128+ec<2**368)
    rel=(a+b)/(1-a)
    pos=(3+H)*rel
    neg=rel+b/(2*(1-a))+2*a*(1+rel)+8/D+H*rel
    check(max(pos,neg)<R(1,2**85))
    multiplicities=sorted((2*(16//(i+abs(j)))for i in range(17)for j in range(-16,17)
          if (i>0 or j>0)and i+abs(j)<=16 and math.gcd(i,j)==1),reverse=True)
    check(len(multiplicities)==160 and sum(multiplicities)==544 and sum(multiplicities[:7])==126)
    return dict(dtype='BF16 x 4',mass_ratio_max=str(wd),numerator_ratio_max=str(wn),
        alpha=str(a),beta=str(b),positive=str(pos),strict_negative=str(neg),
        maximum_mass_magnitude_bits=361,maximum_signed_point_magnitude_bits=368,
        certified_separation=str(R(1,2**85)),sum_largest_seven=sum(multiplicities[:7]),
        worst_seven_bytes=64*sum(multiplicities[:7]),threshold='1/10',scope='valid selected records only')
if __name__=='__main__':print(json.dumps(proof(),sort_keys=True,indent=2))
