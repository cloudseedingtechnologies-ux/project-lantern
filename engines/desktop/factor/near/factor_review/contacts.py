"""Synthetic gate boxes only. No assertion of reachability from a physical stream."""
U=1<<498
T=1<<249
K=1073*U
# Set X=(U+aT,bT,cT,dT) where the nearest magnitude vector is (1,0,0,0).
# Solving 99*(a*a+b*b+c*c+d*d)-2*a*T-U = +/-1073 gives exact threshold hits.
COEFFICIENTS={
    -1:(-82238699742412070613331665489124934554879250472756082414387488641983756814,
        72707204294585586001879206339247515937,25718301481559969444261904418958252500,60),
     1:(-82238699742412070613331665489124934554879250472756082414387488641983756749,
        101707074240384773991160605456551972699,86500652789548717520871482360786048884,99),
}

def threshold(s,delta=0):
    a,b,c,d=COEFFICIENTS[s]
    assert 99*(a*a+b*b+c*c+d*d)-2*a*T-U==s*1073
    z=(U+a*T,b*T,c*T,d*T+delta)
    assert U//2<z[0]<U and 0<min(z[1:])<=max(z[1:])<U//2
    return z,498,2,0

def border():
    for s in (-1,1):
        for k in (-1,0,1):
            z,f,r,m=threshold(s,k)
            for j in range(4):
                shifted=z[j:]+z[:j]
                for signs in range(16):
                    yield (s,k,j,signs),(tuple((-x if signs>>i&1 else x)for i,x in enumerate(shifted)),f,r,m)

def shapes():
    for f in (102,498):
        u=1<<f
        for mask in range(16 if f==102 else 15):
            for k in (0,1,2,3,8,15,16):
                for a in (-1,0,1):
                    for sign in (1,-1):
                        x=sign*((k<<f)+u//2+a)
                        yield tuple(x if not (mask>>i&1) else 0 for i in range(4)),f,2,mask
    for ordflip in (-1,1):
        for level in range(1,126):
            width=1<<(102+level)
            for d in (-1,0,1):
                xs=tuple(ordflip*(m*width+width//2+d) for m in (128,129,254,255))
                yield xs,102,2,0
        for u in (1<<102,U):
            for k in [0,1,2,u//2-2,u//2-1,15*u-1,15*u,15*u+1,17*u-1]:
                yield (ordflip*k,0,0,0),u.bit_length()-1,2,14
            for i in range(-9,10):
                x=ordflip*(10*u//11+i)
                yield (x,x,x,x),u.bit_length()-1,2,0
                yield (x,0,0,0),u.bit_length()-1,2,14
    for x in (-(1<<235),1<<235):
        yield (x,x,x,x),102,2,0
