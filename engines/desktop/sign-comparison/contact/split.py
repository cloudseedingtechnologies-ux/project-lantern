"""Retrospective split Gram companion to single.py. Keep original proposal and
all original tests. Only new decision is a final exact sign check on a prior HOLD.
No outside input to the splitting decision. Verified bank and tables required.
"""
import algebra
from limbs import unpack
from centered import (wide,A,P,K,J,E,MASK,Z,check,lane,three,mult,norm,accum,rounding,
                      gram,units,polar,interval,shifted_signs,cone,EDGE,provision,smallpowers,route)

def decide(bank,T,image,tables):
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
    S=[[0]*(j+1) for j in range(4)]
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
        choose=idx==0 and any((abs(x)<<1)>m for x,m in zip(v,d))
        gram(S if choose else G,v+[units(idx)])
    for j in range(4):
        for k in range(j+1):
            G[j][k]=lane(G[j][k]+S[j][k])
    selected=unpack(S)
    bands=[0]*13
    for j in range(7):
        for k in range(j+1):
            bands[j+k]+=selected[j][k]<<(k!=j)
    f,zz,C=polar(G,d)
    witnessed=any(f) and all(x==(-99)*y for x,y in zip(f,bands))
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
    proof=None
    vote=None
    if lo<Z and zz and not (near and hi<Z) and hi>=(-1,MASK,(1<<K)-pen):
        h=3 if small[1]>=115 else 4
        vote,mark,bits,coeff=algebra.lift(f,abs(T),h,table=tables[h])
        proof=(h,mark,bits,coeff,vote)
    vote=vote or 0
    if lo>=Z:
        status,rule="YES","margin"
    elif not zz:
        status,rule="NO","tiny"
    elif near and hi<Z:
        status,rule="NO","nearest"
    elif hi<(-1,MASK,(1<<K)-pen):
        status,rule="NO","distance"
    elif vote>0:
        status,rule="YES","lift"
    elif vote<0 and near:
        status,rule="NO","lift"
    elif T and pos:
        status,rule="YES","positive-cone"
    elif T and near and any(f) and neg:
        status,rule="NO","negative-cone"
    elif T and near and any(f) and all(sum(row)==0 for row in C):
        status,rule="NO","tangent"
    elif T and near and any(f) and (j:=cone(C)) is not None:
        status,rule="NO","polar-"+str(j)
    elif near and T and witnessed:
        status,rule="NO","sum-of-squares"
    else:
        status,rule="HOLD","open"
    return tuple(words),status,sig,near,lo,hi,f,P//12,rule,pen,proof
