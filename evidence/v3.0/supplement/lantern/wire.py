"""Version 1 of the EE3 scalar *decision* record. All packed integers little endian."""
from pathlib import Path
from hashlib import sha256
import runpy,struct,zlib
W=runpy.run_path(str(Path(__file__).resolve().parents[1]/'audit/word60.py'))
Q=tuple(range(-16,0))+tuple(range(1,17))
def need(v,why):
    if not v:raise ValueError(why)
def as_id(w):
    # Ascending integer code with -0 immediately before +0
    return 0xbfff-w if w&32768 else 0x4000+w
def word(u):
    return 0xbfff-u if u<16384 else u-16384

def dense(rows):
    W['pack'](rows)
    masks=sum({'YES':1,'IMPOSSIBLE':2,'HOLD':0}[v]<<(2*i)for i,(v,a) in enumerate(rows))
    return masks.to_bytes(8,'little')+b''.join(struct.pack('<4H',*(a or (0,0,0,0)))for v,a in rows)
def unbase(block):
    need(len(block)==264,'base size')
    mask=int.from_bytes(block[:8],'little')
    rows=[]
    for i,a in enumerate(struct.iter_unpack('<4H',block[8:])):
        tag=(mask>>(i*2))&3
        need(tag<3 and (tag or not any(a)),'base tag')
        rows.append((('HOLD','YES','IMPOSSIBLE')[tag],a if tag else None))
    W['pack'](rows)
    return rows
class Bits:
    def __init__(self,x=b''):
        self.n=0
        self.x=int.from_bytes(x,'little')
        self.limit=len(x)*8
    def put(self,x,n):
        need(0<=x<1<<n,'code')
        self.x|=x<<self.n
        self.n+=n
    def read(self,n):
        self.n+=n
        need(self.n<=self.limit,'short code')
        return (self.x>>(self.n-n))&((1<<n)-1)
    def bytes(self):return self.x.to_bytes((self.n+7)//8,'little')
def predictor(a,i,p):
    return a[i-1] if i<2 or not p else 2*a[i-1]-a[i-2]
def lane(a):
    # Exact bit counts. Each escape stores an absolute 15-bit word after 7 ones.
    opts=[(15*32,30,[])]
    if len(set(a))==1:opts.append((15,31,[]))
    for p in (0,1):
        d=[a[i]-predictor(a,i,p)for i in range(1,32)]
        zz=[2*x if x>=0 else -2*x-1 for x in d]
        for k in range(15):
            size=15+sum(22 if u>=7<<k else (u>>k)+1+k for u in zz)
            opts.append((size,15*p+k,zz))
    size,mode,zz=min(opts,key=lambda x:x[:2])
    B=Bits()
    B.put(mode,5)
    B.put(a[0],15)
    if mode==30:
        for x in a[1:]:B.put(x,15)
    elif mode!=31:
        k=mode%15
        for u,x in zip(zz,a[1:]):
            if u>=7<<k:
                B.put(127,7)
                B.put(x,15)
            else:
                B.put((1<<(u>>k))-1,(u>>k)+1)
                B.put(u&((1<<k)-1),k)
    need(B.n==size+5,'lane cost')
    return B
def unlane(B):
    mode=B.read(5)
    a=[B.read(15)]
    if mode==31:return a*32
    p,k=divmod(mode,15)
    for i in range(1,32):
        if mode==30:y=B.read(15)
        else:
            m=0
            while m<7 and B.read(1):m+=1
            if m==7:y=B.read(15)
            else:
                z=(m<<k)+B.read(k)
                y=predictor(a,i,p)+(z//2 if not z%2 else -1-z//2)
        need(0<=y<32768,'delta')
        a.append(y)
    return a
def small(words):return max(t&32767 for t in words)<=10
def predict(rows):
    W['pack'](rows)
    need(all(w is not None for v,w in rows),'use fixed for HOLD')
    B=Bits()
    for j in range(4):
        L=lane([as_id(x[j])for v,x in rows])
        B.put(L.x,L.n)
    for v,a in rows:
        if small(a):B.put(int(v=='IMPOSSIBLE'),1)
        else:need(v=='YES','large nearest')
    return B.bytes()
def unpred(buf):
    B=Bits(buf)
    r=[]
    for u in zip(*(unlane(B) for i in range(4))):
        a=tuple(map(word,u))
        r.append(('IMPOSSIBLE' if small(a) and B.read(1) else 'YES',a))
    need(B.limit-B.n<8 and B.x>>B.n==0,'padding')
    W['pack'](r)
    return r
def frame(mode,data,uid):
    msg=struct.pack('<4sBBH32s',b'EE3L',1,mode,len(data),bytes.fromhex(uid))+data
    return msg+sha256(msg).digest()
def encode(rows,uid):
    fixed=W['pack'](rows)
    if any(v=='HOLD' for v,a in rows):return frame(2,fixed,uid)
    p=predict(rows)
    return frame(3,p,uid) if len(p)<len(fixed) else frame(2,fixed,uid)
def candidates(rows,uid):
    d=dense(rows)
    f=W['pack'](rows)
    return {'dense':frame(0,d,uid),'dense_zlib9':frame(1,zlib.compress(d,9),uid),
            'fixed60':frame(2,f,uid),'fixed60_zlib9':frame(4,zlib.compress(f,9),uid),'adaptive':encode(rows,uid)}
def read(buf,expected_uid):
    need(type(buf)is bytes and len(buf)>=72,'frame')
    magic,version,method,n,raw=struct.unpack('<4sBBH32s',buf[:40])
    need((magic,version,raw.hex())==(b'EE3L',1,expected_uid),'context')
    need(len(buf)==72+n and sha256(buf[:-32]).digest()==buf[-32:],'integrity')
    d=buf[40:-32]
    if method in (1,4):
        z=zlib.decompressobj()
        d=z.decompress(d,265)
        need(z.eof and not z.unused_data and not z.unconsumed_tail,'zlib')
    if method in (0,1):return unbase(d)
    if method in (2,4):return W['unpack'](d)
    need(method==3 and n<240,'mode')
    return unpred(d)
def admit(buf,uid,verified):
    # 'verified' must come from a separate numerical replay or trusted seal.
    got=read(buf,uid)
    need(got==verified,'wrong decision or word')
    return got
def answer(rows,q):
    need(type(q)is int and q in Q,'unknown query')
    v,w=rows[Q.index(q)]
    return v,w if v=='YES' else None
