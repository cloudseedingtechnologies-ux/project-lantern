"""Follow-up Desktop reader. Two-part integers with a fixed three-digit weight multiply.
No oracle, producer, challenge or file-system dependency. Requires a prevalidated bank.
All online operands fit in a signed 2560-bit lane. Bigger quantities stay split.
"""
from desktop import lane,check,units,encode
K=1120
P=3*K
M,R,E=90,32,42
H=1<<K
MASK=H-1
A=1<<149
RAD=600
HEADER=b'LS02'+K.to_bytes(2,'big')+bytes([M,R,E,12,149,64,7,10,99,100])

def provision():
    from math import factorial
    check((factorial(M+1)<<((M+1)*R))>2<<P)
    check((3*(2*M+2)<<R)<(1<<E))
    data=bytearray(HEADER)
    last=0
    for i in range(M,0,-1):
        c=(1<<P)//(factorial(i)<<(R*i))
        a,b=divmod(c,(i+1)<<R)
        check(a==last)
        last=c
        data+=b.to_bytes(5,"little")
    check(len(data)==466)
    return bytes(data)

def mul(x,y):
    """floor(x*y/H^3) by a fixed 3x3 digit product. Only used on positive weights."""
    a,b=x
    c,d=y
    u,v=a&MASK,a>>K
    w,z=c&MASK,c>>K
    carry=lane(b*d)>>K
    carry=lane(lane(lane(b*w)+lane(u*d))+carry)>>K
    carry=lane(lane(lane(lane(b*z)+lane(u*w))+lane(v*d))+carry)>>K
    low=lane(lane(lane(u*z)+lane(v*w))+carry)
    top=lane(lane(v*z)+(low>>K))
    return top,low&MASK

def powers(T,image):
    check(type(T) is int and abs(T)<=A and len(image)==466 and image[:16]==HEADER)
    t=abs(T)
    pos=16
    ch=cl=yh=yl=0
    for i in range(M,0,-1):
        rem=int.from_bytes(image[pos:pos+5],"little")
        pos+=5
        if i==M:
            cl=yl=rem
            continue
        carry=lane((lane(cl*(i+1))<<R)+rem)
        cl=carry&MASK
        ch=lane((lane(ch*(i+1))<<R)+(carry>>K))
        lo=lane(lane(yl*t)+(cl<<149))
        hi=lane(lane(lane(yh*t)+(ch<<149))+(lo>>K))
        yh=hi>>149
        yl=((hi&((1<<149)-1))<<(K-149))|((lo&MASK)>>149)
    lo=lane(yl*t)
    hi=lane(lane(lane(yh*t)+(1<<(2*K+149)))+(lo>>K))
    x=(hi>>149,((hi&((1<<149)-1))<<(K-149))|((lo&MASK)>>149))
    for _ in range(R):
        x=mul(x,x)
    L=[(1<<(2*K),0),x]
    for _ in range(11):
        L.append(mul(L[-1],x))
    check(L[0]<=L[1]<=L[6]<(433<<(2*K),0) and L[12]<(1<<(2*K+18),0))
    return L

def contract(v,L):
    h=v[0]<<(2*K)
    low=0
    for i in range(1,7):
        x,y=L[i]
        h=lane(h+lane(v[i]*x))
        low=lane(low+lane(v[i]*y))
    return lane(h+(low>>K)),low&MASK

def rounding(n,d,T,r):
    """Bracket from high ratio. Only the nearer-side midpoint can be crossed."""
    nh,nl=n
    dh,dl=d
    # If high limbs round slightly past a legal unit, clip to the grid endpoint.
    i=encode(max(-(dh<<133),min(nh,dh<<133)),dh)
    z=units(i)
    side=1 if lane(nh-lane(z*dh))>=0 else -1
    j=i+side
    midpoint=z+units(j)
    l=lane((nl<<1)-lane(midpoint*dl))
    h=lane(lane((nh<<1)-lane(midpoint*dh))+(l>>K))
    l &= MASK
    positive=h>0 or (h==0 and l!=0)
    zero=h==l==0
    if ((i&1) if zero else positive==(side==1)):
        i=j
    # If h=-1 then ~l & MASK = absolute distance minus one.
    limit=1<<(E+11+136+r)
    guard=(T==0 or h>0 or h< -1 or (l>limit if h==0 else (MASK^l)>=limit))
    check(abs(i)<=0x3f80)
    return i,guard

