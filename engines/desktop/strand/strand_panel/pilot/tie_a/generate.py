"""Independent physical Strand panel, no scores or numerical-reader imports."""
from hashlib import shake_256
from struct import Struct

ROW=Struct('<5h')
DOMAIN=[i for i in range(-16,17) if i]


class Rng:
    def __init__(self,seed,label):
        self.f=shake_256(b'strand-v1\0'+seed+label.encode('ascii'))
        self.x=self.f.digest(256)
        self.n=0

    def __call__(self,m):
        if self.n==len(self.x):
            self.x=self.f.digest(2*len(self.x))
        self.n+=4
        return int.from_bytes(self.x[self.n-4:self.n],'big')*m>>32

    def mix(self,x):
        a=list(x)
        for j in range(len(a)-1,0,-1):
            k=self(j+1)
            a[j],a[k]=a[k],a[j]
        return a

    def sign(self):
        return 1 if self(2) else -1

    def axes(self,together=False):
        p=self.mix(range(4))
        signs=[self.sign() for _ in p]
        if together:signs[1]=signs[0]
        return lambda v:tuple(v[j]*signs[j] for j in p)


def parts(r,n,total):
    a=[1]*n
    for _ in range(total-n):
        a[r(n)]+=1
    return a


def packet(a):
    if len(a)!=2048 or any(len(row)!=5 or max(map(abs,row))>128 for row in a):
        raise ValueError('physical row contract')
    return b''.join(ROW.pack(*row)for row in a)


