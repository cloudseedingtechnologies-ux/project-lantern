"""Reduced model for 411's one-axis fixtures, no engine code.

Works in exact rationals. Rounded operations explicitly map back onto the
specified binary grid. Applies only to recovered finite inputs, scale 1,
no representations lost and no skipped pages. No general router here.
"""
from fractions import Fraction as F
import struct, math
from functools import lru_cache as cache
from arithmetic import need, rn, lg, step, power, word, asbytes, packed
Z=F(0);O=F(1);U=power(-1074)
def frombits(t):return F(struct.unpack('>d',bytes.fromhex(t))[0])
A=frombits('3fe62e42f8000000')
BLO=frombits('3e4be8e7bcd5e4f1')
BHI=frombits('3e4be8e7bcd5e4f2')
INV=rn(F('1.4426950408889627'))
@cache(32768)
def nxt(x,p=53):
    need(x>=0,'nonnegative successor')
    return x+step(x,p) if x else power({53:-1074,24:-149,8:-133}[p])
@cache(32768)
def prev(x):
    if not x:return Z
    e=lg(x)
    return x-power(max(-1074,e-52-int(x==power(e))))
@cache(32768)
def y_up(x):
    if x<=0:return Z
    y=rn(x)
    return nxt(y) if y<x else y
@cache(32768)
def y_dn(x):
    if x<=0:return Z
    y=rn(x)
    return prev(y) if y>x else y
