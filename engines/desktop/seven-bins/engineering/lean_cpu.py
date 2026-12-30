"""Post-study CPU experiment. Same complete record as series.decide on validated input.
No mutable global caches. The byte schedule remains a logical proposal only.
"""
import series as s
import wide as w
from desktop import check,units
R=600
M=(1<<600)-1
PATCH=M<<600
NEG=1<<599
def build(rows):
    """Exactly the run-length update semantics of stream.build, without a BF16 table."""
    bank=[[0]*65 for _ in range(7)]
    n=0
    for a,j,words,c in rows:
        if type(a) is not int or type(j) is not int or type(c) is not int or not (
            -144<=a<=0 and 0<=j<=6 and len(words)==64 and 0<c<=65536-n):
            raise ValueError("record")
        n+=c
        m=c<<(144+a)
        b=bank[j]
        b[0]+=m
        for k,q in enumerate(words,1):
            if type(q) is not int or q<0 or q>=65536 or q&32767>16256:
                raise ValueError("BF16 value")
            v=q&32767
            if v:
                e=v>>7
                # Algebraically commute the shifts through the multiply.
                x=((128+(v&127))*m)<<(e-1) if e else v*m
                b[k]+= -x if q>=32768 else x
    if not n:
        raise ValueError("empty stream")
    return tuple(map(tuple,bank))

def certificate(f,a,k):
    """Return the exact saturated state early if no remaining terms can change it."""
    phi=sum(map(abs,f))
    x=sum(f)
    b=[i*a for i in range(1,13)]
    v=list(f[1:])
    for m in range(1,81):
        for i in range(12):
            v[i]*=b[i]
        x=(x*m<<k)+sum(v)
        if x>=s.EDGE:
            x=s.EDGE
            break
        if x<=-s.EDGE:
            x=-s.EDGE
            break
    limit=phi<<(81*b[-1].bit_length()-6)
    sign=1 if x<<k>limit else -1 if x<<k < -limit else 0
    return (a,k,x,limit,sign)

def contract(v,L):
    h,m,l=v[0]<<1600,0,0
    # Python uses compact direct sums for the first low products below.
    u=v[1]
    a,b,c=L[1]
    h+=u*a
    m=u*b
    l=u*c
    for j in range(2,7):
        u=v[j]
        if u:
            a,b,c=L[j]
            h+=u*a
            m+=u*b
            l+=u*c
    return w.norm(h,m,l)

def gram(u,v):
    if any(v):
        x0=v[0]+(v[1]<<R)
        x1=v[2]+(v[3]<<R)
        x2=v[4]+(v[5]<<R)
        x3=v[6]+(v[7]<<R)
        y0=((x0>>R)<<1200)|(x0&M)|(PATCH if x0&NEG else 0)
        y1=((x1>>R)<<1200)|(x1&M)|(PATCH if x1&NEG else 0)
        y2=((x2>>R)<<1200)|(x2&M)|(PATCH if x2&NEG else 0)
        y3=((x3>>R)<<1200)|(x3&M)|(PATCH if x3&NEG else 0)
        u[0][0]+=x0*y0
        u[1][0]+=x1*y0
        u[1][1]+=x1*y1
        u[2][0]+=x2*y0
        u[2][1]+=x2*y1
        u[2][2]+=x2*y2
        u[3][0]+=x3*y0
        u[3][1]+=x3*y1
        u[3][2]+=x3*y2
        u[3][3]+=x3*y3

def decide(bank,t,rom):
    check(type(t) is int and abs(t)<=w.A and len(rom)==1298)
    selected=s.route(t)
    L=s.smallpowers(t,rom[651:]) if selected else w.powers(t,rom[:651])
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
