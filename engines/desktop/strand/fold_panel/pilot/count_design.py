"""Small orientation search. No candidate, prior data or public inputs."""
from collections import Counter
import math
from bisect import bisect_right
from functools import lru_cache


def coeff(m,u,n,start=2):
    p=[1]
    for j in range(n):
        h=1+(j*u+start)%m
        p=[x-y for x,y in zip([0]*h+p,p+[0]*h)]
    return p


def mass(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


@lru_cache(None)
def weights(q):
    out=[]
    for k in range(-128,129):
        x=1<<640
        for t in range(192,0,-1):
            x=(1<<640)+x*q*k//(512*t)
        out.append(x)
    return out


def stencil(m,step):
    s=[0]*257
    a=(256-m*step)//2
    for j in range(m+1):
        s[a+j*step]=math.comb(m,j)*(-1)**(m-j)
    return s


def build(q,shape,deg,coeff,shift,base,extra):
    p=shape
    if len(p)>257:return None
    k0=(257-len(p))//2+shift
    if k0<0 or k0+len(p)>257:return None
    p=[0]*k0+p+[0]*(257-len(p)-k0)
    w=weights(q)
    N=mass(p,w)<<126
    D=coeff*N//10
    if N<0:return None
    c=[max(base,(4*abs(x)+127)//128)for x in p]
    for idx in extra:c[idx]+=1
    for s in range(256//deg,max(1,128//deg),-1):
        small=stencil(deg,s)
        u=mass(small,w)
        if u*100>N:continue
        for a in [1,2,3,4,5,6,8,10,12,16,24,36]:
            st=[v*a for v in small]
            plus=[c[i]+max(0,st[i])for i in range(257)]
            minus=[c[i]+max(0,-st[i])for i in range(257)]
            n=2048-sum(plus)
            if n<1:break
            z=D-mass(minus,w)-a*u//2
            t=bisect_right(w,z//n)-1
            if t<0 or t>255:break
            dw=w[t+1]-w[t]
            r=(z-n*w[t]+dw//2)//dw
            if not (0<=r<=n):continue
            for v in (plus,minus):
                v[t]+=n-r
                v[t+1]+=r
            if 80000*u*a>N:break
            if 2*dw>=u*a:continue
            if mass(minus,w)<D<mass(plus,w):
                return (s,a,n,t-128,round(math.log2(u*a/N),3))
    return None


if __name__=='__main__':
    choices=[(7,4,16),(18,1,22),(15,4,24),(11,10,24),(7,5,23),(13,1,29),
             (15,14,32),(15,14,33),(9,7,30),(9,8,31),(10,9,33),(11,10,36),(11,10,36)]
    for q,c in enumerate(choices,1):
        p=coeff(*c)
        print(q,c,"slots",sum((4*abs(x)+127)//128 for x in p))
        for b in (9,11):
            for deg in range(10,2,-1):
                rs=[(shift,build(q,p,deg,b,shift,1,[]))for shift in range(-20,21,5)]
                rs=[r for r in rs if r[1]is not None]
                if rs:
                    print(" boundary",b,deg,rs[:2]);break
