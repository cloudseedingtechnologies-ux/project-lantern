"""Model the Q20-only path from 439. These are reconstructed words, not runtime observations."""
from geometry import *
from math import nextafter,inf,sqrt
def upward(a):
    x=float(a)
    if x<a:x=nextafter(x,inf)
    require(x>=a,'up')
    return F(x)
def root_up(a):
    x=sqrt(float(a))
    if F(x)**2<a:x=nextafter(x,inf)
    require(F(x)**2>=a and F(nextafter(x,0))**2<a,'sqrt')
    return F(x)
def model(inputs):
    b,ed,r=inputs
    require(all(w==F(1,8) for w,h,v in b) and len(b)==8,'Q20 only')
    z0=list(map(float,centroid(inputs)));z=z0.copy()
    total=0.
    for i in range(0,8,2):
        group=b[i:i+2];H=sum(h for w,h,v in group)
        c=[F(float(sum(h*v[j] for w,h,v in group)/H)) for j in range(len(z))]
        R=F(0)
        for w,h,v in group:
            s=F(0)
            for u,x in zip(v,c):
                dm=upward(abs(u-x))
                s=upward(s+upward(dm*dm))
            R=upward(R+upward(h*root_up(s)))
        total+=float(R)
        z=[x-float(H**2)*(float(u)-y) for x,u,y in zip(z,c,z0)]
    den=0.
    for x in z:den+=x*x
    ratio=(float(r)+.5*total)
    shrink=1.-(ratio*ratio)/den
    require(shrink>.75,'shrink')
    return ''.join(struct.pack('>d',shrink*x).hex() for x in z)
