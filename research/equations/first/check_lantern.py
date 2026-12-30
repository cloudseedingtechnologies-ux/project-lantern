"""Exact rational checks of the worked example. No model data or dependencies."""
from fractions import Fraction as F
from itertools import product
from math import isqrt

def norm2(x):
    return sum(t*t for t in x)

def error2(z, y):
    return norm2([v-w for v,w in zip(z,y)]) / norm2(y)

def check(ok, message):
    if not ok:
        raise ValueError(message)

def at_corner(z, n, d, r):
    # t = 1/10. Compare sqrt(X) + sqrt(Y) to sqrt(W), with the sign guard.
    check(d>0 and r>=0 and len(z)==len(n),'invalid enclosure')
    x=norm2([99*ni-100*d*zi for ni,zi in zip(n,z)])
    y=(99*r)**2
    h=100*d*d*norm2(z)-x-y
    return h>=0 and h*h>=4*x*y

def enclose_sqrt(x):
    scale=10**18
    k=isqrt(x.numerator*scale**2//x.denominator)
    return F(k,scale), F(k+1,scale)

def percent(lo, hi, wanted):
    center=F(wanted)/100
    check(center-F(1,20000)<lo<=hi<center+F(1,20000),'rounded label mismatch')
    return wanted+'%'

def rounded(x,wanted):
    return percent(*enclose_sqrt(x),wanted)

half=F(1,2)
z0=(half,half)
masses=(-F(1,11),F(1,11))
truth=[(half/(1+s),(half+s)/(1+s)) for s in masses]
check(truth==[(F(11,20),F(9,20)),(F(11,24),F(13,24))],'endpoints')
for s in masses:
    check(at_corner(z0,(half,half+s),1+s,F(0)), 'fixed return certificate')
lo,hi=enclose_sqrt(F(2))
print('Split B8 upper bound',percent(1/(11-lo),1/(11-hi),'10.43'))
old=max(error2(z0,y) for y in truth)
check(old==F(1,101) and old<F(1,100),'old vector')
print('Same output worst case',old,'squared',rounded(old,'9.95'))
u,U=enclose_sqrt(F(101))
v,V=enclose_sqrt(F(145))
print('Continuous minimax',percent(11/(6*U+5*V),11/(6*u+5*v),'9.13'))
# The first coordinate is (b_plus*y_minus + b_minus*y_plus)/(b_minus+b_plus).
wlo=(5*v*F(11,20)+6*u*F(11,24))/(5*V+6*U)
whi=(5*V*F(11,20)+6*U*F(11,24))/(5*v+6*u)
z1=(F(129,256),F(127,256))
check(z1[0]-F(1,512)<wlo<whi<z1[0]+F(1,512) and
      z1[1]-F(1,1024)<1-whi<1-wlo<z1[1]+F(1,1024),'BF16 rounding cells')
for s in masses:
    check(at_corner(z1,(half,half+s),1+s,F(0)),'rounded certificate')
e=[error2(z1,y) for y in truth]
check(e==[F(59**2,64**2*101),F(35**2,32**2*145)],'BF16 endpoints')
print('BF16 endpoint errors',*(rounded(z,t) for z,t in zip(e,('9.17','9.08'))))
# Every competitive point must pass the 10% test at the first endpoint.
# Distance from either coordinate to the nearer face is 3/40.
check(norm2(truth[0])/100<F(3,40)**2,'box exclusion')
grid=[F(j,512) for j in range(192,256)]+[F(j,256) for j in range(128,161)]
rows=[(max(error2(z,y) for y in truth),z) for z in product(grid,repeat=2)]
best=min(rows)[0]
ties=[z for e2,z in rows if e2==best]
check(ties==[z1] and best==max(e),'unique BF16 minimax')
print('BF16 vectors in box',len(rows),'at or below 10%',sum(q<=F(1,100) for q,z in rows))
print('Unique BF16 minimizer',*[str(c) for c in z1],'worst squared',best)
# A negative sign control where squaring alone would incorrectly let it pass.
check(not at_corner((F(1),),(F(0),),F(1),F(0)),'negative H')
# A second, independent post-cast check. Only scalar pre-cast delivery is at equality.
h=F(259,256)
target=h*10/11
cast=F(65,64)
check((h-target)/target==F(1,10) and (cast-target)/target==F(27,259)>F(1,10),'cast control')
print('PASS. Exact worked examples only. No performance measurement.')

# Page 3. Three omitted rows, one shared center. Check the vector budget
# pointwise, including an independent displacement of the midpoint sum.
a=(F(1,4),F(1,8),F(3,16))
h=(F(1,8),F(1,16),F(1,32))
values=((F(1),F(0)),(F(0),F(1)),(F(1,2),F(1,2)))
c=(F(1,2),F(1,2))
dist=(F(71,100),F(71,100),F(0))
for i,v in enumerate(values):
    check(norm2([v[k]-c[k] for k in range(2)])<=dist[i]**2,'invalid distance')
E=F(1,64)
rad=E+sum(hh*dd for hh,dd in zip(h,dist))
count=0
for t in product(range(-4,5),repeat=3):
    delta=[h[i]*t[i]/4 for i in range(3)]
    s=sum(delta)
    check(abs(s)<=sum(h),'mass')
    for shift in ((0,E),(-E,0),(0,-E),(E,0)):
        dif=[shift[k]+sum((a[i]+delta[i])*v[k] for i,v in enumerate(values))
            -sum(a[i]*v[k] for i,v in enumerate(values))-s*c[k] for k in range(2)]
        check(norm2(dif)<=rad**2,'page radius')
        count+=1
print('Midpoint enclosure controls',count,'PASS')
