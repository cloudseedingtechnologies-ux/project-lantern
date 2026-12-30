"""Independent dyadic arithmetic for the recorded, finite synthetic grid.
All real arithmetic uses integers and Fraction. Host floating point only packs/unpacks
already representable words. The tested ranges lie far below overflow."""
from fractions import Fraction as F
from functools import lru_cache
import math, struct

D=1<<112
def need(x,msg):
    if not x:raise ValueError(msg)
@lru_cache(None)
def power(e):return F(1<<e) if e>=0 else F(1,1<<(-e))
def lg(x):
    need(x>0,'log domain')
    e=x.numerator.bit_length()-x.denominator.bit_length()
    return e-int(x<power(e))
def step(x,p=53):
    return power(max(-1022 if p==53 else -126,lg(abs(x)))-p+1)
@lru_cache(65536)
def rn(x,p=53):
    if x==0:return F(0)
    y=abs(x);dx=step(y,p)
    q,r=divmod(y,dx)
    q+=int(2*r>dx or 2*r==dx and (q&1))
    return (-q if x<0 else q)*dx
def asbytes(x):
    f=float(x)
    need(F(f)==x,'unexpected inexact output')
    return struct.pack('<d',f)
def doubles(b):return tuple(F(f) for f in struct.unpack('<%dd'%(len(b)//8),b))
def word(x):return asbytes(x)[::-1].hex()
@lru_cache(16384)
def bf(w):
    e=(w>>7)&255
    need(e<255,'finite BF16')
    return (-1 if w&32768 else 1)*((w&127)+(128 if e else 0))*power(max(1,e)-134)
@lru_cache(32768)
def up2(x):
    need(x>=0,'up2 input')
    if x==0:return F(0)
    # The audited charges all lie in the normal range. Recompute spacing after *each* bump.
    y=rn(x);need(y>=power(-1022),'domain of audited nonzero charges')
    y+=step(y)
    return y+step(y)
@lru_cache(8192)
def root_plus_two(x):
    if x==0:return F(0)
    ulp=power(lg(x)//2-52)
    q=math.isqrt(x//(ulp*ulp))
    mid=(2*q+1)*ulp/2
    q+=int(x>mid*mid or x==mid*mid and q&1)
    return up2(q*ulp)
@lru_cache(8192)
def abs_charge(error,axis):
    # Inactive columns run through the same upward additions in 407.
    if error==0:return F(0)
    s=up2(error*error)
    for _ in range(64-axis):s=up2(s)
    return root_plus_two(s)
@lru_cache(16384)
def weight_charge(radii,axis):
    norm=abs_charge(F(1),axis)
    b=F(0)
    for rad in radii:
        # Scope check on the archived radii also verifies both integer-to-f64 casts are exact.
        need(0<=rad<1<<53,'unexpected radius')
        if rad:
            rounded=up2(up2(F(rad))/D)
            b=up2(b+up2(rounded*norm))
    return b
@lru_cache(32768)
def link4(y,axis):
    half=F(0) if rn(y)==y else step(y)/2
    return abs_charge(half,axis)
def words(y,p,axis,bw):
    nominal,final=rn(y),rn(y,p)
    a=link4(y,axis)
    bo=abs_charge(abs(rn(nominal-final)),axis)
    ep=up2(up2(bw)+up2(a))
    return nominal,final,(F(0),bw,F(0),a,bo,ep)
def packed(x,axis):
    return bytes(axis*8)+asbytes(x)+bytes((63-axis)*8)

@lru_cache(None)
def exppair(g):
    # Proof of the 407 branch is restricted to the measured large gaps.
    if not g:return (D,D,'max')
    if g>=65536:return (0,1,'huge')
    l=(g*D)//1;u=-((-g*D)//1)
    ln2hi=0xb17217f7d1cf79abc9e3b39803f3
    need(113*ln2hi<=l<=u<=1<<128,'unhandled domain')
    if u==1<<128:return (D,1,'ceiling_wrapped')
    return (0,1,'ordinary')
@lru_cache(2048)
def interval(a,b,L,H,early):
    need(0<=a<=H and 0<=b<=L and max(L,H)<(1<<126),'ratio domain')
    lo=(a*D)//H
    q,r=divmod(b*D,L)
    hi=q+int(bool(r) or early)
    mid=(lo+hi)//2
    return lo,hi,mid,max(0,hi-mid,mid-lo)

@lru_cache(None)
def fast_pass_tail(gap):
    # 397 lines 173–198 and 407 lines 881–924. Negative exponent within the one valid tail cell.
    need(gap==708+F(190,256),'unexpected pass-tail gap')
    x=-gap;inv,hi,lo=[rn(F(s)) for s in ('1.44269504088896340736','0.69314718055994530942','2.3190468138462995584e-17')]
    k=int(rn(rn(x*inv)-F(1,2)))
    need(k==-1022,'fast exponent')
    r=rn(rn(x-rn(k*hi))-rn(k*lo))
    p=rn(F(1,math.factorial(12)))
    for i in range(11,-1,-1):p=rn(rn(p*r)+rn(F(1,math.factorial(i))))
    return rn(p*power(k))

def controls():
    # Tested separately from the raw records, deliberately including exact unit and both sides.
    table=[]
    for axis in (0,63):
        for z in (-1,0,1):
            y=1+F(z,D)
            a=link4(y,axis)
            need(rn(y)==1 and rn(y,24)==1 and rn(y,8)==1,'control nominal')
            need((a==0)==(z==0),'zero criterion')
            if z:need(a==abs_charge(power(-54 if z<0 else -53),axis),'binade')
            table.append(dict(axis=axis,offset=z,charge_hex=word(a)))
    for p in (53,24,8):
        for sign in (-1,1):
            t=sign*(1-power(-p-1))
            need(rn(t,p)==sign and rn(t-sign*power(-p-20),p)==sign*(1-power(-p)),'tie parity')
    need(link4(1-F(1,D),0)!=link4(1-F(1,D),63),'inactive-column bumps')
    need(rn(power(-1075))==0 and rn(3*power(-1075))==2*power(-1074),'subnormal ties')
    return table
