from itertools import product,combinations_with_replacement
from math import gcd
def scan(height):
    for a in combinations_with_replacement(range(height+1),4):
        aa=sum(t*t for t in a)
        if not aa: continue
        for b in product(range(-height,height+1),repeat=4):
            bb=sum(t*t for t in b)
            ab=sum(t*u for t,u in zip(a,b))
            if bb<aa or not 0<=2*ab<=aa or bb==aa==ab:continue
            d=aa*bb-ab*ab
            if not d:continue
            # Consider k as nearest to r=A u+B v. u, v from linear projection.
            # 100*(ka bb-kb ab)/(99*d), 100*(kb aa-ka ab)/(99*d).
            # Bound ka by sqrt(aa*99). Check projections with integrality first.
            for ka in range(1,int((aa*99)**.5)+1):
                for kb in range(-int((bb*99)**.5),int((bb*99)**.5)+1):
                    u,v=ka*bb-kb*ab,kb*aa-ka*ab
                    if not u*v:continue
                    z=100*(ka*u+kb*v)
                    if z%(99*d) or z>99*99*d:continue
                    co=[100*(x*u+y*v) for x,y in zip(a,b)]
                    k=tuple((2*r+99*d)//(198*d) for r in co)
                    if 99*d*sum(t*t for t in k)!=z:continue
                    if sum(t*x for t,x in zip(k,a))!=ka or sum(t*y for t,y in zip(k,b))!=kb: continue
                    print(max(abs(x)+abs(y) for x,y in zip(a,b)),d,a,b,k,(u,v),100*u/(99*d),100*v/(99*d))
scan(1)
