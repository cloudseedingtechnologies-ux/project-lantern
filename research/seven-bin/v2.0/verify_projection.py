"""Compare the O(Gd) sufficient test with exact vertices in two dimensions.
All inputs with numerators as below are represented in 1/1024 units.
Projection axis is parallel to z. Guard against zero before normalizing.
"""
from itertools import product
from random import Random
import json

def trial(G,aligned,rng):
    Q=1024
    z=rng.choice((256,512,768))
    # Dbar = 1, Nbar near (z,0), radii and slopes shifted from the z axis.
    m=z+rng.randint(-24,24)
    n=0 if aligned else rng.randint(1,16)
    ED=rng.randint(0,16)
    r=rng.randint(0,16)
    groups=[(rng.randint(1,64),z+rng.randint(-128,128),0 if aligned
             else rng.randint(-64,64)) for i in range(G)]
    if Q<=ED+sum(h for h,c,k in groups) or not z: raise ValueError('domain')
    # Projected expression in units of Q^-2. Work with doubled sides.
    R=99*(Q*abs(n)+sum(h*abs(k) for h,c,k in groups))
    l=10*z
    def B(sign):
        return (sign*Q*(99*m-100*z)+ED*abs(sign*100*z+l)
                +sum(h*abs(sign*(99*c-100*z)-l) for h,c,k in groups))
    p,q=B(1),B(-1)
    U=2*Q*(l-99*r)-p-q
    projected=(U>=0 and U*U>=(p-q)**2+4*R*R)
    # Per vertex, independently compare the norm with a nonnegative slack.
    exact=True
    for signs in product((-1,1),repeat=G):
        d=Q
        x,y=Q*m,Q*n
        for s,(h,c,k) in zip(signs,groups):
            d+=s*h
            x+=s*h*c
            y+=s*h*k
        for D in (d-ED,d+ED):
            slack=10*D*z-99*Q*r
            if slack<0 or (99*x-100*D*z)**2+(99*y)**2>slack**2: exact=False
    if projected and not exact: raise ArithmeticError('unsound projection')
    if R==0 and projected!=exact: raise ArithmeticError('collinear mismatch')
    return projected,exact

rng=Random(7261)
results={'seed':7261}
for aligned in (True,False):
    cases=[trial(g,aligned,rng) for g in range(1,8) for i in range(256)]
    results['collinear' if aligned else 'general_2d']=dict(
        total=len(cases), projected=sum(p for p,e in cases),vertices=sum(e for p,e in cases),
        extra_vertex_pass=sum(e and not p for p,e in cases),false_certificate=sum(p and not e for p,e in cases))
print(json.dumps(results,sort_keys=True,indent=2))
