"""Integer-only certificate replay and an independent guard for compressed residuals."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'proof'))
from joint_guard import split_twice,upper_sq,strict_miss
from bank import *
from math import isqrt

@dataclass
class Fit:
    hat:list
    a2:int
    p:int
    q:int
    geo:Geometry
    is_sketch:bool=False
def fit(st,query,res,Vf,sketch=None):
    n=st.n
    a=dot(st.m,res);a2=n*sum(m*x*x for x,m in zip(res,st.m))-a*a
    d2=n*sum(st.m[i]*(res[i]-res[j])**2 for i,j in st.pairs)
    need(0<=d2<=2*a2,'projection energy')
    hat=[n*x+a*y for x,y in zip(Vf,st.U)]
    if sketch is not None:
        delta=sketch.correction(st,res,a)
        hat=[x+y for x,y in zip(hat,delta)]
    return Fit(hat,a2,2*a2-d2,d2,st.geo if sketch is None else sketch.geo,sketch is not None)
def replace(st,query,fit,scale=100):
    return tuple(cast(scale*x,1600*st.n*query.D*getattr(fit,'units',1)) for x in fit.hat)
def ingredients(st,query,f,z):
    n=st.n;units=getattr(f,'units',1);D=query.D*units;nE=n*E*units
    B=[K*x-1600*n*D*y for x,y in zip(f.hat,z)]
    M=nE*ceilroot(sum((K*x-1600*n*y)**2 for x,y in zip(st.U,z)))
    factor=(160*n)**2*sq(z)
    return B,sq(B),isqrt(factor*(D-nE)**2)-M,ceilroot(factor*(D+nE)**2)+M
def legacy(st,query,f,z):
    """Identical conservative roundings to the v2.3 routed test."""
    need(not f.is_sketch,'legacy domain')
    B,b,low,hi=ingredients(st,query,f,z);D=f.geo;nE=st.n*E
    A=ceilroot(f.a2)+nE
    c=K*A
    m=quad(B,D.G)
    limit=min(ceilroot(b)+c*ceilroot(D.L),ceilroot(b+2*c*ceilroot(m)+c*c*D.L))
    cert=limit<=low
    penalty=2*c*ceilroot(m)
    if st.sw:
        noise=ceilroot(2*nE*nE)
        ap=ceilroot(f.p)+noise;am=ceilroot(f.q)+noise
        h=K*(ap*ceilroot(quad(B,D.T))+am*ceilroot(quad(B,D.D)))
        ell=K*(ap*ceilroot(D.LT)+am*ceilroot(D.LD))
        cert|=ceilroot(4*b+4*h+ell*ell)<=2*low
        penalty=min(penalty,h)
    gap=2*(b-ceilroot(b)*hi)-penalty
    need(not (cert and gap>0),'inconsistent gate')
    return ('PASS' if cert else 'MISS' if gap>0 else 'HOLD'),gap
def sharpen(st,query,f,z,method='joint',skip_negative=False):
    B,b,lo,hi=ingredients(st,query,f,z)
    nE=st.n*E;g=f.geo
    # T accounts for n V_c^T e only. Correlation with the nominal residual is
    # not presumed when a quantized row table changes the residual geometry.
    T=K*ceilroot(nE*nE*st.geo.L) if f.is_sketch else 0
    lo-=T;hi+=T
    noise=0 if f.is_sketch else nE
    if st.pairs and g.D:
        # G+ + G- = 2G lets both directions share the same spectral budget.
        l2=split_twice(f.p,f.q,g.LT,g.LD,g.L,0,0,noise)[1]
    else:l2=2*(ceilroot(f.a2*g.L)+noise*ceilroot(g.L))
    if lo>=0 and 2*ceilroot(b)+K*l2<=2*lo:return 'PASS'
    if not skip_negative and 2*isqrt(b)>2*hi+K*l2:return 'MISS'
    m=quad(B,g.G)
    if st.pairs and g.D:
        mm=quad(B,g.D);mp=2*m-mm
        h2=split_twice(f.p,f.q,g.LT,g.LD,g.L,mp,mm,noise)[0]
    else:h2=2*(ceilroot(f.a2*m)+noise*ceilroot(m))
    if lo>=0 and 4*b+4*K*h2+(K*l2)**2<=4*lo*lo:return 'PASS'
    diff=2*b-K*h2
    if not skip_negative and diff>0 and diff*diff>4*b*hi*hi:return 'MISS'
    if method=='joint':return 'HOLD'
    # A second direction estimate with only one more exact matrix-vector product.
    if method=='resolvent':
        m2=sq([dot(row,B) for row in g.G])
        c=K*(ceilroot(f.a2)+noise)
        if lo>=0 and upper_sq(b,c,g.L,m,m2)<=lo*lo:return 'PASS'
        if not skip_negative and strict_miss(b,c,g.L,m,m2,hi):return 'MISS'
    return 'HOLD'

def try_replacement(st,query,f,method='joint',tilts=(100,99)):
    for tilt in tilts:
        z=replace(st,query,f,tilt)
        if method=='legacy':
            outcome=legacy(st,query,f,z)[0]
        else:outcome=sharpen(st,query,f,z,method,True)
        if outcome=='PASS':return tilt,z
    return None,None
