"""Validation of the second arm without importing the candidate.
Uses full products, independent high-precision truth, convolution and binomial forms.
"""
from pathlib import Path
import sys,os,math,json
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from judge import ARMS,main,ref,need
BOTH=ARMS+("no_geo","limbs")
S=1<<3360
A=1<<149
C=tuple(S//(math.factorial(i)<<(32*i)) for i in range(91))
@lru_cache(maxsize=256)
def unbounded(t):
    x=0
    for c in reversed(C):
        x=c+abs(t)*x//A
    for _ in range(32):
        x=x*x//S
    a=[S]
    for _ in range(12):
        a.append(a[-1]*x//S)
    return tuple(a)

def dot(x,y):
    return sum(i*j for i,j in zip(x,y,strict=True))
@lru_cache(maxsize=1)
def reconstruct(t,d,n,w):
    weights=unbounded(t)
    den=dot(d,weights[:7])
    z=tuple(map(ref.units,w))
    nearest=True
    threshold=1<<(42+11+136+(sum(d)-1).bit_length())
    for i,(row,v) in enumerate(zip(n,z,strict=True)):
        a=dot(row,weights[:7])
        q=ref.nearest_index(a,den)
        need(ref.raw(q)==w[i],"split round result")
        leave=min(2*a-den*(v+ref.signed_index(q-1)),den*(v+ref.signed_index(q+1))-2*a)
        need(leave>=0,"negative midpoint slack")
        nearest &= not t or leave>threshold
    f=ref.residual_margin(n,d,z)
    scale=dot(f,weights)
    radius=(sum(abs(i) for i in f)<<64) if t else 0
    high=scale+radius
    low=scale-radius
    zz=dot(z,z)
    pen=0 if not zz else 1<<(42+146+((zz-1).bit_length()+1)//2+2*(den.bit_length()-3360))
    shifted=[sum(math.comb(j,i)*f[j] for j in range(i,13)) for i in range(13)]
    # Polarize at one with the complete residual rather than using Gram dots.
    total=[sum(row) for row in n]
    err=[u-sum(d)*v for u,v in zip(total,z,strict=True)]
    tangent=True
    for j,m in enumerate(d):
        x=[row[j] for row in n]
        r=[a-b*m for a,b in zip(x,z,strict=True)]
        tangent &= dot(total,x)==100*dot(err,r)
    if tangent and t and any(f):
        D=sum(d)
        identity=[D*D*y for y in f]
        for v,row in zip(total,n,strict=True):
            delta=[D*num-v*denj for num,denj in zip(row,d,strict=True)]
            for j,u in enumerate(delta):
                for k,vv in enumerate(delta):
                    identity[j+k]+=99*u*vv
        need(not any(identity),"tangent polynomial")
    return low,high,nearest,pen,f,shifted,tangent

def verify(arm,r,t,d,n,w,g):
    need(arm in ("limbs","no_geo"),"reader")
    _,status,sig,near,l,h,_,b,rule,p=r
    lo,hi,proof,pen,f,shifted,tangent=reconstruct(t,tuple(d),tuple(n),w)
    need((l,h,b,p,near)==(lo,hi,280,pen,proof),"unlimited reconstruction")
    if lo>=0:
        expected="YES","margin"
    elif not any(w):
        expected="NO","tiny"
    elif proof and hi<0:
        expected="NO","nearest"
    elif hi< -pen:
        expected="NO","distance"
    elif arm=="limbs" and t and min(shifted)>=0:
        expected="YES","positive-cone"
    elif arm=="limbs" and t and proof and any(f) and (tangent or max(shifted)<=0):
        expected="NO","tangent" if tangent else "negative-cone"
    else:
        expected="HOLD","open"
    need((status,rule)==expected,"limb verdict")

if __name__=="__main__":
    os.umask(0o077)
    main(Path(sys.argv[1]),Path(sys.argv[2]),BOTH,verify,Path(sys.argv[3]) if len(sys.argv)>3 else None)
