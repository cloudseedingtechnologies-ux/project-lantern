"""Exact synthetic receiver for conditional V72 inequalities.
All dimensions are Euclidean. 64D vectors are described by their exact
coefficients along the all-ones and alternating-sign orthogonal axes.
No arithmetic or performance claim about Cobalt's local binary is assumed.
"""
from fractions import Fraction as F
from itertools import product
from functools import lru_cache
from collections import Counter
import json

def require(p):
    if not p:
        raise ArithmeticError("unexpected mathematical result")

def inside(x, y, limit):
    return limit >= 0 and x*x+y*y <= limit*limit

@lru_cache(None)
def components(k, j, L):
    # z = 99/128 all ones. Apply 99*y-100*z and divide the
    # vector norm by 8*99/128 throughout. m in [L,1].
    s, t = abs(k), j-10
    c = s+t
    v72 = max(c, 0)
    signed = max(c, L*c)
    q = F(0) if s == 0 else max(L, min(1, (L+1)/2 + (1-L)*F(t, 2*s)))
    def split(a):
        return (a*k, max(abs(m-a)*s+m*t for m in (L, 1)))
    mid = split((L+1)/2)
    opt = split(q)
    return v72, signed, mid, opt

def oracle(b, A, k, j, l, n, r, u):
    # The worst case over masses in their independent intervals is at
    # a vertex by convexity. At fixed masses the two unknown residual
    # vectors can align with the combined residual, attaining the bound.
    for m, p in product((l, 1), (u, 1)):
        x = -A + m*k + (0 if b else p*n)
        y = p*n if b else 0
        if not inside(x, y, 10*A + m*(10-j) + p*(10-r)):
            return False
    return True

def grid(b):
    totals=Counter()
    ks=(-64,-32,-16,-8,0,8,16,32,64)
    pages=list(product(ks, (0,4,12), (F(0),F(1,2),F(1))))
    for A,(k,j,l),(n,r,u) in product((1,2,4,8,16),pages,pages):
        v,s,mm,oo=components(k,j,l)
        w,t,nn,pp=components(n,r,u)
        def test(first, second):
            x,f=first
            y,g=second
            return inside(-A+x+(0 if b else y), y if b else 0, 10*A-f-g)
        reported = v+w <= 9*A
        signed = s+t <= 9*A
        mid = test(mm,nn)
        opt = test(oo,pp)
        good=oracle(b,A,k,j,l,n,r,u)
        require(not reported or signed)
        require(not (signed or mid) or opt)
        require(not opt or good)
        if not b:
            require(good==opt)
        totals.update(dict(cases=1,reported_rule_pass=reported,signed_pass=signed,
                           midpoint_pass=mid,optimized_pass=opt,all_safe=good,
                           extra_pass=opt and not reported,
                           safe_held=good and not opt,unsafe_pass=opt and not good))
    return dict(totals)

def distinct_example():
    # h=(1,...,1). Normalize the 64D norm by 8. Inputs are exact BF16.
    A=5
    R=F(1,10)
    D=F(99,100)
    xa=D-1
    xs=[D*v-1 for v in (F(3,2),F(1,2))]
    slack=A*(R-abs(xa))
    debt=sum(max(0,abs(x)-R) for x in xs)
    anchor=A*xa
    rest=-A*R
    for x in xs:
        q=(abs(x)-R)/(2*abs(x))
        anchor+=q*x
        rest+=max(abs(m-q)*abs(x)-m*R for m in (0,1))
    require(debt>slack and abs(anchor)+rest<0)
    ys=[(A+F(3,2)*m+F(1,2)*p)/(A+m+p) for m,p in product((0,1),repeat=2)]
    loss=max(abs(y-1)/y for y in ys)
    require(loss==F(1,11))
    return dict(debt=str(8*debt),slack=str(8*slack),
                split_margin=str(8*(abs(anchor)+rest)),max_relative_error=str(loss))

def boundary_controls():
    # The exact target is derived directly from the value and mass records.
    z=F(99,128)
    v=F(81,128)
    err=lambda h,y: abs(y-h)/y
    y=(z+v)/2
    require(err(z,y)==F(1,10))
    # A rounded-to-nearest binary64 mass can fall below the true upper
    # endpoint. In the scaled gate the debt is 9*m and the slack is 9.
    m=1+F(1,2**54)
    mis=F(float(m))
    require(mis==1 and 9*mis<=9 and 9*m>9)
    true=(z+m*v)/(1+m)
    require(err(z,true)>F(1,10))
    # Certifying a binary64 candidate before BF16 rounding is insufficient.
    # Exact uniform two-token average and nearest BF16 neighbors.
    target=(z+F(163,256))/2
    before=F(6353,8192)
    b0,b1=F(198,256),F(199,256)
    require(b0<before<b1 and b1-before<before-b0)
    require(err(before,target)<F(1,10)<err(b1,target))
    require(abs(99*target-100*before)<=10*before)
    require(abs(99*target-100*b1)>10*b1)
    return dict(equality_error=str(err(z,y)),mass_rounded_down_error=str(err(z,true)),
                candidate_error=str(err(before,target)),returned_bf16_error=str(err(b1,target)))

def needle():
    # 16 value vectors of ones, 1 omitted vector alternating 1±1/8.
    # All logits are zero, hence masses 16 and 1 on the same scale.
    r=F(1,136)
    r2=r*r/(1+r*r)
    require(r2==F(1,18497) and F(1,200)**2<r2<F(1,100)**2)
    # Euclidean C upper bound via triangle, normalized by 8.
    R=F(1,10)
    C=F(1,100)+F(99,800)
    require(max(0,C-R)<=16*(R-F(1,100)))
    threshold=F(1,128)
    require(0<threshold<2*r)
    return dict(error_squared=str(r2),returned_contrast="0",
                exact_contrast=str(2*r),threshold=str(threshold),
                passes_vector_gate=True,same_threshold_decision=False)

if __name__=="__main__":
    results=dict(same_axis=grid(False),orthogonal_omitted_axes=grid(True),
                 page_pair=distinct_example(),edge_cases=boundary_controls(),needle=needle())
    print(json.dumps(results,sort_keys=True,indent=2))
