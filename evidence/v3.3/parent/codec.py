"""Wave 108 decision projection. Standard library. Internal reviewed packets only."""
from math import comb
from hashlib import sha256
from struct import pack, unpack
import zlib

ARMS = ('cs1','cs2','cs3','bnb','lml')
MAGIC=b'QF30'
DENSE, ENUM, SCORES, SENUM, BYTE, ZBYTE, ZDENSE, ZXOR = range(8)
def need(ok,tag):
    if not ok: raise ValueError(tag)
def u(x,b):
    need(type(x) is int and 0<=x<1<<b, 'field out of range')
    return x
def H(b):
    return sha256(b).digest()
def txt(t):
    s=t.encode('ascii')
    return pack('>B',len(s))+s

class Reader:
    def __init__(self,b):self.b,self.i=b,0
    def take(self,n):
        self.i+=n
        need(self.i<=len(self.b),'truncated')
        return self.b[self.i-n:self.i]
    def label(self):
        return self.take(self.take(1)[0]).decode('ascii')

def layout(meta):
    source, name, cells = meta
    need(len(source)==32 and 0<len(cells)<256 and len({k for k,s,n in cells})==len(cells),'identity')
    need(all(n>0 for k,s,n in cells) and sum(n for k,s,n in cells)<=65536,'count')
    return source+txt(name)+bytes([len(cells)])+b''.join(txt(k)+pack('>II',u(s,32),u(n,32))for k,s,n in cells)

