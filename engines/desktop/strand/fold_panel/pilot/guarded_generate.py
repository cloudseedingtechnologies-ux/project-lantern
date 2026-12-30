"""Private Fold challenge. No receiver, external files or scoring labels."""
from bisect import bisect_right
from functools import lru_cache
from hashlib import shake_256
from math import comb
from struct import Struct

WIRE=Struct('<5h')
QUERIES=tuple(i for i in range(-16,17) if i)


class Draw:
    """Domain-separated byte stream. Small finite modulo biases are intentional."""
    def __init__(self,seed,label):
        self.h=shake_256(b'fold-challenge-v1\0'+seed+label.encode('ascii'))
        self.data=self.h.digest(1024)
        self.i=0

    def __call__(self,n):
        if self.i==len(self.data):
            self.data=self.h.digest(len(self.data)*2)
        t=self.i
        self.i+=4
        return int.from_bytes(self.data[t:t+4],'little')%n

    def shuffle(self,a):
        for j in range(len(a)-1,0,-1):
            target=self(j+1)
            a[j],a[target]=a[target],a[j]
        return a

    def sign(self):
        return 1-2*self(2)


def keys(r,n):
    return r.shuffle(list(range(-128,129)))[:n]


def convolve(m,u,n,start=2):
    # Product of (X^h-1) for a cyclic progression of exponents.
    p=[1]
    for j in range(n):
        h=1+(j*u+start)%m
        p=[x-y for x,y in zip([0]*h+p,p+[0]*h)]
    return p


def swizzle(r):
    perm=r.shuffle(list(range(4)))
    signs=[r.sign()for _ in perm]
    return lambda v:tuple(signs[i]*v[j] for i,j in enumerate(perm))


def random_rows(r,idx):
    support=keys(r,257 if idx<6 else 67+r(184))
    raw=[]
    for j in range(2048):
        k=support[j]if j<len(support)else support[r(len(support))]
        if idx%3==0:
            v=[r(257)-128 for _ in range(4)]
        elif idx%3==1:
            v=[r.sign()*(128-r(11)) for _ in range(4)]
        else:
            a,b,c=r(257)-128,r(257)-128,r(257)-128
            v=[a,b,c,128 if a*b<=k else -128]
        raw.append((k,*v))
    return raw


def skew(r,n):
    support=keys(r,n)
    freq=[1]*n
    mass=(2048-n)*(4+r(4))//8
    freq[0]+=mass
    for _ in range(2048-n-mass):
        freq[r(r(n)+1)]+=1
    out=[]
    fn=swizzle(r)
    for i,(k,h)in enumerate(zip(support,freq)):
        for j in range(h):
            a,b=r(257)-128,r.sign()*(1+r(128))
            c=(a if i%3==0 else -a)
            d=(-128 if j%2 else 128) if i%2==0 else k
            out.append((k,*fn((a,b,c,d))))
    return out


def echoes(r,kind):
    raw=[]
    rotate=swizzle(r)
    for j in range(1024):
        k=r(257)-128 if kind<2 else (r(71)-42)
        if j<2:k=-128+256*j
        a,b,c,d=[r(257)-128 for _ in range(4)]
        if kind==0:
            u=(a,b,c,d)
            v=(-a,-b,-c,-d)
        elif kind==1:
            u=(a,b,c,d)
            v=(-a,-b,-c,k)
        elif kind==2:
            u=(a,b,c,d)
            v=(-a,k,-c,-d)
        else:
            u=(k,-k,c,d)
            v=(k,-k,-c,-d)
        raw.extend([(k,*rotate(u)),(k,*rotate(v))])
    return raw


# Degree, start, increment dimensions are explicitly varied. All headroom
# constraints are checked on the generated counts before raw rows are issued.
FINE=((12,1,39,0,1),(12,1,38,0,2),(11,1,37,0,1),(11,10,37,2,2),
      (11,1,36,0,3),(11,6,36,0,2),(13,1,35,0,1),(14,1,35,0,3))


