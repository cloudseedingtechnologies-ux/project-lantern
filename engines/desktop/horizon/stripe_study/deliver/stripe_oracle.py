"""Separate unrestricted verification. Direct physical projection and signed Taylor intervals."""
from pathlib import Path
import json,sys,math
from functools import lru_cache
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stripe_inputs import samples,physical,sha,need
# Integer interval width well below 2^-1200. For |x|<=4 the Lagrange
# remainder after degree 320 is <=55*4^321/321!. e^4<55 follows by bounding
# the tail of the exponential series at 4 with a geometric majorant.
F=1300
n=320
D=math.factorial(n+1)<<(9*n)
ERROR=(55*4**(n+1))<<(9*n)
C=tuple(D//(math.factorial(j)<<(9*j))for j in range(n+1))
@lru_cache(None)
def bounds(s):
    need(-2048<=s<=2048,'score')
    if not s:return 1<<F,1<<F
    y=0
    for a in reversed(C):y=y*s+a
    l=((y-ERROR)<<F)//D
    h=-((-(y+ERROR)<<F)//D)
    need(0<l<h<=l+2,'point')
    return l,h
def rom_reference(r,shift):
    b=r.beam.public()
    k=1<<shift;u=1<<(11-shift)
    addresses=[*range(k),*(j*k for j in range(-u,u+1))]
    total=len(addresses);need(len(b)==total*103,'factor bank')
    for j,x in enumerate(addresses):
        z=int.from_bytes(b[83*j:83*j+83]+b[83*total+20*j:83*total+20*j+20],'little')
        l,h=bounds(x)
        need(l>>(F-816)==h>>(F-816)==z,('floor',j,x))
    return dict(digest=sha(b),verified=total)
def project(rows,q):
    out={}
    for x,y,u,v,w,z in rows:
        s=x*q[0]+y*q[1]
        c=out.setdefault(s,[0]*5)
        c[0]+=1;c[1]+=u;c[2]+=v;c[3]+=w;c[4]+=z
    return out
def ranges(g):
    low=[0]*5;high=[0]*5
    for s,row in g.items():
        a,b=bounds(s)
        for j,v in enumerate(row):
            low[j]+=(a if v>=0 else b)*v
            high[j]+=(b if v>=0 else a)*v
    return list(zip(low,high))
def sign(pair):
    l,h=pair
    if l>0:return 1
    if h<0:return -1
    return 0
def scale(p,k):
    l,h=p
    return (l*k,h*k)if k>=0 else (h*k,l*k)
def sub(p,q):return p[0]-q[1],p[1]-q[0]
def square(p):
    l,h=p
    return (0 if l<=0<=h else min(l*l,h*h)),max(l*l,h*h)
def affine_sign(g,p,j,coef,M):
    v=sign(sub(scale(p[j+1],coef),scale(p[0],M)))
    if v:return v
    if all(row[j+1]*coef==row[0]*M for row in g.values()):return 0
    raise ArithmeticError(('oracle needs more precision',j,M))
def value(w):
    e,k=divmod(w,128)
    return (128+k)<<(e-1) if e else k
def word(g,p,j):
    s=affine_sign(g,p,j,1,0)
    if not s:return 0,0,'zero'
    first=0;last=0x3f80;tie=False
    while first!=last:
        m=(first+last)//2
        side=affine_sign(g,p,j,s<<127,value(m)+value(m+1))
        if not side:first=m+(m&1);tie=True;break
        if side<0:last=m
        else:first=m+1
    return first+(32768 if s<0 else 0),s*value(first),'tie'if tie else 'strict'
def truth(rows,q):
    g=project(rows,q);p=ranges(g)
    ans=[word(g,p,j)for j in range(4)]
    gl=gu=0
    for j,(_,z,_)in enumerate(ans):
        y=scale(p[j+1],1<<126)
        l,h=sub(square(y),scale(square(sub(y,scale(p[0],z))),100))
        gl+=l;gu+=h
    if gl>=0:decision='YES'
    elif gu<0:decision='IMPOSSIBLE'
    else:raise ArithmeticError('reference boundary')
    return dict(words=tuple(i[0]for i in ans),contacts=tuple(i[2]for i in ans),gate=decision)
def reference():
    ans={}
    for key,wire,qs in samples():
        rows=physical(wire)
        ans[key]=dict(raw=sha(wire),calls=[dict(q=q,**truth(rows,q))for q in qs])
    return ans
if __name__=='__main__':print(json.dumps(reference(),sort_keys=True,separators=(',',':')))
