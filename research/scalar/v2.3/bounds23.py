"""Sufficient condition and one-record obstruction. Exponent proof in PROOF.md."""
from math import factorial
from fractions import Fraction as F
import json
def need(x,msg):
    if not x:raise ArithmeticError(msg)
def bounds():
    count=1025**(4*253)*769**(4*4)
    bits=(count-1).bit_length()
    need(253*4+4*3==1024 and 2**(bits-1)<count<=2**bits,'prefix')
    top=sum(F(4**i,factorial(i)) for i in range(21))+F(4**21,factorial(21))/(1-F(4,22))
    need(top<55,'exp(4)')
    d=F(55,2**128);cap=2**99
    eta=(cap+1)*d/(1-d)
    lower=F(1,55**2*2**18*cap)
    need(lower>F(1,2**129),'norm')
    enclosure=(2*eta+F(1,256)*(1+eta)+F(1,16))/(1-eta)
    need(enclosure<F(1,15)<F(1,10),'strict')
    # 15th difference in ticks, at q=1.  1/512 < 1 and exp(x)-1 <= x/(1-x).
    need(F(1,511)**15/(128*2048)*F(11,10)<F(1,2**133),'no BF16 for the extra negative control')
    return dict(prefix_rows=1024,lower_bound_bits=bits,lower_bound_bytes=(bits+7)//8,
        min_slots=(bits+4095)//4096,constant_count_model=1024,threshold_kappa=cap,
        eta=str(eta),bound=str(enclosure),ceiling='1/15',isolated_impossible_order=15)
if __name__=='__main__':print(json.dumps(bounds(),indent=2,sort_keys=True))
