"""External replay checks for polar certificates, using unbounded rational Schur complements."""
from pathlib import Path
import sys,os,json
from fractions import Fraction
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import judge2 as prev
from judge2 import need,ref,dot
from judge import main
ALL=prev.BOTH+("polar",)

def dual(rows,d,z):
    cols=list(zip(*rows))
    residual=[[u-v*m for u,v in zip(r,z,strict=True)] for m,r in zip(d,cols,strict=True)]
    return [[100*dot(a,b)-dot(i,j) for a,i in zip(residual,cols,strict=True)]
             for b,j in zip(residual,cols,strict=True)]

def depth(C):
    v=[list(map(Fraction,r)) for r in C]
    for n in range(4):
        if min(map(min,v))>=0 or all(2*r[i]>=sum(map(abs,r)) for i,r in enumerate(v)):
            return n
        p=next((j for j in range(len(v)) if v[j][j]>0),None)
        if p is None or n==3:
            break
        rest=[i for i in range(len(v)) if i!=p]
        v=[[v[i][j]-v[i][p]*v[p][j]/v[p][p] for i in rest] for j in rest]
    return None

def verify(arm,r,t,d,n,w,g):
    if arm!="polar":
        return prev.verify(arm,r,t,d,n,w,g)
    _,status,sig,near,l,h,_,b,rule,p=r
    lo,hi,proof,pen,f,shifted,tangent=prev.reconstruct(t,tuple(d),tuple(n),w)
    need((l,h,b,p)==(lo,hi,280,pen),"endpoint reconstruction")
    z=tuple(map(ref.units,w))
    if not proof:
        # Audit each weak slack independently, including both neighbors.
        L=prev.unbounded(t)[:7]
        den=dot(L,d)
        cutoff=1<<(189+(sum(d)-1).bit_length())
        proof=True
        for col,val,q in zip(n,z,w,strict=True):
            code=q if q<32768 else 32768-q
            for side in (-1,1):
                m=val+ref.signed_index(code+side)
                coeff=tuple(2*y-x*m for x,y in zip(d,col,strict=True))
                if abs(dot(coeff,L))<=cutoff:
                    proof &= not any(coeff) and code%2==0
    need(near==proof,"midpoint guard")
    if lo>=0:
        expected="YES","margin"
    elif not any(w):
        expected="NO","tiny"
    elif proof and hi<0:
        expected="NO","nearest"
    elif hi< -pen:
        expected="NO","distance"
    elif t and min(shifted)>=0:
        expected="YES","positive-cone"
    elif t and proof and any(f) and max(shifted)<=0:
        expected="NO","negative-cone"
    elif t and proof and any(f) and tangent:
        expected="NO","tangent"
    elif t and proof and any(f) and (dep:=depth(dual(n,d,z))) is not None:
        expected="NO","polar-"+str(dep)
    else:
        expected="HOLD","open"
    need((status,rule)==expected,"polar verdict")

if __name__=="__main__":
    os.umask(0o077)
    main(Path(sys.argv[1]),Path(sys.argv[2]),ALL,verify,Path(sys.argv[3]) if len(sys.argv)>3 else None)
