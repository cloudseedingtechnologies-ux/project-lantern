from bisect import bisect_left
from decimal import Decimal as D, localcontext,Context
from functools import lru_cache
from math import log2
from time import process_time
Q=1<<535
with localcontext(Context(prec=177)):
    z=(D(1)/1024).exp()
    s=[0];c=[2*Q]
    for d in range(1,1100):
        a,b=z**d,z**-d
        s.append(int((a-b)*Q))
        c.append(int((a+b)*Q))
@lru_cache(None)
def poly(steps):
    p=(1,)
    for h in steps:
        z=(0,)*h
        p=tuple(a-b for a,b in zip(z+p,p+z))
    return p
@lru_cache(None)
def bins(width):
    options={}
    for m in range(7,44):
        j=round(.618*m)
        seq=tuple(h for k in (m-1,j-1,m-j-1) for h in range(1,k+1))
        room=width-1-sum(seq)
        if room<3: break
        mass=Q
        for h in seq:
            mass=mass*s[h]//Q
        for u in range(1,min(1+room//3,m+3)):
            for v in range(u,min(1+(room-u)//2,2*m)):
                for h in range(v+((room-u)%2),min(room-u-v+1,4*m),2):
                    d=mass*s[u]*s[v]*s[h]//(Q**3)
                    options[d]=seq+(u,v,h)
    return sorted(options),options
def tune(width,t,exp,cap=128,verbose=False):
    ds,opts=bins(width)
    main=[0]*width
    count=0; steps=[]
    while abs(t)>Q>>exp and count<100:
        index=bisect_left(ds,abs(t))
        for i in sorted(range(max(0,index-16),min(len(ds),index+16)),key=lambda i:abs(ds[i]-abs(t))):
            d=ds[i]; step=opts[d]; p=poly(step);sgn=-1 if t<0 else 1
            if d>=abs(t)*2: continue
            anchor=(width-len(p))//2
            new=[a+sgn*b for a,b in zip(main[anchor:],p)]
            if max(map(abs,new))>cap:continue
            main[anchor:anchor+len(p)]=new
            if verbose: print(count, round(log2(abs(t)/Q),2), round(log2(d/Q),2), len(step)//2, step[-3:],max(map(abs,p)),max(map(abs,main)))
            t-=sgn*d
            steps.append((sgn,len(step)//2,*step[-3:]))
            count+=1
            break
        else: break
    return count,round(log2(abs(t)/Q),2),max(map(abs,main)),steps,main

if __name__=='__main__':
 for w in 256,:
    ds,opts=bins(w); print('width',w,'options',len(ds),'min,max',log2(ds[0]/Q),log2(ds[-1]/Q),'widest',max((round(b/a,2),round(log2(a/Q),2)) for a,b in zip(ds,ds[1:]) if a<Q>>110),process_time())
    H=sum(c[i] for i in range(1,w+1,2))
    for g in {0,2,4,9,11,16,18,20,22,24,25,7}:
        if g:
            a,b,d,steps,main=tune(w,H*g*10//99>>126,220 if w==256 else 345,128 if w==256 else 256,verbose=g==11)
            print(g,a,b,d)
 print(process_time())
