"""Deterministic stress cases for the budget. No model, device, or general fsum claim."""
from fractions import Fraction as F
from itertools import permutations
import math,json,struct
def check(cond):
    if not cond:raise ArithmeticError("witness")
def bf16(x):
    b=struct.pack('>f',float(x))
    return b[2:]==bytes(2) and F(struct.unpack('>f',b)[0])==x
def main():
    report=[]
    for v0,powers in [([2**65,544,-2**65],[0,-65]),([2**65,2**66,-3*2**65,544],[0,-67])]:
        for e in powers:
            s=F(2)**e;seq=ok=first=0;peaks=set();fs=set()
            for n,v in enumerate(permutations(v0),1):
                exact=[s*x for x in v]
                check(all(bf16(x) for x in exact) and sum(exact)==544*s)
                t=[float(x/544) for x in exact]
                cur=peak=0.
                for a in t:cur+=a;peak=max(peak,abs(cur))
                peaks.add(peak.hex())
                rounded_sum=sum(map(F,t))
                check(F(math.fsum(t))==rounded_sum)
                seq+=F(cur)==s; ok+=rounded_sum==s
                first+=F(math.fsum(map(float,exact))/544)==s
                fs.add(str(rounded_sum/s))
            check(first==n)
            if n==6:check(seq==2 and ok==6 and len(peaks)==1)
            else:check(ok==0 and fs=={'-15'})
            report.append(dict(scale_e=e,raw=v0,orders=n,peak_values=sorted(peaks),
                sequential_success=seq,fsum_success=ok,fsum_of_terms_over_target=sorted(fs),
                fsum_numerator_first_success=first))
    # This E is itself an exactly specified dyadic number; h=1, y=1-E.
    E=F(1./11);y=1-E
    check(11*E>1 and float(E)*11==1 and 10*abs(1-y)>y)
    # The omitted token can have arbitrarily small mass and unbounded value.
    omitted=F(1,1024);v=-1023
    check((1-omitted)*1+omitted*v==0)
    # Scale to zero by a final return conversion. Half the smallest BF16
    # subnormal rounds to 0 under ties-to-even, although target > 0.
    half=F(2)**-134;check(half>0 and 10*abs(half-0)>half)
    return dict(permutations=report,gate_rounding=dict(E=str(E),true_excess=str(11*E-1),
          float_11E=11*float(E),target=str(y)),
          omitted_zero=dict(omitted_mass=str(omitted),value=v,active_mean=1,target=0),
          final_cast=dict(exact=str(half),bf16_RNE=0))
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
