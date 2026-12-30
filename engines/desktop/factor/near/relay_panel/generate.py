"""Seeded fixtures only. No reader dependencies, scores or verdicts."""
from hashlib import sha256,shake_256
import json
from pathlib import Path
import struct
PIN='c23ed7dc520abe347dc1bb5ed1fbf96242e1bffd5a76958a96afac61fecc1902'
F=(1,2,3,5,7,4,11,9,13,1,8,12,10,6,2,3,5,7,1,4,3,9,6,2,8,4,5,1,11,7,3,13,5,2,1,8,10,11,9,2,3,1,7)
def need(c):
    if not c: raise ValueError('relay inputs')
class Draw:
    def __init__(self,seed,j):
        self.words=struct.iter_unpack('<I',shake_256(b'Lantern-Relay-v1\0'+seed+bytes([j])).digest(131072))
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
def ray(d,r):
    q,_,L,_,pair=r
    qs=d.qs(q,-q)
    base=-128+d.pick(2)
    L=L+[0]*(4-len(L))
    for p in d.shuffle(pair):
        rows=[t for k,c in enumerate(p,base)for t in pack(k,8,[x*c for x in L])]
        yield d.emit(rows),qs
def lift(d,index):
    n=(8,15,23,32)[index]
    if index==0:
        base=[(j%8,d.pm()*128,d.pick(257)-128,0,d.pm())for j in range(256)]
    else:
        f=([1]*14,[1]*14+[2]*4,[1]*13+[2]*6+[3]*2)[index-1]
        p=diff(f)
        m=[max(1,(abs(c)+127)//128)for c in p]
        need(len(m)==n and sum(m)<=256)
        for _ in range(256-sum(m)):m[d.pick(n)]+=1
        L=((1,1,0,0),(1,1,1,0),(1,1,1,1))[index-1]
        base=[t for k,(c,h)in enumerate(zip(p,m))for t in pack(k,h,[c*x for x in L])]
    qs=d.qs(1,-1,2,16) if index<2 else d.qs(1,2,-3,4)
    for shifts in [[0]*8,range(8),[0,n,2*n,n,0,2*n,n,2*n],range(0,n*8,n)]:
        root=-128+d.pick(258-n-max(shifts))
        yield d.emit([(k+root+h,*v)for h in shifts for k,*v in base]),qs
def neighbor(d,j):
    n=(64,128,256)[j]
    p=diff(F[:(10,22,43)[j]])
    offset=d.pick(n-len(p)+1)
    p=([0]*offset+p+[0]*n)[:n]
    start=-128+d.pick(258-n)
    qs=d.qs(-1,1,-16,16)
    m=2048//n
    for s in d.shuffle([-1,0,1]):
        rows=[t for k,c in enumerate(p,start)
              for t in pack(k,m,[514+s*c,-518+s*c,127*m+3*m//4,0])]
        yield d.emit(rows),qs
def varied(d,j):
    n=(1,2,23,31,65,129,257)[j]
    keys=[-128,128]if n==2 else d.shuffle(list(range(-128,129)))[:n]
    if j==6:
        rows=[]
        for i in range(1024):
            v=[d.pick(257)-128 for _ in range(4)]
            for u in (1,-1):rows.append((keys[i%n],*(u*x for x in v)))
    else:
        rows=[]
        for i in range(2048):
            k=keys[i] if i<n else keys[d.pick(n) if j%2 or d.pick(5)==0 else 0]
            a,b,c=(d.pick(m*2+1)-m for m in (128,16,1))
            v=[a,b,c,0] if j<3 else [d.pm()*128,a,-a,b if j==3 else c]
            rows.append((k,*v))
    yield d.emit(rows),d.qs(-16,1)
def cases(seed_bytes):
    need(type(seed_bytes)is bytes and len(seed_bytes)==32)
    b=Path(__file__).with_name('data.json').read_bytes()
    need(sha256(b).hexdigest()==PIN)
    blocks=[('ray',ray,r) for r in json.loads(b)]
    for label,func,n in [('lift',lift,4),('neighbor',neighbor,3),('varied',varied,7)]:
        blocks.extend((label,func,j)for j in range(n))
    i=0
    for j,(label,func,arg)in enumerate(blocks):
        for raw,qs in func(Draw(seed_bytes,j),arg):
            need(len(raw)==20480 and len(set(qs))==4 and all(1<=abs(q)<=16 for q in qs))
            yield f'relay{i:02d}',label,raw,qs
            i+=1
    need(i==48)
