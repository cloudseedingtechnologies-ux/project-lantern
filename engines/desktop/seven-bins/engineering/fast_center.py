"""CPU-only exact implementation of the locked centered route. Same inputs, words,
intervals, rules and clipped certificate. Verified bank and ROM are preconditions.
Short-circuit saturated sums and use explicit four-digit square and product columns.
"""
import series as s
import centered as c
import wide as w
from lean_cpu import build,contract,gram
from desktop import check,units
A=(1<<1200)-1
B=(1<<2400)-1
C=(1<<149)-1
def square(v):
    x,y=v
    a,b,h,d=y&A,y>>1200,x&A,x>>1200
    q=(a*a)>>1200
    q=((a*b<<1)+q)>>1200
    q=((a*h<<1)+b*b+q)>>1200
    q=(((a*d+b*h)<<1)+q)>>1200
    q=(b*d<<1)+h*h+q
    lo=q&A
    q=(d*h<<1)+(q>>1200)
    return d*d+(q>>1200),lo|((q&A)<<1200)
def multiply(x,t):
    u,v=x
    a,b,h,d=v&A,v>>1200,u&A,u>>1200
    e,f,g,k=t
    q=a*e>>1200
    q=(a*f+b*e+q)>>1200
    q=(a*g+b*f+h*e+q)>>1200
    q=(a*k+b*g+h*f+d*e+q)>>1200
    q=b*k+h*g+d*f+q
    lo=q&A
    q=h*k+d*g+(q>>1200)
    return d*k+(q>>1200),lo|((q&A)<<1200)
def powers(T,rom,small):
    t=abs(T)
    if not t:return [(1<<1600,0,0)]*13
    if small:
        buf=rom[651:]
        check(buf[:16]==s.SMALL)
        ch=yh=int.from_bytes(buf[316:576],"little")
        cl=yl=int.from_bytes(buf[16:316],"little")
        end,r,offset,stride=71,0,576,1
    else:
        buf=rom[:651]
        check(buf[:16]==w.HEADER)
        ch=yh=0
        cl=yl=int.from_bytes(buf[16:21],"little")
        end,r,offset,stride=126,32,21,5
    for j in range(end+1,1,-1):
        rem=buf[offset] if small else int.from_bytes(buf[offset:offset+5],"little")
        offset+=stride
        tmp=(cl*j<<r)+rem
        cl=tmp&B
        ch=(ch*j<<r)+(tmp>>2400)
        lo=yl*t+(cl<<149)
        hi=yh*t+(ch<<149)+(lo>>2400)
        yh=hi>>149
        yl=((hi&C)<<2251)|((lo&B)>>149)
    lo=yl*t
    hi=yh*t+(1<<2549)+(lo>>2400)
    x=hi>>149,((hi&C)<<2251)|((lo&B)>>149)
    for _ in range(r):x=square(x)
    y=square(x)
    L=[(1<<1600,0,0),w.three(x),w.three(y)]
    base=w.split(x)
    for _ in range(10):
        y=multiply(y,base)
        L.append(w.three(y))
    check(L[0]<=L[1]<=L[6]<(433<<1600,0,0) and L[12]<(1<<(1600+18),0,0))
    return L

def certificate(f,a,k):
    phi=sum(map(abs,f))
    b=(6*a).bit_length()
    m=c.ORDERS[b]
    x=sum(f)
    strides=[i*a for i in range(1,7)]
    even=[f[6+r]+f[6-r] for r in range(1,7)]
    odd=[(f[6+r]-f[6-r])*strides[r-1] for r in range(1,7)]
    squares=[r*r for r in strides]
    for j in range(1,m+1):
        y=odd if j&1 else even
        if j!=1:
            for i in range(6):y[i]*=squares[i]
        x=(x*j<<k)+sum(y)
        if x>=s.EDGE:
            x=s.EDGE
            break
        if x<=-s.EDGE:
            x=-s.EDGE
            break
    limit=phi<<((m+1)*b-(m.bit_length()-1))
    test=x<<k
    return a,k,x,limit,1 if test>limit else -1 if test< -limit else 0

def decide(bank,t,rom):
    check(type(t) is int and abs(t)<=w.A and len(rom)==1298)
    selected=c.route(t)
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
    proof=certificate(f,*selected) if selected else None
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
