"""Exploratory post-D schedule. No new prospective claim.
This is a separate reader, preserving the locked scripts/series.py and series.bin.
The stored image is unchanged. Use this code's own source hash to identify its rule.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from series import (wide,A,P,K,J,E,MASK,Z,check,lane,three,mult,norm,accum,rounding,
                    gram,units,polar,interval,shifted_signs,cone,EDGE,provision,smallpowers)

def route(T):
    num=abs(T)
    if not 0<num<=1<<85:
        return None
    s=(num&-num).bit_length()-1
    a=num>>s
    return (a,149-s) if a<=((1<<41)-1)//12 else None

def certificate(f,a,k):
    # S_m = m! 2^(km) times the truncated P(exp(a/2^k)). Clamping only affects
    # signs already irrevocable. No precision choice, no test for a retry.
    phi=sum(map(abs,f))
    check(phi<1<<601 and 1<=a and (12*a).bit_length()<=41 and 64<=k<=149)
    v=list(f[1:])
    b=[i*a for i in range(1,13)]
    x=sum(f)
    ell=(12*a).bit_length()
    length=80 if ell<=20 else 64 if ell<=25 else 48 if ell<=34 else 40
    for m in range(1,length+1):
        for j in range(12):
            v[j]=lane(v[j]*b[j])
        x=max(-EDGE,min(EDGE,lane((lane(x*m)<<k)+sum(v))))
    threshold=lane(phi<<((length+1)*ell - (6 if length>=64 else 5)))
    y=lane(x<<k)
    s=1 if y>threshold else -1 if y< -threshold else 0
    return a,k,x,threshold,s

def decide(bank,T,image):
    check(type(T) is int and abs(T)<=A and len(image)==1298)
    small=route(T)
    if not small:
        return wide.decide(bank,T,image[:651])+(None,)
    L=smallpowers(T,image[651:])
    b=bank if T>=0 else bank[::-1]
    d=[x[0] for x in b]
    r=(sum(d)-1).bit_length()
    den=norm(*accum(d,L))
    check(0<=r<=160 and den[0]>=1<<K)
    G=[[0]*(j+1) for j in range(4)]
    near=True
    words=[]
    for i in range(1,65):
        v=[x[i] for x in b]
        q=norm(*accum(v,L))
        idx,guard,mid=rounding(q,den,T,r)
        identity=True
        for j in range(7):
            identity &= ((v[j]<<1)==mid*d[j])
        near &= guard or (identity and idx%2==0)
        words.append(idx if idx>=0 else 32768-idx)
        gram(G,v+[units(idx)])
    f,zz,C=polar(G,d)
    lo,hi=interval(f,L,T)
    check(lo<=hi)
    sig="ZERO" if lo==hi==Z else "POS" if lo>Z else "NEG" if hi<Z else "OPEN"
    pen=0
    if zz:
        zlog=((zz-1).bit_length()+1)>>1
        dlog=den[0].bit_length()-K
        pen=1<<(E+146+zlog+2*dlog)
        check(pen<1<<668)
    pos,neg=shifted_signs(f)
    proof=certificate(f,*small)
    vote=proof[-1]
    if lo>=Z:
        status,rule="YES","margin"
    elif not zz:
        status,rule="NO","tiny"
    elif near and hi<Z:
        status,rule="NO","nearest"
    elif hi<(-1,MASK,(1<<K)-pen):
        status,rule="NO","distance"
    elif vote>0:
        status,rule="YES","series"
    elif vote<0 and near:
        status,rule="NO","series"
    elif T and pos:
        status,rule="YES","positive-cone"
    elif T and near and any(f) and neg:
        status,rule="NO","negative-cone"
    elif T and near and any(f) and all(sum(row)==0 for row in C):
        status,rule="NO","tangent"
    elif T and near and any(f) and (j:=cone(C)) is not None:
        status,rule="NO","polar-"+str(j)
    else:
        status,rule="HOLD","open"
    return tuple(words),status,sig,near,lo,hi,f,P//12,rule,pen,proof
