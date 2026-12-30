from decimal import Decimal,localcontext,Context
from functools import lru_cache
from bisect import bisect_left
from math import log2
from time import process_time

Q=1<<820
with localcontext(Context(prec=280)):
    root=(Decimal(1)/1024).exp()
    S,C=[0],[2*Q]
    for h in range(1,2301):
        z=root**h
        S.append(int((z-1/z)*Q))
        C.append(int((z+1/z)*Q))

def runs(*lengths):
    return tuple(h for j in lengths for h in range(1,j+1))

@lru_cache(None)
def base(lengths):
    p=(1,)
    for h in runs(*lengths):
        pad=(0,)*h
        p=tuple(u-v for u,v in zip(pad+p,p+pad))
    return p

def prod(lengths, extra=()):
    p=base(tuple(lengths))
    for h in extra:
        pad=(0,)*h
        p=tuple(u-v for u,v in zip(pad+p,p+pad))
    return p

def centered(W,recipe):
    p=prod(recipe[:3],recipe[3:])
    rem=W-len(p)
    assert rem>=0 and rem%2==0
    return (0,)*(rem//2)+p+(0,)*(rem//2)

def coeff(W,recipe):
    p=prod(recipe[:3],recipe[3:])
    return (0,)*((W-len(p))//2)+p[:(len(p)+1)//2]

def value(steps):
    x=Q
    for h in steps:
        x=x*S[h]//Q
    return x

def measure(p):
    n=len(p)
    assert tuple(p)==tuple(p[::-1])
    return sum(u*C[n-1-2*i] for i,u in enumerate(p[:n//2]))+((n%2)*p[n//2]*Q)

def powers(m):
    j=(618*m+500)//1000
    return m-1,j-1,m-j-1

# First version, main prefix only.
@lru_cache(None)
def approx(m):
    return value(runs(*powers(m)))

@lru_cache(None)
def entries(W,m,kind=0):
    a,b,c=powers(m)
    a+=kind%3-1 if kind else 0
    b+=((kind-1)//3)%3-1 if kind else 0
    c=2*m-3-a-b
    abc=a,b,c
    room=W-1-sum(runs(*abc))
    if room<3: return ()
    mass=value(runs(*abc))
    result=[]
    for u in range(1,min(1+room//3,m+5)):
        v_hi=min(2*m+1,1+(room-u)//2)
        for v in range(u,v_hi):
            lo=v+(room-u)%2
            hi=min(room-u-v,4*m+3)
            hi-=(hi-lo)%2
            if hi<lo: continue
            m1=mass*S[u]*S[v]//(Q*Q)
            result.append((m1*S[lo]//Q,m1*S[hi]//Q,m1,lo,hi,abc+(u,v)))
    return result

def nearest(W,target,kind=0):
    out=[]
    for m in range(6,55):
        if approx(m)*8>(target<<30): continue
        if approx(m)<target*3: break
        e=entries(W,m,kind)
        if not e: break
        if e[0][0]>target*2: continue
        lower=upper=None
        for b,d,w,l,h,abcuv in e:
            if d<target:
                if lower is None or d>lower[1]: lower=target-d,d,abcuv+(h,)
            elif b>target:
                if upper is None or b<upper[1]: upper=b-target,b,abcuv+(l,)
            else:
                t=bisect_left(S,target*Q//w,l,h+1)
                t+=(t-l)%2
                for k in (t-2,t):
                    if k>=l:
                        g=w*S[k]//Q
                        out.append((abs(target-g),g,abcuv+(k,)))
        if upper: out.append(upper)
        if lower: out.append(lower)
        if lower and lower[1]*1000<target and not upper: break
    return sorted(out)

def fit(cap,residual,exp,debug=False):
    W=len(cap)
    p=(0,)*((W+1)//2)
    steps=[]
    while abs(residual)>Q>>exp and len(steps)<70:
        sign=1 if residual>0 else -1
        target=abs(residual)
        options=[]
        for kind in (0,2,3,5,6,7,9):
            for i,(err,g,recipe) in enumerate(nearest(W,target,kind)):
                if i>45 or (options and i>12): break
                if options and err*100>target and err*3>options[0][1]*5: break
                if err*10>9*target: break
                c=coeff(W,recipe)
                new=tuple(a+sign*b for a,b in zip(p,c))
                if any(abs(z)>b for z,b in zip(new,cap)): continue
                load=max(1024*abs(z)//b for z,b in zip(new,cap))
                options.append((load+i*9,err,load,g,new,recipe))
            if options: break
        if not options: break
        _,err,load,g,p,recipe=min(options)
        residual-=sign*g
        steps.append((sign,)+recipe)
        if debug: print(len(steps),recipe,'step',round(820-log2(g),2),'rem',round(820-log2(abs(residual)),2),'peak',load,'norm',sum(map(abs,p))*2)
    p=p+p[:W//2][::-1]
    print('exponent',round(820-log2(abs(residual)),2),'peak',max(map(abs,p)),'rows',sum((abs(x)+127)//128 for x in p),'l1',sum(map(abs,p)),'CPU',process_time())
    return steps,p,residual

if __name__=='__main__':
    W=800
    cap=tuple(128*(2+(176<=i<624)) for i in range(W))
    D=measure(tuple(x//128 for x in cap))
    f,p,res=fit(cap,D>>127,390,True)
    print('equal within',abs((D>>127)-measure(p)-res))
