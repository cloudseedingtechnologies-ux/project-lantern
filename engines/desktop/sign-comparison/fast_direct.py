"""Optimized direct comparison using the same base arithmetic as fast_center.
Never writes to the base implementation. Input validation and ROM digest are external.
"""
from fast_center import s,w,powers,contract,gram,check,units
import moment
def certificate(f,a,k,weighted):
    b=(12*a).bit_length()
    m=80 if b<=20 else 64 if b<=25 else 48 if b<=34 else 40
    strides=[a*j for j in range(1,13)]
    v=list(f[1:])
    x=sum(f)
    for r in range(1,m+1):
        for j in range(12):v[j]*=strides[j]
        x=(x*r<<k)+sum(v)
        if x>=s.EDGE:
            x=s.EDGE
            break
        if x<=-s.EDGE:
            x=-s.EDGE
            break
    h=m.bit_length()-1
    if weighted:
        if r==m:
            total=sum(abs(z)*b0 for z,b0 in zip(v,strides))
        else:
            # Clipping never reverses. Finish only the absolute moment at the required degree.
            left=m+1-r
            total=sum(abs(z)*b0**left for z,b0 in zip(v,strides) if z)
        radius=total>>h
    else:
        radius=sum(map(abs,f))<<((m+1)*b-h)
    y=x<<k
    return a,k,x,radius,1 if y>radius else -1 if y< -radius else 0

def decide(bank,t,rom,weighted=True):
    check(type(t) is int and abs(t)<=w.A and len(rom)==1298)
    selected=moment.route(t)
    L=powers(t,rom,selected)
    it=zip(*(bank if t>=0 else bank[::-1]))
    d=next(it)
    r=(sum(d)-1).bit_length()
    den=contract(d,L)
    u=[[0]*(i+1) for i in range(4)]
    z=[]
    near=True
    for v in it:
        if not any(v):
            z.append(0)
            continue
        n=contract(v,L)
        idx,ok,mid=w.rounding(n,den,t,r)
        if near and not ok:
            near=(idx%2==0 and all(x<<1==mid*m for x,m in zip(v,d)))
        z.append(idx if idx>=0 else 32768-idx)
        gram(u,v+(units(idx),))
    f,zz,C=w.polar(u,d)
    lo,hi=w.interval(f,L,t)
    sig="ZERO" if lo==hi==w.Z else "POS" if lo>w.Z else "NEG" if hi<w.Z else "OPEN"
    charge=1<<(188+(((zz-1).bit_length()+1)>>1)+2*(den[0].bit_length()-1600)) if zz else 0
    proof=certificate(f,*selected,weighted) if selected else None
    vote=proof[-1] if selected else 0
    if lo>=w.Z:
        status,rule="YES","margin"
    elif not zz:
        status,rule="NO","tiny"
    elif near and hi<w.Z:
        status,rule="NO","nearest"
    elif hi<(-1,w.MASK,(1<<1600)-charge):
        status,rule="NO","distance"
    elif vote>0:
        status,rule="YES","series"
    elif vote<0 and near:
        status,rule="NO","series"
    else:
        pos,neg=w.shifted_signs(f)
        if t and pos:
            status,rule="YES","positive-cone"
        elif t and near and any(f) and neg:
            status,rule="NO","negative-cone"
        elif t and near and any(f) and all(sum(row)==0 for row in C):
            status,rule="NO","tangent"
        elif t and near and any(f) and (j:=w.cone(C)) is not None:
            status,rule="NO","polar-"+str(j)
        else:
            status,rule="HOLD","open"
    return tuple(z),status,sig,near,lo,hi,f,400,rule,charge,proof
