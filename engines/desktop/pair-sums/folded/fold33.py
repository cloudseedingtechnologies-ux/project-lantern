"""Lossless physical-pair comparator for Desktop's synthetic mixed study.

No labels, archived producer imports, external services, NumPy or code generation.
"""
import bisect,hashlib,math,struct,sys
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'study'))
import direct as d
need=d.need
MAGIC=b'LF33'
HEADER=struct.Struct('<4sHH')
COUNT=math.comb(126,4)
CODES=33**64
BASIS=tuple(tuple(math.comb(i,k) for i in range(126)) for k in range(1,5))
need(CODES.bit_length()==323 and (COUNT*4913*1024*512-1).bit_length()==55,'packet dimensions')


def verify_rows(rs):
    need(type(rs) in (tuple,list) and 1<=len(rs)<=512,'physical length')
    for row in rs:
        need(type(row) is tuple and len(row)==4,'row')
        a,b,v,m=row
        need(type(m) is int and 1<=m<=1024 and
             all(type(x) is tuple for x in (a,b,v)) and (len(a),len(b),len(v))==(3,61,64)
             and all(type(t) is int for t in a+b+v) and max(map(abs,a))<=8 and
             sum(map(abs,b))<=4 and max(map(abs,v))<=16,'bounded integer rows')
    need(sum(r[3] for r in rs)<=1024,'mass budget')


def key_id(a,b,m,ordinal):
    # Four signed coordinate symbols including zero padding, sorted with repetitions.
    tokens=[]
    for i,v in enumerate(b):
        if v:tokens.extend([1+2*i+int(v<0)]*abs(v))
    t=[0]*(4-len(tokens))+tokens
    rank=sum(tab[x+i] for i,(x,tab) in enumerate(zip(t,BASIS,strict=True)))
    x,y,z=a
    return ((((ordinal*1024+m-1)*17+x+8)*17+y+8)*17+z+8)*COUNT+rank


def decode_key(x):
    k,rank=divmod(x,COUNT)
    k,z=divmod(k,17);k,y=divmod(k,17);k,x=divmod(k,17)
    ordinal,m=divmod(k,1024)
    b=[0]*61
    bound=126
    for i in (3,2,1,0):
        tab=BASIS[i]
        x0=bisect.bisect_right(tab,rank,0,bound)-1
        need(i<=x0<bound,'combination')
        rank-=tab[x0]
        bound=x0
        token=x0-i
        if token:
            j=(token-1)//2
            sign=1 if token&1 else -1
            need(b[j]*sign>=0,'noncanonical key cancellation')
            b[j]+=sign
    need(rank==0,'rank')
    return (x-8,y-8,z-8),tuple(b),m+1,ordinal


def encode_value(v):
    x=0
    for a in reversed(v):x=x*33+(a+16)
    return x.to_bytes(41,'little')


def decode_value(b):
    x=int.from_bytes(b,'little')
    need(len(b)==41 and x<CODES,'base-33 payload')
    v=[]
    for _ in range(64):
        x,r=divmod(x,33)
        v.append(r-16)
    return tuple(v)


def partition(rows):
    order=sorted(range(len(rows)),key=lambda i:(rows[i][2],rows[i][0],rows[i][1],rows[i][3]))
    canon=[rows[i] for i in order]
    used=set();front=[];codes=[]
    for i,j in d.canonical_pairs(canon):
        code=d.delta_byte(canon[i][2],canon[j][2])
        if code is None:continue
        need(canon[i][3]==canon[j][3] and i!=j and i not in used and j not in used,'pair partition')
        used.update((i,j));front.extend((order[i],order[j]));codes.append(code)
    if not codes:return range(len(rows)),b''
    return front+[row for i,row in enumerate(order) if i not in used],bytes(codes)


