"""Experimental population of centered signed multiplication recipes."""
from decimal import Decimal,localcontext
from functools import lru_cache
from math import sinh, asinh,acosh,log2,cosh
import time
exec(open('survey.py').read().split('if __name__')[0])
Q=1<<1050
with localcontext() as ctx:
    ctx.prec=355
    z=(Decimal(1)/1024).exp()
    zpow=[z**k for k in range(2050)]
    S=[int((x-1/x)*Q) for x in zpow];C=[int((x+1/x)*Q) for x in zpow]

def mass(h,w=0):
    value=Q
    for k in h:value=value*S[k]//Q
    if w:value=value*C[w]//Q
    return value

def measure(p):
 n=len(p);assert n%2==0 and p==p[::-1]
 return sum(a*b for a,b in zip(p[:n//2],C[n-1:0:-2]))
def center(p,width,w=0):
 assert len(p)+w<=width and (width-len(p)-w)%2==0
 gap=(width-len(p)-w)//2
 if w:
    p=[a+b for a,b in zip([0]*w+p,p+[0]*w)]
 return [0]*gap+p+[0]*gap
def sortkey(h):return tuple(sorted(h))
def tag(h):
 return ''.join(str(h.count(i)) for i in range(1,max(h)+1))
def libinit(fname):
 seen=set()
 for line in open(fname):
    words=line.split()
    h=tuple(parse(words[-1]));assert len(h)==int(words[0]); assert sum(h)==int(words[2])
    if h in seen:continue
    seen.add(h)
    M=2.0**(-float(words[1]))
    yield h,sum(h),M,int(words[3]),int(words[4])
library=list(libinit('catalog.txt'))
@lru_cache(maxsize=5000)
def prep(h):
 p=profile(h)
 return tuple(p)
def assemble(h,k,u,w,width):
 p=prep(h)
 for shift in (k,u):
    if shift:
        pad=(0,)*shift
        p=tuple(a-b for a,b in zip(pad+p,p+pad))
 return center(list(p),width,w)
def search(res,width,allow=2):
 t=res/Q
 out=[]
 for h,d,v,e,peak in library:
    if v<.1*t or v>1200000*t:continue
    free=width-d-1
    if free<0:continue
    if len(h)%2:
        if v>512*t:continue
        mode=1
    else:mode=0
    if not mode:
        a=0
        if free%2==0:
            out.append((abs(v/t-1),h,0,0,0,e))
        if free and 2*v<=t<2*v*cosh(free/1024):
            a=round((acosh(t/(2*v))*1024-(free%2))/2)*2+free%2
            if a>0: out.append((abs(2*v*cosh(a/1024)/t-1),h,0,0,a,e*1.4))
    if not mode and allow<2:continue
    for k in ((0,) if mode else range(1,min(64,free//2)+1)):
        m=v if mode else v*2*sinh(k/1024)
        u0=max(1,k)
        maxu=min(256,free-k)
        if m*2*sinh(u0/1024)>t*1.5 or m*2*sinh(maxu/1024)*7<t:continue
        est=1024*asinh(t/(2*m))
        # centered once
        j=(free-k)%2
        u=int(round((est-j)*.5))*2+j
        if u0<=u<=maxu:
            out.append((abs(2*m*sinh(u/1024)/t-1),h,k,u,0,e*(1.414 if mode else 2)))
        if k: continue
        # mirror terms
        a=max(u0,int(1024*asinh(t/(4*m*cosh((free-k)/1024)))))
        b=min(maxu,int(1024*asinh(t/(4*m))))
        for u in range(a,b+1):
            z=4*m*sinh(u/1024)
            if z>t:continue
            j=(free-k-u)%2
            w=round((acosh(t/z)*1024-j)/2)*2+j
            if w>0 and u+k+w<=free:
                out.append((abs(z*cosh(w/1024)/t-1),h,k,u,w,e*(2 if mode else 2.82)))
 return out

def fit(cap,target,bits,verbose=False,mode=0):
 width=len(cap)
 residual=target
 current=[0]*width
 steps=[]
 for it in range(60):
    if abs(residual)<Q>>bits:break
    z=1 if residual>0 else -1
    options=search(abs(residual),width)
    limit=cap[:width//2]
    rem=current[:width//2]
    if mode==0:options.sort(key=lambda t:(t[0]+1e-10)*(t[-1]**2))
    else:options.sort()
    best=None
    for n,(dist,h,k,u,w,norm) in enumerate(options):
        if dist>.75 or n>1500:break
        if best and n>32:break
        a=assemble(h,k,u,w,width)
        j=0
        for c,s,r in zip(limit,rem,a):
            if abs(s+z*r)>c:break
            j+=1
        if j<len(limit):continue
        mid=[s+z*r for s,r in zip(rem,a)]
        penalty=max(abs(s)/c for s,c in zip(mid,limit))
        weight=sum((s/c)**2 for s,c in zip(mid,limit))
        score=log2(dist+1.e-13)+1.2*log2(norm)+penalty*6+weight*.13
        if not best or score<best[0]:
            best=(score,n,mid,h,k,u,w)
    if not best:break
    _,n,mid,h,k,u,w=best
    current=mid+mid[::-1]
    residual-=z*mass(h+tuple(r for r in (k,u) if r),w)
    steps.append((z,tag(h),k,u,w))
    if verbose: print(it,'bits',round(-log2(abs(residual)/Q),3),'peak',max(map(abs,mid)),f'best {n}',steps[-1],flush=True)
 return steps,current,residual
def budget(h,width=None,method=1):
 width=width or sum(h)+1
 p=center(profile(h),width)
 assert len(p)==width
 counts=[max(1,(abs(x)+127)//128) for x in p[:width//2]]
 assert sum(counts)<=1024
 for _ in range(1024-sum(counts)):
    def objective(i):
        cap=128*counts[i]
        if method==1:
            return min(cap//2,cap-abs(p[i]))*(1+(1-2*i/width)**2)
        if method==2:return min(cap//3,cap-abs(p[i]))*(1+(1-2*i/width)**2)
        if method==3:return (cap-abs(p[i]))*1.
        if method==4:return (cap-abs(p[i]))*(1+(1-2*i/width)**2)
    i=min(range(len(counts)),key=objective)
    counts[i]+=1
 counts=counts+counts[::-1]
 return p,counts
def run(f='slope.txt',order=102,method=1,verbose=True):
 h=get(f,order)
 p,counts=budget(h,method=method)
 D=measure(counts)
 for coeff,num,den in ([(2,60,99),(1,300,99)] if method==1 else [(3,10,33),(1,100,33)]):
    cap=[min(128*c//coeff,128*c-abs(u) if coeff>1 else 128*c) for c,u in zip(counts,p)]
    start=time.monotonic()
    steps,profile0,res=fit(cap,D*num//den>>126,351,verbose)
    print('summary',f,order,method,coeff,len(steps),min(cap),-log2(abs(res)/Q),time.monotonic()-start,flush=True)
if __name__=='__main__':run()
