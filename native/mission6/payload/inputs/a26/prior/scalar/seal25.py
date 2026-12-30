"""Offline complete scalar seal checker. Only standard library. Success returns the
validated immutable input bytes. Choose exact method, degree, rows and tree."""
from math import comb,prod
from itertools import accumulate
from functools import lru_cache
from struct import Struct
from hashlib import sha256
ROW=Struct('<5h')
MODES=('A13','always-shift','never-shift','selective-shift','coarse','support','weighted','centered')
def require(v,msg):
    if not v:raise ValueError(msg)
def decode(raw):
    require(type(raw)is bytes and len(raw)==20480,'physical input')
    rows=list(ROW.iter_unpack(raw))
    require(all(-128<=x<=128 for row in rows for x in row),'row domain')
    return rows
@lru_cache(maxsize=514)
def basis(k,m):
    return tuple(prod(k+16*m-32*j for j in range(n))for n in range(m+2))
def shard(v):
    b=bytearray()
    for n,*values in v:
        b.extend(n.to_bytes(2,'little'))
        for x in values:b.extend((x&0xffffff).to_bytes(3,'little'))
    return bytes(b).ljust(512,b'\0')
def upper(col,m,idx):
    width=256>>(idx.bit_length()-1)
    lo=idx*width-256;hi=min(257,lo+width+(lo+width==256))
    terms=[(basis(j-128,m),col[j])for j in range(lo,hi)if col[j][0]]
    vals=[sum(f[r]*v[j] for f,v in terms)for r in range(m+1)for j in range(5)]
    for s in (1,-1):
        for j in range(5):vals.append(sum(max(0,s*f[-1]*v[j])for f,v in terms))
    return b''.join(x.to_bytes(8 if i<25 else 12,'little',signed=True) for i,x in enumerate(vals)).ljust(512,b'\0')
def quotient(col):
    # Divide from highest to lowest via suffix sums; reconstruct using binomial convolution.
    raw=list(col);cand=[];p=0;c=raw
    while True:
        norm=sum(map(abs,c))
        if norm>2**30:break
        cand.append((norm*31**(13-p),p,c))
        if sum(c)!=0 or p==13:break
        c=[-x for x in accumulate(c[:0:-1])][::-1];p+=1
    _,p,b=min(cand)
    for j,val in enumerate(raw):
        require(sum((-1)**i*comb(p,i)*b[j-i] for i in range(max(0,j+1-len(b)),min(j,p)+1))==val,'factor')
    return p,b
def expected_field(c,mode):
    width=97 if mode=='A13' else 100
    if not any(c):return bytes([255])+bytes(width-1)
    p,b=quotient(c)
    a=(sum(map(abs,b))-1).bit_length()
    t=[(j-128,u)for j,u in enumerate(b)if u]
    lo=t[0][0];hi=t[-1][0];mid=(lo+hi)//2
    h=mid if mode=='always-shift' or mode not in ('A13','never-shift')and max(-lo,hi)>64 and hi-mid<=64 else 0
    def mass(x):return sum(abs(w)*abs(k-x)**19 for k,w in t)
    if mode=='centered' and hi-lo>128:
        # Integer convex minimum, left endpoint on ties. Bisection uses alternative slope search.
        L=max(lo,hi-128);U=min(hi,lo+128)
        while L<U:
            m=(L+U)//2
            if mass(m+1)>=mass(m):U=m
            else:L=m+1
        h=L
    radius=max(1,h-lo,hi-h)
    require(radius<=128,'support')
    if mode=='coarse':v=1<<(radius-1).bit_length()
    elif mode=='support':v=radius
    elif mode in ('weighted','centered'):
        size=mass(h)
        v=next(i for i in range(1,radius+1) if (i**19<<a)>=size)
    else:v=(radius-1).bit_length()
    out=bytearray([p,a])
    for r in range(19):
        n=sum(w*(k-h)**r for k,w in t)<<38
        den=1<<(7*r+a)
        u,rem=divmod(n,den)
        out.extend((u+int(rem*2>=den)).to_bytes(5,'little',signed=True))
    if width==100:out+=h.to_bytes(2,'little',signed=True)+bytes([v])
    return bytes(out)
def prepare(raw,m):
    require(type(m)is int and m in (6,7),'degree')
    rows=decode(raw)
    halves=[[[0]*5 for _ in range(257)]for _ in range(2)]
    for i,(k,*vs)in enumerate(rows):
        r=halves[i>>10][128+k]
        for j,w in enumerate([1]+vs):r[j]+=w
    merged=[[x+y for x,y in zip(a,b)]for a,b in zip(*halves)]
    buf=bytearray()
    for i in range(2,8):buf.extend(upper(merged,m,i))
    for sources in ((merged,),halves):
        for j in range(8):
            for stats in sources:buf.extend(shard(stats[32*j:32*(j+1)+(j==7)]))
    def expected(mode):
        require(mode in MODES,'unknown reader')
        return b''.join(expected_field(c,mode)for c in zip(*merged)).ljust(512,b'\0')+bytes(buf)
    return expected
def bind(tree,expected):
    require(type(tree)is bytes and len(tree)==31*512,'tree')
    if tree!=expected:
        j=next(i for i,(x,y)in enumerate(zip(tree,expected))if x!=y)
        raise ValueError('seal mismatch in slot '+str(1+j//512))
    return tree
def validate(raw,m,tree,mode):
    return bind(tree,prepare(raw,m)(mode))
def identity(raw,m,tree,mode):
    validate(raw,m,tree,mode)
    return sha256(b'LanternScale25\0'+mode.encode()+b'\0'+bytes([m])+raw+tree).hexdigest()
