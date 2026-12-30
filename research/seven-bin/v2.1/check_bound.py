"""Rational checks of the kernel, width of the allowance and a marginal collision."""
from fractions import Fraction as F
from math import comb
import json

def check(c,reason):
    if not c:raise ValueError(reason)

def exp_interval(t,d=30):
    if t<0:
        l,u=exp_interval(-t,d)
        return 1/u,1/l
    q=s=F(1)
    for k in range(1,d+1):
        q*=t/k
        s+=q
    check(t<d+2,"tail range")
    return s,s+q*t/(d+1)/(1-t/(d+2))

lo=F(14,15)
hi=F(76,75)
beta=2*hi*lo/(hi*hi+lo*lo)
eta=(hi*hi-lo*lo)/(hi*hi+lo*lo)
def check_theorem():
    pts=[F(-1),-F(44,67),F(2,7),F(1)]
    kernel={}
    for x in pts:
        v=1+F(1112,1024)*x+F(469,1024)*x*x
        check(((1112+938*x)/1024-v)==(88-174*x-469*x*x)/1024,'derivative')
        check((88-174*x-469*x*x)==(2-7*x)*(67*x+44),'roots')
        a,b=exp_interval(-x)
        check(lo<v*a<=v*b<hi,'quadratic ratio')
        Q=10**10
        kernel[str(x)]=dict(p=str(v),ratio_scaled_1e10=[int(v*a*Q),-int(-(v*b*Q)//1)])
    bound=eta+(1+eta)/128
    check((beta,eta,bound)==(F(2660,2669),F(219,2669),F(3865,42704)),'clean constants')
    check(10*bound<1,'threshold')
    check(eta+(1+eta)/64==F(2113,21352)<F(1,10),'larger cast')
    check((hi-lo)**2/(4*hi*lo)==F(9,5320),'variance radius')
    check(F(9,1330)<((1-F(1,128))/11-F(1,128))**2,'signed sufficient')
    el,eu=exp_interval(F(1))
    check((el+1/eu)/2>F(11,9),'degree one collision')
    l=1/(1+el*el)
    h=el*el/(1+el*el)
    check(11*l<9*h and 11*F(1,8)>10*l and 9*F(1,8)<10/(1+eu*eu),'low orientation')
    check(11*h>10*F(7,8) and 9*eu*eu/(1+eu*eu)<10*F(7,8),'high orientation')
    check(1-2/(9*(el*el-1))>F(965,1000),'raw probe fraction')
    check((eu+1+1/el)/3<F(3,2),'first moment')
    var=((el-1/el)**2+(el-1)**2+(1-1/el)**2)/9
    check(var>F(9,10) and F(1,18)*F(9,10)/(F(3,2)**2)>F(2,100),'grid refusal')
    return dict(critical_points=kernel,beta=str(beta),eta=str(eta),bound=str(bound),
                marginal_collision=True,raw_pair_fraction_greater_than='193/200',
                degree_2_ranks={str(d):comb(d+2,2) for d in (1,4,8,16,32,64,128)})
if __name__=='__main__':
    print(json.dumps(check_theorem(),indent=2,sort_keys=True))