def mul_hi(x):return nxt(rn(x)) if x>0 else Z
def mul_lo(x):return prev(rn(x)) if x>0 else Z
def split(i):
    j=(i//2 if i>=0 else -((-i)//2))
    return power(j),power(i-j)
def join(x,e,high):
    if not x:return Z
    log=lg(x);tot=e+log
    if tot < -1074:return U if high else Z
    a,b=split(tot);z=x*power(-log)
    op=mul_hi if high else mul_lo
    return op(op(z*a)*b)
@cache(256)
def scalar_norm_hi(x):
    # One nonzero component. The exact lower limit is clamped by the maximum.
    if x==0:return Z
    x=abs(x);e=lg(x);m=x*power(-e);q=mul_hi(m*m)
    ee=lg(q)//2
    s=q*power(-2*ee)
    r=rn(1+s)/2
    for _ in range(8):r=rn(r+rn(s/r))/2
    r*=power(ee)
    sh=lg(q)//2
    for _ in range(4):
        if mul_lo((r*power(-sh))**2)>=q*power(-2*sh):break
        r=nxt(r)
    need(r*r>=q,'sqrt upper direction')
    a,b=split(e);h=mul_hi(mul_hi(r*a)*b)
    need(h>=x,'norm upper')
    return h
@cache(128)
def exp_m(g,upper):
    """Small rational reduction and directed brackets on the finite set of tail gaps."""
    k=int(rn(g*INV));need(0<k<(1<<27) and rn(k*A)==k*A and k*A<=g,'range-reduction regime')
    rem=g-k*A
    need(rn(rem)==rem and rem>=mul_lo(k*BLO),'exact reduction')
    a=y_dn(rem-mul_hi(k*BHI));b=y_up(rem-mul_lo(k*BLO))
    need(0<a<=b<F(9,10),'Taylor regime')
    x=a if upper else b
    lo=hi=s=O
    for i in range(1,17 if upper else 18):
        lo=mul_lo(mul_lo(lo*x)/i);hi=mul_hi(mul_hi(hi*x)/i)
        if upper:s=y_up(s-lo if i%2 else s+hi)
        else:s=y_dn(s-hi if i%2 else s+lo)
    need(O/4<s<O,'mantissa')
    return s,-k
@cache(32)
def exponent(g):
    if g==0:
        return O,O,0,prev(prev(O)),O
    if g>65535:
        # All high endpoint exp exponents are far below the minimum binary64 exponent.
        # Only the positively charged zero product and a one-unit upper increment survive.
        need(g<=65536 and abs(rn(g)-g)<=power(-112),'huge gap domain')
        return Z,Z,None,Z,U
    need(rn(g)==g and 708<g<=712,'tail input is exact')
    lo,le=exp_m(nxt(g),False);hi,he=exp_m(prev(g),True)
    need(le==he and lo<=hi,'shared scale')
    return lo,hi,le,join(lo,le,False),join(hi,he,True)
@cache(2000)
def denominator(gaps,defer_min):
    l=h=Z;n=0
    for g in gaps:
        _,_,_,low,high=exponent(g)
        l=y_dn(l+low)
        if high==U and defer_min:n+=1
        else:h=y_up(h+high)
    if n:
        need(n<1<<53 and rn(n*U)==n*U,'integer batch')
        h=y_up(h+n*U)
    return max(l,O),h,n
@cache(512)
def weight(g,L,H):
    a,b,k,_,_=exponent(g)
    if k is None:return Z,Z,None,Z,Z
    l=mul_lo(a/H);u=mul_hi(b/L)
    if k==0:u=min(u,O)
    need(l<=u,'ordered')
    m=rn((l+u)/2);r=max(y_up(m-l),y_up(u-m))
    return m,r,k,l,u
@cache(4096)
def term(g,L,H,v):
    if not v:return Z,Z,Z
    if g>65535:
        # The scaled mantissa interval has positive radius, but the product rounds to zero.
        return Z,U,U
    m,r,k,l,u=weight(g,L,H)
    need(abs(v)/power(lg(abs(v))) in (O,F(3,2)),'V mantissa domain')
    bw=join(mul_hi(r*scalar_norm_hi(v)),k,True)
    e=lg(m)+k+lg(abs(v))
    exact=m*power(k)*v
    frac=abs(exact)/power(e)
    need(1<=frac<4,'normalized product')
    high=rn(frac);low=abs(frac-high)
    need(rn(low)==low,'product residual')
    if e<-1075:
        y,err=Z,U
    else:
        s,t=split(e)
        y=(1 if v>0 else -1)*rn(rn(high*s)*t)
        err=2*U if e<-1022 else join(low,e,True)
    need(abs(y-exact)<=err,'scaled-product charge')
    return y,err,bw
@cache(4096)
def body(gaps,vs,defer_min=False):
    L,H,n=denominator(gaps,defer_min)
    acc=err=bw=Z
    for g,v in zip(gaps,vs):
        y,ey,b=term(g,L,H,v)
        bw=y_up(bw+b)
        total=acc+y;acc=rn(total);lost=abs(total-acc)
        err=y_up(err+y_up(ey+(nxt(lost) if lost else Z)))
    a=scalar_norm_hi(err)
    return acc,bw,a,y_up(bw+a),L,H,n
@cache(4096)
def returned(h,bpre,p,all_zero):
    z=rn(h,p)
    out=scalar_norm_hi(nxt(abs(rn(h-z)))) if h!=z else Z
    total=y_up(bpre+out)
    ok=(all_zero and total==0) if z==0 else mul_hi(11*total)<=abs(z)
    if ok:need(11*total<=abs(z),'11E vs actual norm')
    return z,out,total,ok

@cache(4096)
def box(tlo,thi,p):
    # Exact one-axis target hull. A point target equal to zero requires every word zero.
    if tlo==thi==0:return Z,Z,Z,True
    need(tlo<=thi and tlo*thi>0,'target support')
    a,b=sorted((abs(tlo),abs(thi)))
    def ceilgrid(x):
        q=rn(x,p)
        return nxt(q,p) if q<x else q
    z=ceilgrid(9*b/10)
    possible=10*z<=11*a
    if not possible:need(10*ceilgrid(9*a/10)>11*b,'ambiguous format frontier')
    return a,b,z,possible

def accurate(z,lo,hi):
    if lo==hi==0:return z==0
    return max(9*lo,9*hi)<=10*z<=min(11*lo,11*hi) if lo>0 else accurate(-z,-hi,-lo)
def covered(z,b,lo,hi):return b>=max(abs(z-lo),abs(z-hi))
