import struct,hashlib
import core as E
from core import need,C,Q,W
class Flat:
    def __init__(self,u,b,p,m):
        need(b==1 and p=='flat','schema')
        self.tag=struct.pack('<4sBBBB32s',b'E32F',1,0,0,E.methods.index(m),u)
        self.image=self.tag+bytes(4)
        self.root=hashlib.sha256(self.image).digest()
    def step(self,q,compute):
        v=self.image
        need(v[:40]==self.tag and hashlib.sha256(v).digest()==self.root,'hash')
        mask=int.from_bytes(v[40:44],'little')
        need(len(v)==44+(60*mask.bit_count()+7)//8,'length')
        i=Q.index(q);j=1<<i
        pos=(mask&(j-1)).bit_count()*60
        def read(a):
            k=44+(pos>>3)
            return W._read((int.from_bytes(a[k:k+8],'little')>>(pos&7))&W.MASK)
        if mask&j:return read(v),()
        out=compute(q)
        z=W._slot(*out)
        n=int.from_bytes(v[44:],'little')
        shift=((n>>pos)<<60)|z
        bits=(shift<<pos)|(n&((1<<pos)-1))
        new=self.tag+struct.pack('<I',mask|j)+bits.to_bytes((60*(mask.bit_count()+1)+7)//8,'little')
        need(read(new)==out,'flat reopen')
        self.image=new;self.root=hashlib.sha256(new).digest()
        return out,()
def export(f,b,m,u):
    n=int.from_bytes(f.image[40:44],'little').bit_count()
    need(n>0,'empty')
    mask=int.from_bytes(f.image[40:44],'little')
    need(f.tag==struct.pack('<4sBBBB32s',b'E32F',1,0,0,E.methods.index(m),u) and f.tag==f.image[:40] and C.H(f.image)==f.root and len(f.image)==44+(n*60+7)//8,'input')
    bits=int.from_bytes(f.image[44:],'little')
    need(bits>>(60*n)==0,'pad')
    a=C.Cache(u,b,'lazy',m)
    out=bytearray(a.image)
    struct.pack_into('<I',out,40,mask)
    d={};trials=0
    for off in range(0,32,b):
        rows=[]
        for i in range(off,off+b):
            if mask>>i&1:
                r=W._read(bits&W.MASK);bits>>=60
                rows.append(r);d[Q[i]]=r
        if rows:
            body,k=C.encode(rows);trials+=k
            struct.pack_into('<HB',out,44+3*(off//b),len(out),len(body))
            out+=body
    a.image=bytes(out);a.root=C.H(a.image)
    need(a.all()==d and len(out)+32<=512,'output')
    return a,trials
def decode(f):
    mask=int.from_bytes(f.image[40:44],'little')
    need(C.H(f.image)==f.root and f.image[:40]==f.tag and len(f.image)==44+(mask.bit_count()*60+7)//8,'flat')
    bits=int.from_bytes(f.image[44:],'little')
    d={}
    for j,q in enumerate(Q):
        if mask>>j&1:
            d[q]=W._read(bits&W.MASK);bits>>=60
    need(not bits,'bits')
    return d
def choose(f,m,u,widths=(8,16,32),retain=True):
    # Source and best are retained while the next bounded candidate is being tried.
    src=len(f.image)+32
    need(f.tag==struct.pack('<4sBBBB32s',b'E32F',1,0,0,E.methods.index(m),u),'source')
    best=f if retain else None;w=0
    high=src
    sha=src-32;reads=src;writes=trials=0
    d=decode(f)
    for b in widths:
        a,k=export(f,b,m,u)
        trials+=k
        s=len(a.image)+32
        reads+=src+s;writes+=s
        sha+=src-32+a.base+2*(s-32)
        high=max(high,src+s+(len(best.image)+32 if w else 0))
        if best is None or s<len(best.image)+32:
            best=a;w=b
        del a
    need(best is not None,'empty selection')
    return best,(w,len(best.image)+32,reads,writes,sha,1+4*len(widths),trials,high,len(d))
