"""Lantern Desktop, wide fixed reader. Frozen geometry from the polar experiment.
ROM and legal bank verified at intake. Arithmetic below uses bounded signed lanes.
All nonzero output is canonical nearest-even on the one rational proxy.
"""
from desktop import check,lane,encode,units
from geometry import polar,cone
from limbs import shifted_signs
A=1<<149
P,M,R,E=4800,127,32,42
Q,K,J=1200,1600,2400
MASK=(1<<K)-1
RAD=600
HEADER=b'LW03'+Q.to_bytes(2,'big')+K.to_bytes(2,'big')+bytes([M,R,E,12,149,64,7,3])
Z=(0,0,0)

def provision():
    from math import factorial
    check(factorial(M+1)<<((M+1)*R)>2<<P and (3*(2*M+2))<<R<1<<E)
    buf=bytearray(HEADER)
    last=0
    for i in range(M,0,-1):
        term=(1<<P)//(factorial(i)<<(R*i))
        q,rem=divmod(term,(i+1)<<R)
        check(q==last)
        last=term
        buf+=rem.to_bytes(5,"little")
    check(len(buf)==651)
    return bytes(buf)

def split(x):
    high,low=x
    mask=(1<<Q)-1
    return low&mask,low>>Q,high&mask,high>>Q

def mult(x,y):
    """Four digits per operand. Carry integer positions 0 through 5."""
    u,v=split(x),split(y)
    for j in range(7):
        i=max(0,j-3)
        q=lane(u[i]*v[j-i])
        for h in range(i+1,min(3,j)+1):
            q=lane(q+lane(u[h]*v[j-h]))
        if j:
            q=lane(q+carry)
        if j==4:
            low=q&((1<<Q)-1)
        if j==5:
            low|=(q&((1<<Q)-1))<<Q
        if j<6:
            carry=q>>Q
    return q,low

def three(x):
    high,low=x
    return high>>800,((high&((1<<800)-1))<<800)|(low>>K),low&MASK

def powers(T,image):
    check(type(T) is int and abs(T)<=A and len(image)==651 and image[:16]==HEADER)
    t=abs(T)
    off=16
    ch=cl=yh=yl=0
    jmask=(1<<J)-1
    for i in range(M,0,-1):
        rem=int.from_bytes(image[off:off+5],"little")
        off+=5
        if i==M:
            cl=yl=rem
            continue
        q=lane((lane(cl*(i+1))<<R)+rem)
        cl=q&jmask
        ch=lane((lane(ch*(i+1))<<R)+(q>>J))
        lo=lane(lane(yl*t)+(cl<<149))
        hi=lane(lane(lane(yh*t)+(ch<<149))+(lo>>J))
        yh=hi>>149
        yl=((hi&((1<<149)-1))<<(J-149))|((lo&jmask)>>149)
    lo=lane(yl*t)
    hi=lane(lane(lane(yh*t)+(1<<(J+149)))+(lo>>J))
    x=(hi>>149,((hi&((1<<149)-1))<<(J-149))|((lo&jmask)>>149))
    for _ in range(R):
        x=mult(x,x)
    L=[(1<<K,0,0),three(x)]
    y=x
    for _ in range(11):
        y=mult(y,x)
        L.append(three(y))
    check(L[0]<=L[1]<=L[6]<(433<<K,0,0) and L[12]<(1<<(K+18),0,0))
    return L

def accum(v,L):
    """Unnormalized dot of triples. L[0]=2^4800. Start low limbs at j=1."""
    a,b,c=L[1]
    h=lane((v[0]<<K)+lane(v[1]*a))
    m=lane(v[1]*b)
    l=lane(v[1]*c)
    for j in range(2,len(v)):
        x,y,z=L[j]
        h=lane(h+lane(v[j]*x))
        m=lane(m+lane(v[j]*y))
        l=lane(l+lane(v[j]*z))
    return h,m,l
def norm(h,m,l):
    m=lane(m+(l>>K))
    return lane(h+(m>>K)),m&MASK,l&MASK

def rounding(n,d,T,r):
    nh,nm,nl=n
    dh,dm,dl=d
    i=encode(max(-(dh<<133),min(dh<<133,nh)),dh)
    z=units(i)
    side=1 if nh>=lane(z*dh) else -1
    j=i+side
    mid=z+units(j)
    h,m,l=norm(lane((nh<<1)-lane(mid*dh)),lane((nm<<1)-lane(mid*dm)),lane((nl<<1)-lane(mid*dl)))
    zero=h==m==l==0
    positive=h>0 or (h==0 and (m!=0 or l!=0))
    if ((i&1) if zero else positive==(side==1)):
        i=j
    limit=1<<(E+11+136+r)
    weak=(h==0 and m==0 and l<=limit) or (h== -1 and m==MASK and (MASK^l)<limit)
    check(abs(i)<=0x3f80)
    return i,T==0 or not weak,mid

def packs(v):
    # a=x+2^600 y, b=x+2^1200 y. Replicate the low field's sign when widening.
    low=(1<<RAD)-1
    fill=low<<RAD
    a=[lane(v[j]+(v[j+1]<<RAD)) for j in (0,2,4,6)]
    b=[lane(((x>>RAD)<<(RAD*2)) | (x&low) | (fill if x&(1<<(RAD-1)) else 0)) for x in a]
    return a,b

def gram(G,v):
    a,b=packs(v)
    for i in range(4):
        for j in range(i+1):
            G[i][j]=lane(G[i][j]+lane(a[i]*b[j]))

def interval(f,L,T):
    a,b,c=accum(f,L)
    rad=(sum(map(abs,f))<<64) if T else 0
    check(rad<1<<665)
    return norm(a,b,lane(c-rad)),norm(a,b,lane(c+rad))

def decide(bank,T,image):
    L=powers(T,image)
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
    if lo>=Z:
        status,rule="YES","margin"
    elif not zz:
        status,rule="NO","tiny"
    elif near and hi<Z:
        status,rule="NO","nearest"
    elif hi<(-1,MASK,(1<<K)-pen):
        status,rule="NO","distance"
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
    return tuple(words),status,sig,near,lo,hi,f,P//12,rule,pen