def rounding(r,spec):
    p=convolve(*spec[:4])
    d=spec[4]
    a=p+[0]*d
    b=[0]*d+p
    start=r(258-len(a))-128
    tick=[257+2*r(19)for _ in range(3)]
    pattern=swizzle(r)
    orient=r.sign()
    h=[4*max(1,(max(abs(x),abs(y))+215)//216)for x,y in zip(a,b)]
    assert sum(h)<=2048
    for _ in range((2048-sum(h))//4):
        h[r(len(h))]+=4
    raw=[]
    for j,(n,x,y)in enumerate(zip(h,a,b)):
        k=(start+j)*orient
        for i in range(n):
            u=max(-54,min(x,54))
            v=max(-54,min(y,54))
            x-=u
            y-=v
            base=[z//4+(i%4<z%4)for z in tick]
            raw.append((k,*pattern((base[0]+u,base[1]-v,u-v,base[2]))))
        assert x==y==0
    return raw


# The following are synthesis weights only. The verifier computes directed
# bounds at a different scale and independently certifies all physical rows.
@lru_cache(maxsize=16)
def weights(q):
    out=[]
    for k in range(-128,129):
        z=1<<640
        for j in range(192,0,-1):
            z=(1<<640)+z*q*k//(512*j)
        out.append(z)
    return tuple(out)


def mass(a,w):
    return sum(x*y for x,y in zip(a,w,strict=True))


def difference(step,n):
    p=[0]*257
    for j in range(n+1):
        v=comb(n,j)*(-1)**(n-j)
        p[j]-=v
        p[j+step]+=v
    return p


@lru_cache(maxsize=16)
def denominations(q,degree):
    w=weights(q)
    delta=difference(1,degree-1)
    gap=mass(delta,w)
    guard=gap//2048
    top=difference(1,degree)
    fine=mass(top,w)
    assert 0<2*guard<fine<gap-2*guard
    span=gap-2*guard+fine
    moves=[(fine,top)]
    for j in range(degree-1,0,-1):
        goal=mass(difference(1,j-1),w)
        values=[mass(difference(t,j),w)for t in range(1,257-j)]
        assert all(0<a<b for a,b in zip(values,values[1:]))
        while span<goal:
            step=bisect_right(values,span)
            assert step>0
            v=values[step-1]
            moves.append((v,difference(step,j)))
            span+=v
    gaps=[b-a for a,b in zip(w,w[1:])]
    while span<gaps[-1]:
        j=bisect_right(gaps,span)-1
        assert j>=0
        row=[0]*257
        row[j],row[j+1]=-1,1
        moves.append((gaps[j],row))
        span+=gaps[j]
    return delta,moves,guard


SIGNAL=((7,4,16),(18,1,22),(15,4,24),(11,10,24),(7,5,23),(13,1,29),
        (15,14,32),(15,14,33),(9,7,30),(9,8,31),(10,9,33),(10,9,34),(11,10,36))


def counts(r,q):
    w=weights(q)
    degree=6 if q in (2,12,13) else 7
    delta,steps,guard=denominations(q,degree)
    p=convolve(*SIGNAL[q-1])
    offset=(257-len(p))//2-(21 if q>=12 else 0)
    signal=[0]*offset+p+[0]*(257-len(p)-offset)
    N=mass(signal,w)<<126
    target=(9 if q%2 else 11)*N//10
    low=[max(1,(abs(x)+31)//32)for x in signal]
    for change in [delta]+[v for _,v in steps]:
        low=[a+max(0,-x)for a,x in zip(low,change)]
    # A fixed amount of randomized local padding changes the true denominators.
    # Keep every seed inside a prechecked bracket, including all 36 on one side.
    for _ in range(36):
        low[96+r(65)]+=1
    n=2048-sum(low)
    slack=target-mass(low,w)-guard
    assert n>0 and w[0]*n<slack<w[-1]*n
    k=bisect_right(w,slack//n)-1
    a,res=divmod(slack-w[k]*n,w[k+1]-w[k])
    low[k]+=n-a
    low[k+1]+=a
    for v,row in reversed(steps):
        if res>=v:
            res-=v
            low=[x+y for x,y in zip(low,row)]
    high=[x+y for x,y in zip(low,delta)]
    assert mass(low,w)+guard<=target<=mass(high,w)-guard
    assert sum(low)==sum(high)==2048 and min(low+high)>0
    vector=swizzle(r)((4,1+r(3),r(4),r(4)))
    orient=r.sign()
    shared=[]
    extra=[[],[]]
    for j,(x,m,n)in enumerate(zip(signal,low,high,strict=True)):
        key=orient*(j-128)
        for _ in range(min(m,n)):
            u=max(-32,min(x,32))
            shared.append((key,*(u*t for t in vector)))
            x-=u
        assert x==0
        for k,z in enumerate((m,n)):
            extra[k].extend([(key,0,0,0,0)]*(z-min(m,n)))
    return r.shuffle([shared+tail for tail in extra])


def designs(seed):
    for i in range(10):
        yield 'random',random_rows(Draw(seed,'random%d'%i),i)
    for n in (1,2,5,9,14,21,34,55,89,144,233,256):
        yield 'skew',skew(Draw(seed,'skew%d'%n),n)
    for i in range(4):
        base=echoes(Draw(seed,'permuted%d'%i),i)
        yield 'permuted',base
        yield 'permuted',list(base)
    for i,spec in enumerate(FINE):
        yield 'rounding',rounding(Draw(seed,'rounding%d'%i),spec)
    for q in range(1,14):
        for rows in counts(Draw(seed,'counts%d'%q),q):
            yield 'counts',rows


def cases(seed):
    if type(seed)is not bytes or len(seed)!=32:
        raise ValueError('exactly 32 seed bytes')
    seen=set()
    for i,(label,source) in enumerate(designs(seed)):
        rows=Draw(seed,'wire%d'%i).shuffle(list(source))
        assert len(rows)==2048 and all(len(row)==5 and max(map(abs,row))<=128 for row in rows)
        raw=b''.join(WIRE.pack(*row)for row in rows)
        if raw in seen:
            stable=sorted(rows)
            assert stable[0]!=stable[-1]
            data=b''.join(WIRE.pack(*row)for row in stable)
            for j in range(64):
                raw=data[10*j:]+data[:10*j]
                if raw not in seen:break
        assert raw not in seen
        seen.add(raw)
        order=Draw(seed,'queries%d'%i).shuffle(list(QUERIES))
        yield 'fold%02d'%i,label,raw,order
    assert len(seen)==64