def possible(rows):
    # At most one altered coordinate means at least one disjoint six-coordinate
    # window cancels exactly. False positives just trigger canonical matching.
    a=set();b=set()
    for _,_,v,m in rows:
        x,y,z,i,j,k,l,r,t,u,w,h=v[:12]
        if (m,-x,-y,-z,-i,-j,-k) in a or (m,-l,-r,-t,-u,-w,-h) in b:return True
        a.add((m,x,y,z,i,j,k));b.add((m,l,r,t,u,w,h))
    return False


def encode(rows,fold=True,screen=False):
    verify_rows(rows)
    n=len(rows)
    use=fold and (not screen or possible(rows))
    ids,codes=partition(rows) if use else (range(n),b'')
    p=len(codes)
    data=bytearray(HEADER.pack(MAGIC,n,p))
    vals=bytearray()
    for j,i in enumerate(ids):
        a,b,v,m=rows[i]
        data+=key_id(a,b,m,i if p else 0).to_bytes(7 if p else 6,'little')
        if j>=2*p or not j%2:vals+=encode_value(v)
    data+=codes;data+=vals
    return bytes(data),hashlib.sha256(data).digest()


def decode(blob,pin,*,restore=False):
    need(type(blob) is bytes and type(pin) is bytes and len(blob)>=8 and
         hashlib.sha256(blob).digest()==pin,'digest')
    magic,n,p=HEADER.unpack_from(blob)
    width=7 if p else 6
    need(magic==MAGIC and 1<=n<=512 and 0<=2*p<=n and
         len(blob)==8+width*n+p+41*(n-p),'header')
    keys=[];idx=[];mm=[]
    for i in range(n):
        k=8+i*width
        a,b,m,j=decode_key(int.from_bytes(blob[k:k+width],'little'))
        need(j<n and (p>0 or j==0),'ordinal')
        keys.append((a,b));idx.append(j if p else i);mm.append(m)
    need(sum(mm)<=1024 and len(set(idx))==n,'index or mass')
    k=8+width*n
    codes=blob[k:k+p]
    k+=p
    vals=[]
    rev=[None]*n if restore else None
    for i in range(n-p):
        v=decode_value(blob[k:k+41]);k+=41
        r=2*i if i<p else p+i
        vals.append(v)
        if restore:rev[idx[r]]=(*keys[r],v,mm[r])
        if i<p:
            c=codes[i]
            need(mm[r]==mm[r+1] and c<=128,'pair mass or correction')
            # Negating a row stays in the alphabet. Only the changed entry needs checking.
            j=(c-1)%64
            sign=1 if c<=64 else -1
            if c:need(-16<=sign-v[j]<=16,'inferred value outside alphabet')
            if restore:
                other=[-a for a in v]
                if c:other[j]+=sign
                rev[idx[r+1]]=(*keys[r+1],tuple(other),mm[r+1])
    if restore:return rev
    return keys,mm,codes,vals


class Tables:
    """Shared lookup expansion. Input polynomial coefficients have a pinned file hash."""
    def __init__(self,poly):
        self.grid=[d.expgrid(i) for i in range(-768,769)]
        self.tang=[d.tangent(i) for i in range(-64,65)]
        self.core={};self.aux={}
        bound=max(self.grid)
        axis_bound=4*(64<<15)+8*max(map(abs,self.tang))
        for t in (1,2):
            a=range(-32*t,32*t+1)
            core=self.core[t]=[d.scalar_poly(poly[t,6],x)<<23 for x in a]
            aux=self.aux[t]=[d.scalar_poly(poly[t,4],x)<<10 for x in a]
            bound=max(bound,max(abs(x)+abs(y)*axis_bound for x,y in zip(core,aux)))
        need(min(self.grid)>0 and bound.bit_length()<=90,'lookup bound')
        self.bound=bound


