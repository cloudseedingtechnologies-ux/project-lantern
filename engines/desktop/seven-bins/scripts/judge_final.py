"""Full-width shadow plus independent unbounded exact-grade checks, all final arms."""
from pathlib import Path
import sys,os,math
from functools import lru_cache
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import judge3,judge
from judge2 import ref,need,dot
ALL=judge3.ALL+("wide",)
S=1<<4800
C=tuple(S//(math.factorial(i)<<32*i) for i in range(128))

@lru_cache(maxsize=256)
def weights(t):
    y=0
    for c in reversed(C):
        y=c+abs(t)*y//(1<<149)
    for _ in range(32):
        y=y*y//S
    out=[S]
    for j in range(12):
        out.append(y*out[-1]//S)
    return tuple(out)
def verify(arm,row,t,d,n,w,g):
    if arm!="wide":
        return judge3.verify(arm,row,t,d,n,w,g)
    _,status,sig,near,l,h,_,b,rule,p=row
    L=weights(t)
    den=dot(d,L[:7])
    z=tuple(map(ref.units,w))
    guard=(42+11+136+(sum(d)-1).bit_length())
    proof=True
    for a,v,m in zip(n,z,w,strict=True):
        q=dot(a,L[:7])
        i=ref.nearest_index(q,den)
        need(ref.raw(i)==m,"4800-bit rational rounding")
        for di in (-1,1):
            mid=v+ref.signed_index(i+di)
            diff=mid*den-2*q
            need(di*diff>=0,"midpoint slack")
            if t and abs(diff)<=1<<guard:
                proof &= i%2==0 and all(mid*x==2*y for x,y in zip(d,a,strict=True))
    f=ref.residual_margin(n,d,z)
    val=dot(f,L)
    err=(sum(map(abs,f))<<64) if t else 0
    zz=dot(z,z)
    penalty=0 if not zz else 1<<(188+((zz-1).bit_length()+1)//2+2*(den.bit_length()-4800))
    need((l,h,b,p,near)==(val-err,val+err,400,penalty,proof),"4800-bit interval and guard")
    tr=[sum(math.comb(j,i)*f[j] for j in range(i,13)) for i in range(13)]
    if l>=0:
        expect="YES","margin"
    elif not zz:
        expect="NO","tiny"
    elif proof and h<0:
        expect="NO","nearest"
    elif h< -penalty:
        expect="NO","distance"
    elif t and min(tr)>=0:
        expect="YES","positive-cone"
    elif t and proof and any(f) and max(tr)<=0:
        expect="NO","negative-cone"
    elif t and proof and any(f):
        a=judge3.dual(n,d,z)
        if not any(map(sum,a)):
            expect="NO","tangent"
        elif (j:=judge3.depth(a)) is not None:
            expect="NO","polar-"+str(j)
        else:
            expect="HOLD","open"
    else:
        expect="HOLD","open"
    need((status,rule)==expect,"4800-bit decision")

if __name__=="__main__":
    os.umask(0o077)
    judge.main(Path(sys.argv[1]),Path(sys.argv[2]),ALL,verify,Path(sys.argv[3]) if len(sys.argv)>3 else None)
