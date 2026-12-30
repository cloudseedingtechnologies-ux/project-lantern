"""Receiver arithmetic. Compiled through the v2.2 instrumenter."""
QW=1<<344
def test_zero(bits,grab,a,b):
    return bits&(1<<grab('ray',a,b))

def power2(a,b):
    p=[1]
    h=[1]
    for i in range(22):
        p.append(p[i]*a)
        h.append(h[i]*b)
    return p,h,abs(a)+abs(b)

def exp_val(grab,a,b,x,y):
    t=a*x+b*y
    u=grab('high',t>>6,0)
    v=grab('low',t&63,0)
    return ((u*v)>>344)+29

def point_sum(grab,a,b,entries,mag):
    val=[0 for w in mag]
    for x,y,vals in entries:
        u=exp_val(grab,a,b,x,y)
        for j,z in enumerate(vals):val[j]=val[j]+u*z
    return [(x-e*29,x+e*29)for x,e in zip(val,mag,strict=True)]

def factors_box(grab,a,b,dirs):
    lo=QW
    hi=QW
    for x,y in dirs:
        z=QW-exp_val(grab,a,b,x,y)
        lo,hi=product_out(lo,hi,z-29,z+29)
    return lo,hi

def product_out(l,h,u,v):
    a=l*u
    b=l*v
    c=h*u
    d=h*v
    low=min(min(a,b),min(c,d))
    high=max(max(a,b),max(c,d))
    return low>>344,-((-high)>>344)

def finish_box(mass,nums,fac):
    dn,du=mass
    cap=du<<7
    out=[mass]
    for l,h in nums:
        if fac:
            l,h=product_out(l,h,*fac)
        out.append((max(l,-cap),min(h,cap)))
    return out

def shrink(old,new):
    return [(max(l,a),min(h,b))for (l,h),(a,b)in zip(old,new,strict=True)]

def approximate(grab,powers,d,fields,budget):
    X,Y,norm=powers
    E,ud,un,*c=grab('poly',norm,d)
    sums=[0 for z in budget]
    for i,t in enumerate(c):
        for j in range(i+1):
            coef=grab('binom',i,j)*X[j]*Y[i-j]*t
            for k,(x,p) in enumerate(next(fields)):
                sums[k]=sums[k]+(x<<p)*coef
    box=[]
    for k,(v,m) in enumerate(zip(sums,budget,strict=True)):
        r=0
        if m!=0:
            r=m*E+(ud if k==0 else un)
        box.append((v-r,v+r))
    return box

def strict(box,w):
    # The caller has checked a nonzero projected numerator by exact integer aggregation.
    dl,dh=box[0]
    d=dl+dh
    t=dh-dl
    e=0
    u=0
    for (lo,hi),word in zip(box[1:],w,strict=True):
        A=(lo+hi)<<126
        p=abs(A-d*lift(word))
        loss=ceil((p+abs(A))*t,d)
        diff=10*max(0,p-((hi-lo)<<126)-loss)
        size=max(abs(lo),abs(hi))<<127
        e=e+diff*diff
        u=u+size*size
    return e>u