def coupling(r,n):
    # The ordered keys and the entire multiset of four-vectors agree.
    # Pair each vector with a reflected key in the second stream.
    mags=[128]+r.mix(range(1,128))[:n//2-1]
    rows=[]
    axes=r.axes()
    for k,repeat in zip(mags,parts(r,len(mags),1024),strict=True):
        for j in range(repeat):
            a=axes((k,(17*k+j)%257-128,r(257)-128,127 if j%23 else -128))
            b=axes((-k,(29*k+j)%257-128,r(257)-128,127 if j%17 else -128))
            rows.extend([(k,a,b),(-k,b,a)])
    pool=r.mix(rows)
    return [(k,*u) for k,u,v in pool],[(k,*v)for k,u,v in pool]


def redistributed(r,n):
    # Signed sums and counts remain exactly fixed despite a different multiset.
    a=[]
    b=[]
    for k,h in zip(r.mix(range(-128,129))[:n],parts(r,n,1024),strict=True):
        v=[0]*4 if n==257 else [r(129)-64,r(129)-64,r(129)-64,23]
        for j in range(h):
            noise=[r.sign()*(1+r(128-abs(t)))for t in v]
            a.extend([(k,*v)]*2)
            b.append((k,*(x+y for x,y in zip(v,noise))))
            b.append((k,*(x-y for x,y in zip(v,noise))))
    return a,r.mix(b)


def carry(r,n):
    # Exercise both signed endpoints and counts on either side of powers of two.
    if n==1:
        freq=[2048]
    elif n==2:
        freq=[2047,1]
    elif n==3:
        freq=[1024,1023,1]
    else:
        k=2048//n
        inc=4 if n in (32,64)else 1
        freq=[k,k+inc,k,k-inc]*(n//4)
    support=[-128,128,0]+r.mix([j for j in range(-127,128)if j])
    axes=r.mix(range(4))
    rflip=r.sign()
    out=[]
    for i,h in enumerate(freq):
        for j in range(h):
            if n in (1,32,64):
                third=127+(1 if n!=32 else -1)*(j%4==0)
            else:
                third=127-(j==h-1)
            v=(128*(-1)**(i+1),128*(-1)**i,third*rflip,128 if j%2 else -128)
            out.append((support[i],*(v[a]for a in axes)))
    return r.mix(out)


def pivot(r,n):
    # Start on an ordinary BF16 midpoint in one lane. Then edit a single zero-key value.
    support=[0]+r.mix([k for k in range(-128,129)if k])[:n-1]
    units=parts(r,n,448)
    units[0]+=64
    axes=r.axes()
    mean=257+2*r(106)
    common=[]
    for k,h in zip(support,units,strict=True):
        for j in range(4*h):
            a=mean//4+(j%4<mean%4)
            b=(j+31*k)%3-1
            c=0 if (j%5) else r(257)-128
            d=k if j%7 else -k
            common.append((k,a,b,c,d))
    t=r(4*units[0])
    order=r.mix(range(2048))
    out=[]
    for diff in (-1,1):
        rows=[]
        for j in order:
            k,a,b,c,d=common[j]
            rows.append((k,*axes((a+(diff if j==t else 0),b,c,d))))
        out.append(rows)
    return out


def polynomial(steps):
    z=[1]
    for h in steps:
        z=[a-b for a,b in zip([0]*h+z,z+[0]*h,strict=True)]
    return z


def put(p,t):
    return [0]*t+p+[0]*(257-t-len(p))


def offsets(r,a,b,g):
    p=polynomial([1]*a+[2]*b)
    axes=r.axes()
    radius=(len(p)-1+g+2)//2
    shift=r(2*(128-radius)+1)-(128-radius)
    reflect=r.sign()
    out=[]
    for gap in (g,g+2):
        start=(257-len(p)-gap)//2
        x,y=put(p,start),put(p,start+gap)
        base=[(u,v,u-v,u+v) for u,v in zip(x,y,strict=True)]
        count=[(max(map(abs,h))+127)//128 for h in base]
        count[128]+=2048-sum(count)
        if min(count)<0:raise ValueError('capacity')
        rows=[]
        for idx,(n,vector) in enumerate(zip(count,base,strict=True)):
            k=reflect*(idx-128+shift)
            residual=list(vector)
            for j in range(n):
                v=[max(-128,min(128,h)) for h in residual]
                residual=[u-v0 for u,v0 in zip(residual,v)]
                rows.append((k,*axes(v)))
            if any(residual):raise ValueError('residual')
        out.append(r.mix(rows))
    return out


def small_signs(r,idx,lengths,gap):
    # Three grouped finite differences. Put opposite signs on the two smallest lanes.
    p=polynomial([j for n in lengths for j in range(1,n+1)])
    origin=r(258-len(p)-gap)
    x,y=put(p,origin),put(p,origin+gap)
    count=[max(1,(max(abs(u),abs(v))+127)//128)for u,v in zip(x,y,strict=True)]
    if sum(count)>2048:raise ValueError('coefficient budget')
    for j in range(2048-sum(count)):
        count[r(257)]+=1
    reflect=r.sign()
    axes=r.axes(together=True)
    raw=[]
    for k,(a,b,h)in enumerate(zip(x,y,count,strict=True),-128):
        for _ in range(h):
            v=max(-128,min(128,a))
            w=max(-128,min(128,b))
            a-=v
            b-=w
            t=(128 if not raw else -128)if len(raw)<2 else r(257)-128
            raw.append((reflect*k,*axes((v,-w,17+idx*11,t))))
        if a or b:raise ValueError('incomplete')
    return r.mix(raw)


def groups(seed):
    for n in [256,128,60,12]:
        for rows in coupling(Rng(seed,'match%d'%n),n):
            yield 'coupling',rows
    for n in [257,221,99,21]:
        for rows in redistributed(Rng(seed,'split%d'%n),n):
            yield 'redistributed',rows
    for n in [1,2,3,4,8,16,32,64]:
        yield 'carry',carry(Rng(seed,'bits%d'%n),n)
    for n in [5,13,57,129]:
        for rows in pivot(Rng(seed,'pivot%d'%n),n):
            yield 'pivot',rows
    for i,(a,b,g)in enumerate([(11,2,103),(12,4,162),(12,7,10),(15,4,67)]):
        for rows in offsets(Rng(seed,'gap%d'%i),a,b,g):
            yield 'offset',rows
    for i,(a,b,c,g) in enumerate([(12,12,12,1),(11,12,13,8),(11,11,14,12),(10,13,13,16),
              (11,12,12,4),(10,12,13,2),(10,11,14,12),(9,13,14,8)]):
        yield 'tiny',small_signs(Rng(seed,'small%d'%i),i,(a,b,c),g)


def cases(seed):
    """Yield (name, family, raw, order) for one immutable 32-byte seed."""
    if type(seed)is not bytes or len(seed)!=32:
        raise ValueError('expected 32 bytes')
    seen=set()
    for j,(family,rows)in enumerate(groups(seed)):
        raw=packet(rows)
        if raw in seen:raise ValueError('duplicate bytes')
        seen.add(raw)
        order=Rng(seed,'addresses%d'%j).mix(DOMAIN)
        yield 'strand%02d'%j,family,raw,order
    if len(seen)!=48:raise ValueError('count')