class Query:
    """The only retained per-value data are packed representatives and small corrections."""
    def __init__(self,blob,pin,tables):
        keys,self.m,codes,values=decode(blob,pin)
        self.n=sum(self.m)
        self.geo=SimpleNamespace(L=(128*self.n)**2)
        self.p=len(codes)
        self.tab=tables
        self.lane=(16*self.n*tables.bound).bit_length()+1
        need(self.lane<=105,'signed lane')
        self.limit=1<<(self.lane-1)
        self.A=[];self.B=[]
        for a,b in keys:
            self.A.append(a)
            self.B.append(tuple((j,t,j+(61 if t<0 else 0),abs(t)*(1+(abs(t)==4))) for j,t in enumerate(b) if t))
        self.reps=[];self.singles=[];self.fix=[]
        for i,v in enumerate(values):
            if i<self.p:
                self.reps.append(d.pack(v,self.lane)*self.m[2*i])
                c=codes[i]
                if c:self.fix.append((2*i+1,(c-1)%64,self.m[2*i]*(1 if c<=64 else -1)))
            else:self.singles.append(d.pack(v,self.lane)*self.m[self.p+i])
        self.U=self._weighted([1]*len(self.m))

    def _weighted(self,w):
        # Internal only. run() establishes 16*sum(m*abs(w)) < self.limit first.
        need(len(w)==len(self.m),'weight lengths')
        value=sum(a*b for a,b in zip(w[2*self.p:],self.singles,strict=True))
        if self.p:
            value+=sum((a-b)*z for a,b,z in zip(w[:2*self.p:2],w[1:2*self.p:2],self.reps,strict=True))
        out=d.unpack(value,64,self.lane)
        for pos,j,m in self.fix:out[j]+=m*w[pos]
        return out

    def run(self,qs):
        prior=None
        for key,u,direction in qs:
            t,g=key[-2:]
            need(len(u)==3 and len(direction)==61 and all(type(i) is int for i in (*u,*direction,t,g))
                 and t in (1,2) and sum(map(abs,u))<=4*t and max(map(abs,direction))<=4 and
                 g in (0,1,2,4,8,16),'question')
            signature=t,tuple(u),tuple(direction)
            if prior!=signature:
                x,y,z=u
                major=[a*x+b*y+c*z for a,b,c in self.A]
                minor=[sum(direction[j]*v for j,v,_,_ in row) for row in self.B]
                tc=self.tab.core[t];ta=self.tab.aux[t]
                core=[tc[a+32*t] for a in major];aux=[ta[a+32*t] for a in major]
                prior=signature
            grid=self.tab.grid
            P=[grid[768+8*x+g*y] for x,y in zip(major,minor)]
            D=sum(t*m for t,m in zip(P,self.m));need(D>self.n*d.E and 16*D<self.limit,'weight lanes')
            num=self._weighted(P)
            if g:
                tang=self.tab.tang
                angle=[tang[64+g*w] for w in direction]+[tang[64-g*w] for w in direction]
                q=[x+y*((g*z<<15)+sum(angle[j]*v for _,_,j,v in row))
                   for x,y,z,row in zip(core,aux,minor,self.B)]
            else:q=core
            mass=sum(t*m for t,m in zip(q,self.m))
            # Positive and negative terms remain bounded separately.
            need(mass>0 and 16*sum(abs(a)*m for a,m in zip(q,self.m))<self.limit,'base lanes')
            orig=tuple(d.cast(v,16*mass) for v in self._weighted(q))
            f=d.Bundle([self.n*v for v in num],0)
            x=SimpleNamespace(D=D)
            old=d.ball(self,x,f,orig);original=d.payload(orig)
            ans=original if old=='PASS' else None
            if old=='MISS':
                trial=tuple(d.cast(v,16*D) for v in num)
                if d.quality(self,x,f,trial,200):ans=d.payload(trial)
            yield dict(key=key,old_hex=original,original=old,hex=ans)


def graph_size(st,exclude):
    """Approximate retained Python graph. Shared tables and globals excluded."""
    seen=set()
    def size(x):
        if id(x) in seen or id(x) in exclude:return 0
        seen.add(id(x))
        n=sys.getsizeof(x)
        if isinstance(x,dict):return n+sum(size(k)+size(v) for k,v in x.items())
        if isinstance(x,(list,tuple)):return n+sum(map(size,x))
        if hasattr(x,'__dict__'):return n+size(vars(x))
        return n
    return size(st)
