"""Lantern 2.8 logarithmic endpoint. All proofs in verify() are OFFLINE.

Online T = +/- 2**149, after orienting slopes: load triplet(). On all
other queries use the separate general algorithm. The only endpoint-specific
policy bytes are the four 192-bit words returned by payload(). No input records,
verdicts, decimal exponent approximations or thresholds enter their construction.
"""
from math import factorial
import json

P = 3719380331305866286216058739108733446369618362050
Q = 1368283557784856088289715768754670004710413315681
R = 437348504594245859633526280153270150891066129171
S = 160891523467297141632514216552248655879527569849
LIMIT = 1 << 160

def triplet():
    """Lower, nominal, upper positive homogeneous pairs for exp(1)."""
    return (P,Q), (R,S), (R,S)

def payload():
    """Four 24-byte big-endian words, ready to occupy 96 policy bytes."""
    return b''.join(i.to_bytes(24,'big') for i in (P,Q,R,S))

def _need(b):
    if not b:
        raise ArithmeticError('endpoint proof')

def affine(a,b):
    """Exact sign of a*exp(1)+b when the open interval permits it, else None."""
    _need(type(a)==type(b)==int)
    low=a*P+b*Q
    high=a*R+b*S
    if min(low,high)>=0:
        return int(bool(low or high))
    if max(low,high)<=0:
        return -1
    return None

def pade(n,num=1,den=1):
    """Exact diagonal Pade at num/den, scaled by den**n."""
    _need(type(n)==type(num)==type(den)==int and n>=1 and 0<num<=den)
    a=b=0
    for j in range(n+1):
        u,r=divmod(factorial(2*n-j),factorial(j)*factorial(n-j))
        _need(not r)
        u*=num**j * den**(n-j)
        a+=u
        b+=(-1)**j*u
    _need(0<b<a<3*b or n==1 and a==3*b)
    return a,b

def neighbors(n,d,cap=LIMIT):
    """Strict Stern-Brocot neighbors of an exact rational whose reduced
    denominator exceeds cap. This is an offline compiler primitive."""
    _need(0<d<n and cap>=1)
    a,b,c,f=0,1,1,0
    while d:
        z,rem=divmod(n,d)
        if b+z*f>cap:
            k=(cap-b)//f
            a+=k*c
            b+=k*f
            if a*f>c*b:
                a,b,c,f=c,f,a,b
            return a,b,c,f
        n,d=d,rem
        a,b,c,f=c,f,a+z*c,b+z*f
    raise ValueError('rational fits denominator cap')

def compile_anchor(num=1,den=1):
    """Offline. A verified halt emits a Farey cell, otherwise raise.
    Works also for selected positive rational arguments <= 1."""
    _need(type(num)==type(den)==int and 0<num<=den)
    for n in range(30,81,2):
        a,b=pade(n,num,den)
        c,d=pade(n-1,num,den)
        try:p,q,r,s=neighbors(a,b)
        except ValueError:continue
        if (q>0 and s>0 and max(q,s)<=LIMIT<q+s
                and r*q-p*s==1 and q<=p and r<=3*s
                and p*b<a*q and a*d<c*b and c*s<=d*r):
            return p,q,r,s
    raise ArithmeticError('no anchor within offline search range')

def verify():
    """No input, query-specific target, or previous result required."""
    a,b=pade(30)
    _need((R,S)==pade(29))
    _need((a,b)==(2*P+101*R,2*Q+101*S))
    _need(compile_anchor()==(P,Q,R,S))
    _need(0<max(P,R)<3*LIMIT and 0<min(Q,S)<=max(Q,S)<=LIMIT<Q+S)
    _need(R*Q-P*S==1 and 2*P*S < 2*Q*R)
    _need(Q*S>1<<316 and Q*S<1<<317)
    _need(2*(a*Q-P*b)*S>b)  # even the lower Pade bound is right of midpoint
    _need(affine(Q,-P)==1 and affine(S,-R)==-1)
    _need(affine(0,0)==0 and affine(Q+S,-P-R) is None)
    _need(len(payload())==96)
    _need(tuple(int.from_bytes(payload()[j:j+24],'big') for j in range(0,96,24))==(P,Q,R,S))
    for j in range(316):
        i=(P<<j)//Q
        k=((R<<j)-1)//S
        _need(k-i==int(j==315))
        _need(affine(1<<j,-i)==1 and affine(1<<j,-k-1)==-1)
        if j==315:_need(affine(1<<j,-k) is None)
    return dict(adjacency=R*Q-P*S,rom_bytes=len(payload()),lower=[P,Q],upper=[R,S],
                width_denominator=Q*S,first_ambiguous_denominator=Q+S,
                first_ambiguous_numerator=P+R,dyadic_covered_through=314,
                first_ambiguous_dyadic_exponent=315,
                floor200=(P<<200)//Q,labels_read=0)

if __name__=='__main__':
    print(json.dumps(verify(),indent=2,sort_keys=True))
