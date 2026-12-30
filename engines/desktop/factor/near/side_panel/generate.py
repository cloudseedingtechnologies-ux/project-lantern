"""Seeded fixtures only. No reader dependencies, scores or verdicts."""
from hashlib import sha256,shake_256
import json
from pathlib import Path
import struct
PIN='2c973e80de7463f1f84cac1c85852e1a9754f647062abaddf1e17bbe5e0f4e71'
F=(1,2,3,5,7,4,11,9,13,1,8,12,10,6,2,3,5,7,1,4,3,9,6,2,8,4,5,1,11,7,3,13,5,2,1,8,10,11,9,2,3,1,7)
def need(c):
    if not c: raise ValueError('side inputs')
class Draw:
    def __init__(self,seed,j):
        self.words=struct.iter_unpack('<I',shake_256(b'Lantern-Side-v1\0'+seed+bytes([j])).digest(131072))
        self.sign=self.pm()
        self.lanes=self.shuffle([(i,self.pm())for i in range(4)])
    def pick(self,n):return next(self.words)[0]%n
    def pm(self):return 1-2*self.pick(2)
    def shuffle(self,a):
        for i in range(len(a)-1,0,-1):
            j=self.pick(i+1)
            a[i],a[j]=a[j],a[i]
        return a
    def qs(self,*selected):
        tick=self.shuffle([i for i in range(-16,17) if i and i not in selected])
        return tuple(self.shuffle([q*self.sign for q in [*selected,*tick[:4-len(selected)]]]))
    def emit(self,rows):
        need(len(rows)==2048 and all(len(t)==5 and max(map(abs,t))<=128 for t in rows))
        return b''.join(struct.pack('<5h',self.sign*k,*(v[i]*s for i,s in self.lanes))
                        for k,*v in self.shuffle(rows))
def pack(k,n,v):
    pieces=[divmod(x,n)for x in v]
    return [(k,*(x+int(i<r)for x,r in pieces))for i in range(n)]
def diff(factors):
    p=[1]
    for h in factors:p=[x-y for x,y in zip([0]*h+p,p+[0]*h)]
    return p
def edge(d,j):
    n=(2,8,16,32,128,256)[j]
    factors=([1],[1]*7,[1]*15,[1]*13+[2]*6+[3]*2,F[:22],F)[j]
    p=diff(factors)
    m=2048//n
    start=d.pick(258-n)-128
    a=d.pick(n-len(p)+1)
    p=([0]*a+p+[0]*n)[:n]
    qs=d.qs(-1,1,-16,16)
    for s in d.shuffle([-1,1]):
        rows=[t for k,c in enumerate(p,start)
              for t in pack(k,m,[511+s*c,514+s*c,c,511*m//4])]
        yield d.emit(rows),qs
def cross(d,j):
    n,r,A,h=( (19,4,57,3),(64,10,30,3),(96,13,18,4),(161,16,11,3) )[j]
    p=diff(F[:r])
    c=[A*x-(A+1)*y for x,y in zip([0]*h+p,p+[0]*h)]
    a=d.pick(n-len(c)+1)
    c=([0]*a+c+[0]*n)[:n]
    m=[8]*n
    for _ in range(256-n):m[d.pick(n)]+=8
    start=d.pick(258-n)-128
    t=(2,5,6,14)[j]
    qs=d.qs(-t,t,-t-1,t+1)
    for s in d.shuffle([-1,1]):
        rows=[z for k,(x,y,b) in enumerate(zip(c,reversed(c),m),start)
              for z in pack(k,b,[257*b//4+s*x,511*b//8+s*y,x-y,257*b//8])]
        yield d.emit(rows),qs
def tiny(d,r):
    q,_,_,pair=r
    start=-128+d.pick(2)
    qs=d.qs(q,-q)
    for p in d.shuffle(pair):
        rows=[]
        for k,c in enumerate(p,start):
            v={1:(c,c,0,0),2:(c,0,514,-511),3:(c,-c,0,514),
               6:(c,c,-c,0),12:(c,0,-511,1022)}[q]
            rows.extend(pack(k,8,v))
        yield d.emit(rows),qs
def exact(d,j):
    if not j:
        rows=pack(d.pick(257)-128,2048,[257,-259,511,514])
    else:
        m=[4]*257
        for _ in range(255):m[d.pick(257)]+=4
        rows=[r for k,b in enumerate(m,-128)
              for r in pack(k,b,[257*b//4,-259*b//4,511*b//4,0])]
    yield d.emit(rows),d.qs()
def cases(seed_bytes):
    need(type(seed_bytes)is bytes and len(seed_bytes)==32)
    b=Path(__file__).with_name('data.json').read_bytes()
    need(sha256(b).hexdigest()==PIN)
    blocks=[('edge',edge,i)for i in range(6)]
    blocks.extend(('cross',cross,i)for i in range(4))
    blocks.extend(('tiny',tiny,x)for x in json.loads(b))
    blocks.extend(('exact',exact,i)for i in range(2))
    i=0
    for j,(label,func,arg) in enumerate(blocks):
        for raw,qs in func(Draw(seed_bytes,j),arg):
            need(len(raw)==20480 and len(set(qs))==4 and all(1<=abs(q)<=16 for q in qs))
            yield f'side{i:02d}',label,raw,qs
            i+=1
    need(i==32)
