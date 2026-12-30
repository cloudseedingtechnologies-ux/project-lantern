"""Direct row Taylor intervals for a fixed integer query. No producer imports."""
from math import factorial
from functools import cache
import struct
N=121
BASE=(1<<(9*N))*factorial(N)
SCALE=1<<126
def need(v,m):
    if not v:raise ArithmeticError(m)
@cache
def weight(t):
    need(abs(t)<=128,'radius')
    s=sum(t**j*(BASE//(factorial(j)<<(9*j)))for j in range(N+1))
    # |t/512| <= 1/4. exp(1/4) < 2, so a conservative integer radius follows.
    r=2*abs(t)**(N+1)//(512*(N+1))+1
    return s-r,s+r
def sqr(lo,hi):
    need(lo<=hi,'order')
    return (0 if lo<=0<=hi else min(lo*lo,hi*hi),max(lo*lo,hi*hi))
def scaled(lo,hi,m,n,bits):
    need(m>0 and n>=m,'den')
    return [(lo<<bits)//(n if lo>=0 else m),-((-hi<<bits)//(m if hi>=0 else n))]
def oracle(raw):
    need(len(raw)==20480,'input')
    L=[0]*5;H=[0]*5
    for k,*vs in struct.iter_unpack('<5h',raw):
        need(-128<=k<=128 and all(-128<=v<=128 for v in vs),'physical')
        lo,hi=weight(k)
        for j,v in enumerate([1]+[x*SCALE for x in vs]):
            L[j]+=min(lo*v,hi*v);H[j]+=max(lo*v,hi*v)
    d,e=L[0],H[0]
    need(0<d<=e,'positive mass')
    need(e<2*L[1] and H[1]<d,'first')
    need(all(2*max(abs(a),abs(b))<d for a,b in zip(L[2:],H[2:])),'other')
    norm_lo=norm_hi=err_lo=err_hi=0
    for j in range(1,5):
        l,h=L[j],H[j]
        a,b=sqr(l,h);norm_lo+=a;norm_hi+=b
        c,f=sqr(l-e,h-d) if j==1 else (a,b)
        err_lo+=c;err_hi+=f
    slack_lo=norm_lo-100*err_hi
    slack_hi=norm_hi-100*err_lo
    need(slack_lo>0 or slack_hi<0,'strict sign required')
    return dict(nearest=[1,0,0,0],outcome='YES' if slack_lo>0 else 'IMPOSSIBLE',
         coordinates_400=[scaled(l,h,d,e,400)for l,h in zip(L[1:],H[1:])],
         margin_256=scaled(slack_lo,slack_hi,d*d,e*e,256),
         relative_margin_256=scaled(slack_lo,slack_hi,norm_lo,norm_hi,256))
