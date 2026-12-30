"""Every function here is instrumented with the parent's numerical tariff."""
def safe(z):
    if z<=16:return 4,256
    if z<=199:return 8,256
    if z<=571:return 12,256
    return 18,tail(z)

def narrow(z):
    if z<=5:return 4,1
    if z<=107:return 8,1
    if z<=372:return 12,1
    return 18,tail(z)

def fastlarge(q):
    return abs(q)>7

def prepare(cols,q,policy):
    aq=abs(q)
    plan=[]
    M=0
    shorter=False
    for e,a,c,h,r in cols:
        if e==255:
            plan.append((0,0))
        else:
            z=aq*r
            m,t=policy(z)
            if m!=18:shorter=True
            M=max(M,m)
            plan.append((m,t))
    return plan,M,shorter

def tiny(box,words):
    # Conservative exclusion when the proposed BF16 vector is identically zero.
    if box[0][0]<=0:return False
    for w in words:
        if w!=0:return False
    one=0
    nonzero=False
    for l,h in box[1:]:
        one=one+max(-l,h)
        if l>0 or h<0:nonzero=True
    return nonzero and (11*one<<126)<10*box[0][0]

def exactzero(cols):
    for e,a,c,h,r in cols[1:]:
        if e!=255:return False
    return True

def fixed(cols,q):
    aq=abs(q)
    plan=[]
    for e,a,c,h,r in cols:
        if e==255:plan.append((0,0))
        else:plan.append((18,tail(r*aq)))
    return plan,18

def shared(rom,cols,q,plan,M):
    d=[0 for j in range(19)]
    d[M]=1
    p=1
    for j in range(M,0,-1):
        p=(p*j)<<2
        d[j-1]=p
    lo,hi=wt(rom,q)
    dl=Q-hi
    dh=Q-lo
    box=[]
    for (e,a,c,h,r),(m,t) in zip(cols,plan,strict=True):
        if m==0:
            box.append((0,0))
        else:
            y=c[m] if m==M else d[m]*c[m]
            for j in reversed(range(m)):
                y=y*q+d[j]*c[j]
            err=(28+t)*p
            s=154+a
            v=((y-err)<<s,(y+err)<<s)
            for _ in range(e):v=pair(v,dl,dh)
            if h!=0:
                l,k=wt(rom,q*h)
                v=pair(v,l,k)
            box.append(v)
    return box,p<<192

def compact(box):
    # Same 32 corners as gate(), skip exact-zero coordinates in both squared sums.
    dl,dh=box[0]
    if dl<=0:return (),False
    den=128*(dl+dh)
    words=[]
    data=[]
    b=0
    for l,h in box[1:]:
        if l==0 and h==0:
            words.append(0)
        else:
            w=nearest((l+h)*Y,den)
            words.append(w)
            z=128*lift(w)
            b=b+z*z
            data.append((99*l*Y,99*h*Y,100*z))
    b=100*b
    for d in (dl,dh):
        a=0
        for l,h,s in data:
            p=d*s
            t=max(h-p,p-l)
            a=a+t*t
        if a>d*d*b:return tuple(words),False
    return tuple(words),True


def direct(rom,entries,q):
    # Same Q128 endpoints as fine. Zero signed terms are free only after a charged test.
    a=[(0,0) for j in range(5)]
    for k,row in entries:
        n=row[0]
        if n!=0:
            w=wt(rom,k*q)
            a[0]=plus(a[0],(n*w[0],n*w[1]))
            for j in range(1,5):
                x=row[j]
                if x!=0:
                    a[j]=plus(a[j],scale(w,x))
    return a

def signed(rom,entries,q,cols):
    # The 257 counts fit 514 bytes at their existing 16-bit width, in key order.
    counts=[]
    active=[]
    for j in range(1,5):
        if cols[j][0]!=255:active.append(j)
    a=[(0,0) for j in range(5)]
    for k,row in entries:
        counts.append(row[0])
        if row[0]!=0:
            ready=0
            for j in active:
                x=row[j]
                if x!=0:
                    if ready==0:
                        w=wt(rom,k*q)
                        ready=1
                    a[j]=plus(a[j],scale(w,x))
    return counts,a

def hybrid(raw,d,s):
    u=s>>128
    out=[d]
    for l,h in raw[1:]:
        out.append((u*l,u*h))
    return out

def mass(rom,counts,q):
    a=(0,0)
    for k,n in zip(range(-128,129),counts,strict=True):
        if n!=0:
            w=wt(rom,k*q)
            a=plus(a,(n*w[0],n*w[1]))
    return a
