"""Query-independent Chebyshev-node approximation on the full planar integer logit grid."""
from sources import need
from rom import floor_exp,enc,dec,pad,slots
from math import gcd,comb,prod
from fractions import Fraction
from arc_math import point,basis
from functools import lru_cache
PREC=224
Q=1<<PREC
PAIR=((1,0),(0,1),(1,1),(1,-1))
ALL=tuple((a,b) for a in range(-16,17)for b in range(-16,17)if 1<=abs(a)+abs(b)<=16)
RAYS=tuple((a,b) for a,b in ALL if (a>0 or (a==0 and b>0))and gcd(a,b)==1)
need(len(RAYS)==160 and len(ALL)==544,'directions')
NODES={
10:(-2027,-1863,-1548,-1107,-577,0,577,1107,1548,1863,2027),
14:(-2037,-1948,-1774,-1522,-1204,-833,-426,0,426,833,1204,1522,1774,1948,2037),
16:(-2039,-1970,-1833,-1634,-1380,-1078,-740,-376,0,376,740,1078,1380,1634,1833,1970,2039)}
def ray(a,b):
    g=gcd(a,b)
    if a<0 or (not a and b<0):g=-g
    return a//g,b//g
def poly(d):
    nodes=NODES[d]
    values=[Fraction(floor_exp(x),1<<(344-PREC)) for x in nodes]
    coeff=[Fraction(0)for _ in nodes]
    prodpoly=[1]
    for j,n in enumerate(nodes):
        for i,t in enumerate(prodpoly):coeff[i]+=values[0]*t
        values=[(v-u)/(nodes[i+j+1]-nodes[i])for i,(u,v)in enumerate(zip(values,values[1:]))]
        prodpoly=[b-n*a for a,b in zip(prodpoly+[0],[0]+prodpoly)]
    return tuple(map(round,coeff))
def eval_int(c,x):
    v=0
    for a in reversed(c):v=v*x+a
    return v
def prices(co):
    errors=[]
    for t in range(-2048,2049):
        v=eval_int(co,t)
        low=(floor_exp(t)>>(344-PREC))-v
        errors.append((low,low+int(t!=0)))
    e=max(max(-a,b) for a,b in errors)
    delta=[0]
    for j in range(1,17):
        delta.append(max(max(u-y,v-x) for (x,u),(y,v)in zip(errors,errors[j:])))
    need(0<e<Q//128 and all(0<h<=2*e for h in delta[1:]),'positive')
    return (e,*delta)
def convert(d):
    """Coefficient of H_u in x^i. The matrix is triangular with diagonal i!."""
    m=[[1]]
    for j in range(1,d+1):
        prev=m[-1]
        m.append([k*x+point(k)*y for k,(x,y) in enumerate(zip([0]+prev,prev+[0]))])
    return tuple(tuple(m[i][u]for i in range(u,d+1))for u in range(d+1))
@lru_cache(maxsize=3)
def widths(d):
    # Flatten by y exponent first, x second.
    def factor(i):return comb(128+i//2,i) if d==16 else 128**i
    return tuple(tuple(((factor(i)*factor(j)*n).bit_length()+8)//8 for j in range(d+1)for i in range(d+1-j)) for n in (2048,262144,262144,262144,262144))
@lru_cache(maxsize=3)
def used(d):
    return sum(map(sum,widths(d)))
def gen(d):
    c=poly(d)
    bb=bytearray((RAYS.index(ray(x,y)) if (x,y)in ALL else 255) for x in range(-16,17)for y in range(-16,17))
    for v in prices(c):bb.extend(enc(v,29,False))
    for i in range(d+1):
        for j in range(d+1-i):bb.extend(enc(c[i+j]*comb(i+j,j),30))
    if d==16:
        for row in convert(d):
            for v in row:bb.extend(enc(v,8))
    return pad(bb)
def triangular(d):return (d+1)*(d+2)//2
def size(d):return 1089+18*29+triangular(d)*(30+8*(d==16))
def fetch(buf,d,what,k=0):
    if what=='dir':
        x,y=k
        return buf[(x+16)*33+y+16]
    off=1089
    if what=='price':
        need(0<=k<=17,'edge')
        return dec(buf[off+k*29:off+k*29+29],False)
    off+=18*29
    if what=='transform':off+=30*triangular(d);w=8
    else:need(what=='coef','lookup');w=30
    rows=[]
    for i in range(d+1):
        end=off+w*(d+1-i)
        rows.append(tuple(slots(buf[off:end],[w]*(d+1-i))))
        off=end
    return rows
def certify(buf,d):
    from truth import _weight
    c=poly(d);price=[fetch(buf,d,'price',j)for j in range(18)]
    e=price[0]
    r=[]
    for t in range(-2048,2049):
        lo,hi=_weight(t,352)
        # Direct finite sum, checked with a different exponential method.
        v=sum(c[i]*t**i for i in range(d+1))<<128
        need(max(hi-v,v-lo)<=e<<128,'accuracy')
        r.append((lo-v,hi-v))
    for gap in range(1,17):
        u=max(max(u-y,v-x) for (x,u),(y,v)in zip(r,r[gap:]))
        need(u<=price[gap+1]<<128,'edge accuracy')
    need(all(RAYS[fetch(buf,d,'dir',p)]==ray(*p)for p in ALL),'direction lookup')
    if d==16:
        tri=fetch(buf,d,'transform')
        for k in range(-128,129):
            h=tuple(basis(k,d))
            need(all(k**j==sum(h[i]*tri[i][j-i]for i in range(j+1)) for j in range(d+1)),'basis')
    need(not any(buf[size(d):]),'padding')
    return dict(degree=d,rom=size(d),moments=used(d),scale=Q,error=e,relative_to_scale=e/Q,
                omega=price[1:],checked_logits=len(r),directions=len(ALL))