class Bits:
    def __init__(self): self.parts=[]
    def put(self,num,width):
        self.parts.append(format(u(num,width),'0%db'%width) if width else '')
        need(width>0 or num==0,'zero width')
    def bytes(self):
        s=''.join(self.parts)
        return int(s+'0'*(-len(s)%8),2).to_bytes((len(s)+7)//8,'big')

class Unbits:
    def __init__(self,b):
        self.s=''.join(format(i,'08b')for i in b)
        self.i=0
    def get(self,w):
        self.i+=w
        need(self.i<=len(self.s),'short bitstream')
        return int(self.s[self.i-w:self.i],2)if w else 0
    def end(self):
        need(self.s[self.i:]=='0'*(-self.i%8),'padding/length')

def putset(out,mask):
    # Fixed-cardinality subset, lexicographic through 0 then 1.
    n=len(mask); k=sum(mask)
    out.put(k,n.bit_length())
    if k==0 or k==n:return
    width=comb(n,k); rank=0; size=(width-1).bit_length()
    for x in mask:
        zero=width*(n-k)//n
        if x: rank+=zero; width-=zero; k-=1
        else: width=zero
        n-=1
        if width==1:break
    out.put(rank,size)

def getset(src,n):
    k=src.get(n.bit_length());need(k<=n,'subset count')
    width=comb(n,k)
    rank=src.get((width-1).bit_length());need(rank<width,'subset rank')
    ans=[]
    while width>1:
        zero=width*(n-k)//n
        if rank>=zero:
            ans.append(1);rank-=zero;width-=zero;k-=1
        else:
            ans.append(0);width=zero
        n-=1
    need(k in (0,n),'subset tail')
    return ans+[int(k>0)]*n

def split(out,values,bit=5):
    if not values or bit<0:return
    mask=[v>>bit&1 for v in values]
    putset(out,mask)
    for val in (0,1):split(out,[v for v,f in zip(values,mask)if f==val],bit-1)

def unsplit(src,n,bit=5):
    if not n or bit<0:return [0]*n
    mask=getset(src,n)
    branch=[iter(unsplit(src,mask.count(v),bit-1))for v in (0,1)]
    return [(i<<bit)|next(branch[i])for i in mask]

def score(rows):
    return [(t,f,c,*(int(v!=t)for v in pred))for t,f,c,*pred in rows]
def dense(rows,only):
    # t:7, flag count:5, cert:1, predictions:7x5 or errors:1x5
    out=Bits()
    for t,f,c,*pred in rows:
        need(len(pred)==5 and type(c)is bool,'layout')
        out.put(t,7);out.put(f,5);out.put(int(c),1)
        for v in pred:out.put(v,1 if only else 7)
    return out.bytes()

def enum(rows,only):
    out=Bits()
    for r in rows:out.put(r[0],7)
    split(out,[2*r[1]+r[2]for r in rows])
    errors=rows if only else score(rows)
    putset(out,[r[3]for r in errors])
    for j in range(4,8):putset(out,[r[3]^r[j]for r in errors])
    if not only:
        first=[];mask=[];patch=[]
        for (t,f,c,*p),r in zip(rows,errors):
            wrong=[v for v,e in zip(p,r[3:]) if e]
            if not wrong:continue
            first.append(wrong[0])
            for v in wrong[1:]:
                mask.append(int(v!=wrong[0]))
                if v!=wrong[0]:patch.append(v)
        for w in first:out.put(w,7)
        putset(out,mask)
        for w in patch:out.put(w,7)
    return out.bytes()

def decode_core(buf,n,only,coded):
    src=Unbits(buf)
    if not coded:
        rows=[(src.get(7),src.get(5),bool(src.get(1)),*(src.get(1 if only else 7)for _ in ARMS))for _ in range(n)]
    else:
        truth=[src.get(7)for _ in range(n)]
        aux=unsplit(src,n)
        err0=getset(src,n)
        errs=list(zip(err0,*[[x^y for x,y in zip(err0,getset(src,n))]for _ in range(4)]))
        if not only:
            base=[src.get(7)if any(r)else None for r in errs]
            mask=iter(getset(src,sum(max(sum(r)-1,0)for r in errs)))
        rows=[]
        for i,(t,a,r) in enumerate(zip(truth,aux,errs)):
            if only:p=r
            else:
                used=False;p=[]
                for e in r:
                    v=t
                    if e:
                        v=base[i]
                        if used and next(mask):
                            v=src.get(7);need(v!=base[i],'noncanonical patch')
                        need(v!=t,'invalid error word')
                        used=True
                    p.append(v)
            rows.append((t,a>>1,bool(a&1),*p))
    src.end()
    return rows

def xor_columns(rows):
    # Strong conventional baseline. Predict CS1 from truth and peers from CS1.
    cols=zip(*[(t,2*f+c,a^t,*(v^a for v in others))for t,f,c,a,*others in rows])
    return b''.join(bytes(col) for col in cols)
def tag(meta,plain,only):
    return H(MAGIC+bytes([int(only)])+layout(meta)+plain)
def encode(meta,rows):
    need(len(rows)==sum(n for _,_,n in meta[2]),'length')
    plain=dense(rows,False);err=score(rows);scores=dense(err,True)
    raw=bytes(x for r in rows for x in r)
    out={}
    for kind,body in enumerate((plain,enum(rows,False),scores,enum(err,True),raw,zlib.compress(raw,9),zlib.compress(plain,9),zlib.compress(xor_columns(rows),9))):
        only=kind in (SCORES,SENUM)
        out[kind]=MAGIC+bytes([kind])+layout(meta)+body+tag(meta,scores if only else plain,only)
    return out

def decode(pkt,meta,expected,only=False):
    r=Reader(pkt)
    need(r.take(4)==MAGIC,'schema')
    kind=r.take(1)[0]
    need(kind in range(8) and only==(kind in (SCORES,SENUM)),'wrong decision contract')
    source=r.take(32);name=r.label()
    cells=tuple((r.label(),*unpack('>II',r.take(8)))for _ in range(r.take(1)[0]))
    need((source,name,cells)==meta,'wrong identity')
    n=sum(m for _,_,m in cells)
    need(pkt[-32:]==expected and r.i<=len(pkt)-32,'wrong expected digest')
    body=pkt[r.i:-32]
    if kind in (ZBYTE,ZDENSE,ZXOR):
        obj=zlib.decompressobj()
        body=obj.decompress(body,8*n+1)
        need(obj.eof and not obj.unused_data and not obj.unconsumed_tail,'compressed body')
    if kind==ZXOR:
        need(len(body)==7*n,'xor length')
        rows=[]
        for t,a,b,*tail in zip(*(body[j*n:(j+1)*n]for j in range(7))):
            x=t^b
            rows.append((t,a>>1,bool(a&1),x,*(x^v for v in tail)))
    elif kind in (BYTE,ZBYTE):
        need(len(body)==8*n,'row length')
        rows=[]
        for i in range(0,len(body),8):
            t,f,c,*p=body[i:i+8]
            rows.append((t,f,bool(u(c,1)),*p))
    else:rows=decode_core(body,n,only,kind in (ENUM,SENUM))
    need(tag(meta,dense(rows,only),only)==expected,'wrong output')
    return rows
