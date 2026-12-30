"""Metered with v2.4's AST meter. Scale the entire box by W, never normalize the
root one coordinate at a time. Radius is intentionally an integer 1..128."""
def pair(iv,dl,dh):
    a,b=iv
    if dl>=0:
        x=a*dl if a>=0 else a*dh
        y=b*dh if b>=0 else b*dl
    else:
        x=b*dl if b>=0 else b*dh
        y=a*dh if a>=0 else a*dl
    return x>>128,-((-y)>>128)

def tail(z):
    if z<=1003:return 1
    s=z*z
    t=s*s
    u=t*t
    v=u*u
    return -((-(v*s*z*25441633801))>>224)

def poly(rom,cols,q):
    w=1
    for j in range(1,19):
        w=w*4*j
    aq=abs(q)
    lo,hi=wt(rom,q)
    dl=Q-hi
    dh=Q-lo
    box=[]
    for e,a,c,h,r in cols:
        if e==255:
            box.append((0,0))
        else:
            err=(28+tail(r*aq))*w
            y=c[18]
            d=1
            for j in range(18,0,-1):
                d=d*4*j
                y=y*q+d*c[j-1]
            s=154+a
            v=((y-err)<<s,(y+err)<<s)
            for _ in range(e):
                v=pair(v,dl,dh)
            if h!=0:
                l,k=wt(rom,q*h)
                v=pair(v,l,k)
            box.append(v)
    return box
