"""Experimental follow-up on the two-sided contact stress. Separate from all three locks.
One preselected route. Reuses wide arithmetic, with a direct signed expansion at small ticks.
"""
import wide
from wide import (A,P,K,J,E,MASK,Z,check,lane,three,mult,norm,accum,rounding,gram,
                  units,polar,interval,shifted_signs,cone)
EDGE=1<<2250
SMALL=b'LX04'+bytes([72,80,64,16])+bytes(8)

def route(T):
    num=abs(T)
    if not 0<num<=1<<85:
        return None
    s=(num&-num).bit_length()-1
    a=num>>s
    return (a,149-s) if a<65536 else None

def provision():
    from math import factorial
    check((factorial(73)<<(64*73))>2<<P)
    # The reduced Taylor argument is already tiny, but C_73 itself is nonzero.
    # Store the high starting coefficient with its own exact bytes.
    top=(1<<P)//factorial(72)
    buf=bytearray(SMALL)
    buf+=top.to_bytes(560,"little")
    for i in range(71,0,-1):
        c=(1<<P)//factorial(i)
        q,r=divmod(c,i+1)
        check(q==top)
        top=c
        buf.append(r)
    check(len(buf)==647)
    return wide.provision()+bytes(buf)

def smallpowers(T,image):
    check(image[:16]==SMALL and len(image)==647)
    jmask=(1<<J)-1
    ch=yh=int.from_bytes(image[316:576],"little")
    cl=yl=int.from_bytes(image[16:316],"little")
    t=abs(T)
    for i in range(71,0,-1):
        rem=image[576+71-i]
        q=lane(lane(cl*(i+1))+rem)
        cl=q&jmask
        ch=lane(lane(ch*(i+1))+(q>>J))
        lo=lane(lane(yl*t)+(cl<<149))
        hi=lane(lane(lane(yh*t)+(ch<<149))+(lo>>J))
        yh=hi>>149
        yl=((hi&((1<<149)-1))<<(J-149))|((lo&jmask)>>149)
    lo=lane(yl*t)
    hi=lane(lane(lane(yh*t)+(1<<(J+149)))+(lo>>J))
    x=(hi>>149,((hi&((1<<149)-1))<<(J-149))|((lo&jmask)>>149))
    L=[(1<<K,0,0),three(x)]
    y=x
    for _ in range(11):
        y=mult(y,x)
        L.append(three(y))
    check(L[0]<=L[1]<=L[6]<(433<<K,0,0) and L[12]<(1<<(K+18),0,0))
    return L

def certificate(f,a,k):
    # S_m = m! 2^(km) times the truncated P(exp(a/2^k)). Clamping only affects
    # signs already irrevocable. No precision choice, no test for a retry.
    phi=sum(map(abs,f))
    check(phi<1<<601 and 1<=a<65536 and 64<=k<=149)
    v=list(f[1:])
    b=[i*a for i in range(1,13)]
    x=sum(f)
    for m in range(1,81):
        for j in range(12):
            v[j]=lane(v[j]*b[j])
        x=max(-EDGE,min(EDGE,lane((lane(x*m)<<k)+sum(v))))
    threshold=lane(phi<<(81*b[-1].bit_length()-6))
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
