"""Only these function bodies run in the counter alongside Astra's numeric.py."""
SHIFT=1<<126
UNIT=1<<133
P=344
def rectangle(box):
    # The same inclusive rectangle test as the old gate. Both endpoints are necessary.
    dl,dh=box[0]
    if dl<=0:return (),False
    z=[]; w=[]; span=[]
    norm=0
    den=dl+dh
    for lo,hi in box[1:]:
        u=nearest((lo+hi)*SHIFT,den)
        x=lift(u)
        w.append(u)
        if lo!=0 or hi!=0:
            z.append(100*x)
            span.append((lo*(99*SHIFT),hi*(99*SHIFT)))
            norm=norm+x*x
    if len(z)==0:return tuple(w),True
    target=100*norm
    for d in (dl,dh):
        gap=0
        for t,(l,h) in zip(z,span,strict=True):
            a=t*d
            g=max(a-l,h-a)
            gap=gap+g*g
        if gap>target*(d*d):return tuple(w),False
    return tuple(w),True

def nonempty(r):
    return r[1]!=0 or r[2]!=0 or r[3]!=0 or r[4]!=0

def exclude(box,words,nonzero):
    # Lower bound valid simultaneously for all BF16 vectors in [-1,1]^4.
    if nonzero==0:return False
    dl,dh=box[0]
    d=dl+dh
    ds=(dh-dl)*UNIT
    need2=0;size=0;small=True
    for (l,h),w in zip(box[1:],words,strict=True):
        x=lift(w)
        u=max(abs(l),abs(h))<<127
        if u>dl:small=False
        v=abs(((l+h)<<126)-x*d)
        a=max(0,v-((h-l)<<126)-ds)
        scaled=10*a
        need2=need2+scaled*scaled
        size=size+u*u
    return small or need2>size

def folded(coeff,v,fixed,rad,psum,mag):
    # v is a list of columns in the signed Newton basis.
    den,mid,spread=coeff
    out=[]
    for x,w,e,t,M in zip(v,fixed,rad,psum,mag,strict=True):
        a=t*mid
        for u,c in zip(x,w,strict=True):a=a+u*c
        eps=e+spread*M
        out.append(((a-eps)//den,ceil(a+eps,den)))
    return out

def echo(fetch,q,m,core):
    c=fetch('echo',q,m)
    den,values,mid,spread=c
    v,rad,t,M=core
    return folded((den,mid,spread),v,(values,values,values,values,values),rad,t,M)

def exact_mid(fetch,entries,q,r):
    acc=[0,0,0,0,0]
    for k,col in entries:
        ix=fetch('index',k*q,0)
        h=fetch('mid',ix,0)
        for i,x in enumerate(col):acc[i]=acc[i]+h*x
    return [(x-a,x+a) for x,a in zip(acc,r,strict=True)]

def high(fetch,entries,q,r):
    acc=[0,0,0,0,0]
    for k,col in entries:
        t=k*q
        u=fetch('high',t>>6,0)
        v=fetch('low',t&63,0)
        h=((u*v)>>P)+29
        for i,x in enumerate(col):acc[i]=acc[i]+h*x
    return [(x-a,x+a) for x,a in zip(acc,r,strict=True)]


def rectangle_wide(box):
    # Q344 path uses <=511 magnitude-bit inputs on both sides of every product.
    dl,dh=box[0]
    if dl<=0:return (),False
    w=[]; span=[]
    den=dl+dh
    for lo,hi in box[1:]:
        u=nearest((lo+hi)*SHIFT,den)
        w.append(u)
        if lo!=0 or hi!=0:
            span.append((lo*(99*SHIFT),hi*(99*SHIFT),10*lift(u)))
    if len(span)==0:return tuple(w),True
    for d in (dl,dh):
        gap=0
        bound=0
        for l,h,x in span:
            base=x*d
            a=10*base
            g=max(a-l,h-a)
            gap=gap+g*g
            bound=bound+base*base
        if gap>bound:return tuple(w),False
    return tuple(w),True

def positive_zero():
    return [(32,131072),(0,0),(0,0),(0,0),(0,0)]
