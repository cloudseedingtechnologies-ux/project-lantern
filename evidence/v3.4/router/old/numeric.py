"""Numerical kernels. Arithmetic and comparisons in function bodies are metered by meter.py."""
from math import isqrt
Q=1<<128
Y=1<<133
def ceil(n,d):return -((-n)//d)
def wt(rom,t):
    a=rom(t)
    return a,a+(t!=0)
def scale(pair,x):
    a,b=pair
    if x<0:return b*x,a*x
    return a*x,b*x
def plus(a,b):return a[0]+b[0],a[1]+b[1]
def minus(a,b):return a[0]-b[1],a[1]-b[0]
def rounded(p,d):return p[0]//d,ceil(p[1],d)
def dot(cc,ss):
    a=(0,0)
    for c,v in zip(cc,ss,strict=True):a=plus(a,scale(c,v))
    return a
def prep_B(rom,q,g,global_bound=False):
    R=1;W=1
    for j,k in enumerate(g):
        if j:R=R*j*32
        W=W*(128-k)
    f=[wt(rom,k*q) for k in g]
    c=[];d=1
    for j in range(len(g)):
        c.append(scale(f[0],R//d))
        f=[minus(f[i],f[i-1]) for i in range(1,len(f))]
        d=d*32*(j+1)
    if global_bound:
        # Highest derivative over [-128,128] instead of the two endpoint divided differences.
        factor=R*W
        denom=1
        for j in range(len(g)):
            factor=factor*q
            denom=denom*(j+1)*512
        e=(wt(rom,-128*abs(q))[0],wt(rom,128*abs(q))[1])
        bound=rounded(scale(e,factor),denom)
        return R*W,[scale(z,W) for z in c],bound
    bounds=[]
    for x in (-128,128):
        h=1;a=(0,0)
        for k,z in zip(g,c,strict=True):
            a=plus(a,scale(z,h));h=h*(x-k)
        if abs(h)!=W:raise ValueError('asymmetric nodes')
        r=minus(scale(wt(rom,x*q),R),a)
        bounds.append(scale(r,1 if h>0 else -1))
    return R*W,[scale(z,W) for z in c],(min(bounds[0][0],bounds[1][0]),max(bounds[0][1],bounds[1][1]))
def moment(v,pre):
    den,cc,r=pre
    pos=5*len(cc)
    out=[]
    for i in range(5):
        t=dot(cc,v[i:pos:5])
        rem=plus(scale(r,v[pos+i]),scale(r,-v[pos+5+i]))
        out.append(rounded(plus(t,rem),den))
    return out
def prep_C(rom,q,g):
    a=[]
    for j,k in enumerate(g):
        edge=min(128,k+16) if q>0 else max(-128,k-16)
        if q>0 and j==len(g)-1:edge=128
        if q<0 and j==0:edge=-128
        lo=wt(rom,k*q)[0]
        hi=wt(rom,edge*q)[1]
        # A uniform lower bound for the nonnegative second-order remainder.
        other=max(-128,k-16) if q>0 else min(128,k+16)
        if q>0 and j==0:other=-128
        if q<0 and j==len(g)-1:other=128
        lower=wt(rom,other*q)[0]
        a.append(((lo,lo+(k*q!=0)),(lower*q*q,hi*q*q)))
    return a
def hist(v,pre,q):
    out=[(0,0) for i in range(5)]
    for j,(w,c) in enumerate(pre):
        b=j*19
        if v[b]==0:continue
        err=scale(c,v[b+10])
        for i in range(5):
            t=scale(w,1024*(512*v[b+i]+q*v[b+5+i]))
            if i:
                l=scale(err,v[b+10+i]);h=scale(err,v[b+14+i])
                t=plus(t,(l[0],h[1]))
            else:t=plus(t,err)
            out[i]=plus(out[i],t)
    return [rounded(x,524288) for x in out]
def chord(rom,v,q):
    l,h=v[0],v[5]
    n,k,k2=v[10:13]
    L=wt(rom,l*q)
    if l==h:return [scale(L,x) for x in [n,*v[13:17]]]
    H=wt(rom,h*q);w=h-l
    b=(h+l)*k-k2-n*h*l
    lo=min(L[0],H[0])*q*q
    hi=max(L[1],H[1])*q*q
    s=(lo*b//524288,ceil(hi*b,524288))
    cap=ceil((w*w//4)*hi,524288)
    out=[]
    for i,(x,y) in enumerate(zip([n,*v[13:17]],[k,*v[17:21]],strict=True)):
        t=rounded(plus(scale(L,h*x-y),scale(H,y-l*x)),w)
        if i:
            rad=n*cap*s[1]*(n*v[20+i]-x*x)
            rt=isqrt(rad)
            if rt*rt<rad:rt=rt+1
            j=scale(s,x)
            a=max(scale(s,v[i])[0],(j[0]-rt)//n)
            b2=min(scale(s,v[5+i])[1],ceil(j[1]+rt,n))
            out.append(minus(t,(a,b2)))
        else:
            dl,dh=minus(t,s)
            # Tangent at a key tick nearest the node mean.
            u=(2*k+n)//(2*n)
            tan=scale(wt(rom,u*q),512*n+q*(k-u*n))
            out.append((max(dl,tan[0]//512,n*min(L[0],H[0])),min(dh,n*max(L[1],H[1]))))
    return out
def direct(rom,rows,q):
    ret=[(0,0) for i in range(5)]
    for k,*vs in rows:
        w=wt(rom,k*q)
        ret[0]=plus(ret[0],w)
        for j,x in enumerate(vs,1):ret[j]=plus(ret[j],scale(w,x))
    return ret
def priority(box):
    s=0
    for i,(a,b) in enumerate(box):
        if b<a:raise ValueError('order')
        s=s+(b-a)*(1 if i else 128)
    return s
def combined(old,remove,add):
    out=[]
    for i,(l,h) in enumerate(old):
        if remove:l=l-remove[i][0];h=h-remove[i][1]
        for a in add:
            l=l+a[i][0];h=h+a[i][1]
        out.append((l,h))
    return out
def nearest(num,den):
    # clipped to unit output range. num includes the 2^133 scale.
    x=min(abs(num),den*Y)
    if x==0:return 0
    e=max(0,x.bit_length()-den.bit_length())
    e=e-(x<(den<<e))
    shift=max(0,e-7)
    u=den<<shift
    j=x//u
    r=2*(x-u*j)
    j=j+(r>u or (r==u and (j&1)))
    w=128*shift+j
    if num<0 and w!=0:w=w+32768
    return w
def lift(w):
    a=w&32767
    if a>16256:raise ValueError('nonunit BF16')
    x=a if a<128 else (128+(a&127))<<((a>>7)-1)
    return -x if w>=32768 else x
def gate(box):
    dl,dh=box[0]
    if dl<=0:return (),False
    words=tuple(nearest((l+h)*Y,128*(dl+dh)) for l,h in box[1:])
    zs=[128*lift(w) for w in words]
    yes=True
    for d in (dl,dh):
        a=0;b=0
        for z,(l,h) in zip(zs,box[1:],strict=True):
            r=d*z
            t=max(abs(99*l*Y-100*r),abs(99*h*Y-100*r))
            a=a+t*t;b=b+(10*r)*(10*r)
        if a>b:yes=False
    return words,yes
def choose(active):
    best=None
    for i in active:
        if best is None or active[i][0]>active[best][0] or (active[i][0]==active[best][0] and i<best):
            best=i
    return best
def intersect(old,new):
    answer=[]
    for (a,b),(c,d) in zip(old,new,strict=True):
        l=max(a,c);h=min(b,d)
        if l>h:raise ValueError('disjoint enclosures')
        answer.append((l,h))
    return answer

def split_chord(rom,v,q):
    out=[(0,0) for j in range(5)]
    for b in (0,31):
        if v[b+10]:
            x=chord(rom,v[b:b+31],q)
            out=[plus(a,t) for a,t in zip(out,x,strict=True)]
    return out
def constant_B(rom,v,q,g):
    n=v[0]
    k=v[5]+n*g[0]
    k2=v[10]+(g[0]+g[1])*k-n*g[0]*g[1]
    if n*k2==k*k:
        w=wt(rom,q*(k//n))
        return [scale(w,x) for x in v[:5]]
def constant_C(rom,v,q,g):
    n=0;k=0;k2=0
    for i,x in enumerate(g):
        b=19*i
        n=n+v[b]
        k=k+v[b+5]+x*v[b]
        k2=k2+v[b+10]+2*x*v[b+5]+x*x*v[b]
    if n*k2==k*k:
        w=wt(rom,q*(k//n))
        sums=[0 for i in range(5)]
        for j in range(len(g)):
            for i in range(5):
                sums[i]=sums[i]+v[19*j+i]
        return [scale(w,x) for x in sums]
