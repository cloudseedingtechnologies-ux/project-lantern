"""Fixed little-endian tables. No entry depends on a stream, family, or requested answer."""
from sources import a, meter, numeric, packed, need, digest
import math
from functools import lru_cache
from itertools import chain
BITS=344
BIG=1<<BITS
MAX=69649
TICKS=tuple(range(-16,0))+tuple(range(1,17))
CODES=tuple(sorted({q*k for q in TICKS for k in range(-128,129)}))
need(len(CODES)==1913,'code count')
def enc(x,n,sign=True):
    return x.to_bytes(n,'little',signed=sign)
def dec(b,sign=True):
    return int.from_bytes(b,'little',signed=sign)
def slots(buf,lengths,sign=True):
    at=0
    for n in lengths:
        yield dec(buf[at:at+n],sign);at+=n
    need(at==len(buf),'slot lengths')
def floor_exp(h,bits=BITS):
    # |x|<=4. Degree 160 Taylor with outward Horner. 55*4^161/161! < 2^-440.
    need(-2048<=h<=2048 and bits<=400,'grid')
    S=1<<440
    if h==0:return 1<<bits
    l=u=S
    for j in range(160,0,-1):
        x,y=(l,u) if h>=0 else (u,l)
        l=S+h*x//(512*j)
        u=S-((-h*y)//(512*j))
    d=440-bits
    need((l-1)>>d==(u+1)>>d,'unresolved floor')
    return (l-1)>>d
def common():
    need((55*4**161<<440)<math.factorial(161),'Taylor remainder')
    aa=[floor_exp(64*t) for t in range(-32,33)]
    bb=[floor_exp(t) for t in range(64)]
    return b''.join(enc(x,44,False) for x in aa+bb)
def common_read(buf,what,k):
    if what=='high':
        need(-32<=k<=32,'coarse')
        off=44*(k+32)
    else:
        need(what=='low' and 0<=k<64,'fine')
        off=44*(65+k)
    return dec(buf[off:off+44],False)
def echo_spec(m):
    return (13,)+(30,)*(m+1)+(23,23)
def norm_width(m):
    g=packed.grid(m)
    # Interval width of the j-th fixed forward difference of the table.
    den=math.factorial(m)*32**m*math.prod(128-k for k in g)
    return tuple(sum(math.comb(j,i)for i in range(j+1) if g[i]!=0)*(den//(math.factorial(j)*32**j)) for j in range(m+1))
PREFIX=129*44
INDEX=PREFIX
MID=INDEX+2*4097
ECHO=MID+17*1913
def echo_bytes(rom):
    index={v:i for i,v in enumerate(CODES)}
    ranks=b''.join(enc(index.get(t,65535),2,False)for t in range(-2048,2049))
    met=meter.Meter(1<<28,rom)
    vals=b''.join(enc(2*met.fetch(t)+(t!=0),17,False)for t in CODES)
    panels=bytearray()
    for m in (6,7):
        for q in TICKS:
            d,c,(l,h)=numeric.prep_B(met.fetch,q,packed.grid(m))
            need(tuple(u-v for v,u in c)==norm_width(m),'newton radii')
            row=(2*d,*(x+y for x,y in c),l+h,h-l)
            panels.extend(b''.join(enc(x,n)for x,n in zip(row,echo_spec(m),strict=True)))
    return ranks+vals+bytes(panels)
def getecho(buf,q,m):
    need(m in (6,7) and q in TICKS,'panel')
    lengths=echo_spec(m)
    d=sum(lengths)
    off=ECHO+(32*sum(echo_spec(6))if m==7 else 0)+d*TICKS.index(q)
    den,*c,l,h=slots(buf[off:off+d],lengths)
    return den,c,l,h
def pad(buf):
    need(len(buf)<=MAX,'table cap')
    return bytes(buf).ljust(MAX,b'\0')
def public(rom):
    return pad(common()+echo_bytes(rom))
def audit_table(rom,buf):
    from truth import _weight
    need(len(buf)==MAX and len(rom)==MAX,'table')
    e=0;maxerr=-1
    for t in range(-2048,2049):
        u=common_read(buf,'high',t>>6)
        v=common_read(buf,'low',t&63)
        h=(u*v)>>BITS
        l,r=_weight(t,384)
        need(h<<40<=l<=r<=(h+58)<<40,'split table')
        maxerr=max(maxerr, -((-(r-(h<<40)))//(1<<40)))
        orig=dec(rom[(t+2048)*17:(t+2049)*17],False)
        need(h>>(BITS-128)==orig==(h+58)>>(BITS-128),'Q128 repro')
        off=INDEX+(2048+t)*2;i=dec(buf[off:off+2],False)
        if t in CODES:
            e+=1
            need(i<1913 and dec(buf[MID+17*i:MID+17*(i+1)],False)==2*orig+(t!=0),'indexed width')
        else:need(i==65535,'rank')
    n=0
    for q in TICKS:
        met=meter.Meter(1<<23,rom)
        for m in (6,7):
            den,c,(l,u)=numeric.prep_B(met.fetch,q,packed.grid(m))
            d,cent,f,g=getecho(buf,q,m)
            need(d==2*den and f-g==2*l and f+g==2*u,'residual')
            need(c==[((w-x)//2,(w+x)//2)for w,x in zip(cent,norm_width(m),strict=True)],'coefficients')
            n+=1
    size=ECHO+32*sum(sum(echo_spec(m)) for m in (6,7))
    need(not any(buf[size:]),'padding')
    return dict(new_table=digest(buf),parent_table=digest(rom),bytes=MAX,used=size,grid=4097,ranked=e,
        preps=n,high_width_upper_max=maxerr)
if __name__=='__main__':
    rom=meter.table()
    print(audit_table(rom,public(rom)))
