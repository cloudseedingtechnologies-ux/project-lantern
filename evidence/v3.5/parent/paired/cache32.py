"""Authenticated working cache. Trusted local producer, authenticated receiver with separate expected roots."""
import struct,hashlib
import word60 as slot
Q=tuple(range(-16,0))+tuple(range(1,17))
SIZES=(1,2,4,8,16,32)
def need(test,why):
    if not test:raise ValueError(why)
def H(x):return hashlib.sha256(x).digest()
def code(w):return 49151-w if w&32768 else 16384+w
def word(y):return 49151-y if y<16384 else y-16384
def small(v):return max(x&32767 for x in v)<=10
class Bits:
    def __init__(self,b=b''):
        self.v=int.from_bytes(b,'little')
        self.pos=0;self.limit=8*len(b)
    def add(self,x,n):
        need(0<=x<1<<n,'bit range')
        self.v|=x<<self.pos
        self.pos+=n
    def take(self,n):
        self.pos+=n
        need(self.pos<=self.limit,'short')
        return self.v>>(self.pos-n)&((1<<n)-1)
    def finish(self):need(self.limit-self.pos<8 and not(self.v>>self.pos),'padding')
    def data(self):return self.v.to_bytes((self.pos+7)//8,'little')
def encode(records):
    # Record count is implied by the occupancy mask, independent of the data.
    n=len(records)
    need(1<=n<=32,'record count')
    raw=Bits();raw.add(0,1)
    for v,w in records:raw.add(slot._slot(v,w),60)
    if n==1 or any(v=='HOLD'for v,w in records):return raw.data(),1
    def delta(a,b):
        d=a-b
        return d*2 if d>=0 else -2*d-1
    P=Bits();P.add(1,1)
    for i in range(4):
        y=[code(a[i])for v,a in records];P.add(y[0],15)
        ds=[delta(a,b)for a,b in zip(y[1:],y)]
        k=min(15,max(ds).bit_length())
        P.add(k,4)
        if k:
            for j in (y[1:] if k==15 else ds):P.add(j,k)
    for v,a in records:
        if small(a):P.add(int(v=='IMPOSSIBLE'),1)
    if (P.pos+7)//8<(raw.pos+7)//8:return P.data(),2
    return raw.data(),2
def decode(buf,n):
    if not n:
        need(not buf,'empty')
        return []
    need(0<n<=32,'n')
    b=Bits(buf)
    if b.take(1)==0:r=[slot._read(b.take(60))for _ in range(n)]
    else:
        cols=[]
        for _ in range(4):
            y=[b.take(15)];k=b.take(4)
            for j in range(n-1):
                v=b.take(k)
                z=v if k==15 else y[-1]+(-1-(v>>1)if v%2 else v>>1)
                need(0<=z<32768,'domain')
                y.append(z)
            cols.append(list(map(word,y)))
        r=[]
        for a in zip(*cols):
            v='IMPOSSIBLE' if small(a)and b.take(1)else'YES'
            slot._slot(v,a)
            r.append((v,a))
    b.finish()
    return r

class Cache:
    # Mutable state is the current buffer plus its separately held expected digest.
    # Offsets are absolute. No eviction. In-place ledger changes are modelled by
    # replacing the entire small cache on every successful insertion.
    def __init__(self,rawid,b,policy,method):
        need(b in SIZES and policy in ('lazy','fill'),'schema')
        self.b=b;self.prefetch=policy=='fill'
        self.tag=struct.pack('<4sBBBB32s',b'E32C',1,b,int(self.prefetch),('Branch102','EagerReuse','Strand').index(method),rawid)
        self.base=44+3*(32//b)
        self.image=self.tag+bytes(self.base-40)
        self.root=H(self.image)
    def validate(self):
        a=self.image
        need(len(a)>=self.base and a[:40]==self.tag and H(a)==self.root,'binding')
        return int.from_bytes(a[40:44],'little')
    def step(self,q,compute):
        mask=self.validate()
        b=self.b;idx=Q.index(q);j=idx//b
        low=b*j
        m=((1<<b)-1)<<low;prior=mask&m
        saved=self.image
        entry=44+3*j
        off,length=struct.unpack_from('<HB',saved,entry)
        need((prior==0 and length==off==0)or(prior!=0 and self.base<=off and 0<length<=241 and off+length<=len(saved)),'directory')
        items=decode(saved[off:off+length],prior.bit_count())
        oldn=len(items);count=0;trial=0;write=0;after=0
        if mask>>idx&1:
            ret=items[(prior&((1<<idx)-1)).bit_count()]
        else:
            todo=((m if self.prefetch else 1<<idx)&~prior)
            new=prior|todo
            out=[];t=iter(items)
            for i in range(low,low+b):
                if new>>i&1:
                    if todo>>i&1:
                        v=compute(Q[i]);count+=1
                    else:v=next(t)
                    out.append(v)
                    if i==idx:ret=v
            payload,trial=encode(out)
            write=len(payload);after=len(out)
            need(decode(payload,after)==out,'reopen')
            mask|=todo
            hdr=bytearray(saved[:self.base])
            struct.pack_into('<I',hdr,40,mask)
            # insertion point for initially empty blocks uses canonical order
            cursor=self.base
            for k in range(32//b):
                z=44+3*k
                amt=write if k==j else hdr[z+2]
                if j==k:
                    need(not length or cursor==off,'alias')
                    at=cursor
                if amt:struct.pack_into('<HB',hdr,z,cursor,amt)
                cursor+=amt
            a=bytes(hdr)+saved[self.base:at]+payload+saved[at+length:]
            need(len(a)==cursor and len(a)+32<=512,'capacity')
            self.image=a;self.root=H(a)
        stats=(int(count>0),count,mask.bit_count(),len(saved)+32,len(self.image)+32,length,write,oldn,after,trial)
        return ret,stats
    def all(self):
        mask=self.validate()
        p=self.base;r={}
        for j in range(32//self.b):
            off,n=struct.unpack_from('<HB',self.image,44+3*j)
            ix=[i for i in range(j*self.b,(j+1)*self.b) if mask>>i&1]
            need((off,n)==(0,0)if not ix else off==p and n>0,'offset')
            r.update(zip(map(Q.__getitem__,ix),decode(self.image[p:p+n],len(ix)),strict=True));p+=n
        need(p==len(self.image),'excess')
        return r
