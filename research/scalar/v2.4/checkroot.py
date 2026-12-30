"""Independent reconstruction via binomial inverse convolution and integer power sums."""
from math import comb
from collections import defaultdict
def check(t,rows,layers):
    if len(t)!=31*512 or any(t[485:512]):raise ValueError("layout")
    x=defaultdict(lambda:[0]*5)
    for k,a,b,c,d in rows:
        x[k]=[u+v for u,v in zip(x[k],(1,a,b,c,d))]
    for col in range(5):
        pos=97*col
        p,e=t[pos:pos+2]
        if p==255:
            if any(t[pos+1:pos+97]) or any(z[col] for z in x.values()):raise ValueError("zero column")
            continue
        if not (0<=p<=layers and e<=30):raise ValueError("stored exponent")
        # Solve y=(1-X)^p u by forward substitution.
        terms=[]
        for j,k in enumerate(range(-128,129)):
            z=x[k][col]
            for a in range(1,min(p,j)+1):
                z-=(-1)**a*comb(p,a)*terms[-a]
            terms.append(z)
        if p and any(terms[-p:]):raise ValueError("boundary")
        norm=sum(map(abs,terms))
        if not norm or e!=(norm-1).bit_length():raise ValueError("scaling")
        sparse=[(j-128,a)for j,a in enumerate(terms) if a]
        for j in range(19):
            numer=sum(b*z**j for z,b in sparse)<<38
            denom=1<<(7*j+e)
            q,r=divmod(numer,denom);v=q+int(2*r>=denom)
            if v!=int.from_bytes(t[pos+2+j*5:pos+7+j*5],'little',signed=True):raise ValueError('coefficient')
    return True