def gram_update(G,v):
    # Four pairs. Packed coefficient order is low-low, high-low, low-high, high-high.
    a=[lane(v[i]+(v[i+1]<<RAD)) for i in (0,2,4,6)]
    b=[lane(v[i]+(v[i+1]<<(2*RAD))) for i in (0,2,4,6)]
    for i in range(4):
        for j in range(i+1):
            G[i][j]=lane(G[i][j]+lane(a[i]*b[j]))

def unpack(G):
    center=1<<(RAD-1)
    mask=(center<<1)-1
    bias=center|(center<<RAD)|(center<<(2*RAD))|(center<<(3*RAD))
    # Clear each packed field after splitting to keep the scratch schedule bounded.
    m=[[0]*(i+1) for i in range(8)]
    for i in range(4):
        for j in range(i+1):
            x=lane(G[i][j]+bias)
            G[i][j]=0
            for a in range(2):
                for b in range(2):
                    if 2*j+b<=2*i+a:
                        q=((x>>((a+2*b)*RAD))&mask)-center
                        check(abs(q)<=1<<592)
                        m[2*i+a][2*j+b]=q
    return m

def margin(G,d):
    q=unpack(G)
    zz=q[7][7]
    aux=[100*q[7][j]-50*d[j]*zz for j in range(7)]
    f=[0]*13
    sums=[0]*7
    for j in range(7):
        for k in range(j+1):
            a=d[j]*aux[k]+d[k]*aux[j]-99*q[j][k]
            sums[j]+=a
            if j!=k:
                sums[k]+=a
            f[j+k]+=a<<(j!=k)
    return tuple(f),zz,not any(sums)

def interval(f,L,T):
    # Evaluate with S=B^2 and B=2^1680. Return endpoints in base B.
    k=P>>1
    mask=(1<<k)-1
    sh=k-K
    high=f[0]<<k
    low=0
    for i in range(1,13):
        u,v=L[i]
        a=u>>sh
        b=((u&((1<<sh)-1))<<K)|v
        high=lane(high+lane(a*f[i]))
        low=lane(low+lane(b*f[i]))
    err=(sum(map(abs,f))<<(E+22)) if T else 0
    check(err<1<<668)
    lo=lane(low-err)
    hi=lane(low+err)
    return (lane(high+(lo>>k)),lo&mask),(lane(high+(hi>>k)),hi&mask)

def shifted_signs(f):
    c=list(f)
    for i in range(11,-1,-1):
        for j in range(i,12):
            c[j]+=c[j+1]
    return min(c)>=0,max(c)<=0

def test(bank,T,image,geometric=True):
    # One fixed proposal. No rerouting, retries, additional candidate, or evaluator.
    L=powers(T,image)
    b=bank if T>=0 else bank[::-1]
    d=[a[0] for a in b]
    r=(sum(d)-1).bit_length()
    den=contract(d,L)
    check(0<=r<=160 and den[0]>=1<<(2*K))
    packed=[[0]*(j+1) for j in range(4)]
    words=[]
    nearest=True
    for i in range(1,65):
        v=[a[i] for a in b]
        n=contract(v,L)
        code,safe=rounding(n,den,T,r)
        words.append(code if code>=0 else 32768-code)
        nearest &= safe
        gram_update(packed,v+[units(code)])
    f,zz,tangent=margin(packed,d)
    lo,hi=interval(f,L,T)
    pos,neg=shifted_signs(f)
    z=(0,0)
    check(lo<=hi)
    sig="ZERO" if lo==hi==z else "POS" if lo>z else "NEG" if hi<z else "OPEN"
    pen=0
    if zz:
        zlog=((zz-1).bit_length()+1)>>1
        dlog=den[0].bit_length()-2*K
        pen=1<<(E+146+zlog+2*dlog)
        check(pen<1<<668)
    if lo>=z:
        status,rule="YES","margin"
    elif not zz:
        # A zero target makes f identically zero at nonzero tick; at T=0 exact.
        status,rule="NO","tiny"
    elif nearest and hi<z:
        status,rule="NO","nearest"
    elif hi<(-1,(1<<(P>>1))-pen):
        status,rule="NO","distance"
    elif geometric and T and pos:
        status,rule="YES","positive-cone"
    elif geometric and T and nearest and any(f) and (tangent or neg):
        status,rule="NO","tangent" if tangent else "negative-cone"
    else:
        status,rule="HOLD","open"
    return tuple(words),status,sig,nearest,lo,hi,f,P//12,rule,pen
