"""Independent truth and weight enclosures for the recorded single-axis grid.
Use an atanh series and 320-bit dyadic brackets. Keep huge exponents separate."""
from fractions import Fraction as F
from functools import lru_cache
from math import ceil,floor
from arithmetic import need,power,rn,word
from dyadic import Z,O,U,nxt,prev,exponent,exp_m,weight,y_up,mul_hi,mul_lo
G=1<<320

def ceiling(n,d):return (n+d-1)//d
def ln2_box():
    # 2 atanh(1/3). The tail ratio is strictly below 1/9.
    n=128
    a=sum((F(2,(2*j+1)*3**(2*j+1)) for j in range(n)),Z)
    b=a+F(9,8)*F(2,(2*n+1)*3**(2*n+1))
    return F(floor(a*G),G),F(ceil(b*G),G)
LL,LU=ln2_box()
def exp_minus(x):
    need(0<=x<=1 and (x*G).denominator==1,'Taylor grid')
    y=int(x*G); l=u=low=high=G
    for j in range(1,82):
        l=l*y//(G*j);u=ceiling(u*y,G*j)
        if j&1:low,high=low-u,high-l
        else:low,high=low+l,high+u
        if j==80:right=high
    need(0<low<=right<=G+81,'alternating enclosure')
    return F(low,G),F(right,G)
@lru_cache(None)
def truth(g):
    if g==0:return O,O,0
    k=floor(g/LU)
    need(k==floor(g/LL),'unique exponent')
    l=g-k*LU;u=g-k*LL
    need(0<l<=u<1,'residual')
    bot=exp_minus(u)[0];top=exp_minus(l)[1]
    need(O/2<bot<=top<O and top-bot<power(-285),'precision')
    return bot,top,-k
@lru_cache(None)
def verify_weight(g,m,L,H):
    # For this grid each of at most 131 nonmaximal exponentials is below
    # 2^-1022.  An excess 2^-1014 safely covers the full denominator tail.
    rl,rh,e=truth(g)
    need(g==0 or e<=-1022,'small tail')
    denHi=m+power(-1014)
    need(L<=m and H>=denHi,'denominator')
    if g>65535:
        mid=rn(g)
        lower,upper=prev(mid),nxt(mid)
        if g!=mid:lower,upper=prev(lower),nxt(upper)
        a,ea=exp_m(upper,False);b,eb=exp_m(lower,True)
        need(ea==eb==e and e<-1076 and 0<a<=rl<=rh<=b,'large exponent')
        wl=mul_lo(a/H);wh=mul_hi(b/L)
        wm=rn((wl+wh)/2);wr=max(y_up(wm-wl),y_up(wh-wm))
        need(wr>0 and wm>0 and wm<2 and wr<2,'tiny term assumptions')
    else:
        a,b,e0,_,_=exponent(g);need(e0==e and a<=rl<=rh<=b,'exponential enclosure')
        wm,wr,e0,wl,wh=weight(g,L,H);need(e0==e,'weight scale')
    need(0<=wl<=rl/denHi<=rh/m<=wh and wl<=wm<=wh,'true weight interval')
    need(wm-wr<=wl and wm+wr>=wh,'radius')
    return dict(gap=str(g),maxima=m,denominator_low_hex=word(L),denominator_high_hex=word(H),
                true_exp_scaled_low=str(rl),true_exp_scaled_high=str(rh),scale_pow2=e,
                lower_hex=word(wl),mid_hex=word(wm),upper_hex=word(wh),radius_hex=word(wr))
def truth_interval(gaps,values):
    m=gaps.count(0)
    if m==131:
        j=gaps.index(max(gaps))
        l,h,e=truth(gaps[j])
        a=l*power(e);b=h*power(e)
        x=values[j];return sorted((x*a/(131+a),x*b/(131+b)))
    need(m in (1,2),'scope')
    sign=values[gaps.index(0)]
    if all(x==sign for x in values):return [sign,sign]
    # A conservative interval suffices and avoids printing 65,536-bit integers.
    # E < 131*2^-65535. Error from signed one is 2E/(m+E).
    need(all((x==sign if g==0 else x==-sign) for x,g in zip(values,gaps)),'values')
    return sorted((sign*(O-power(-2048)),sign))
