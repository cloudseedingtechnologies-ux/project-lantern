"""A packed, reversible front end for the two greedy scan directions.

The caller provides the already validated coefficient list and tangent rows.
Numeric constants, helper tuples and Python snapshots are logical test scaffolding.
The support, history and counts themselves occupy the packed arenas below.
"""
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parent.parent
spec=spec_from_file_location('_stamp_workspace',ROOT/'weave_review/arena.py')
w=module_from_spec(spec)
spec.loader.exec_module(w)
read,store,need=w.read,w.store,w.need
ZERO=(0,0,0,0)

class Stack:
    def __init__(self,rows):
        self.mem=w.Arena(rows)
        self.buf=self.mem.bins
        self.packet=self.mem.packet
        self.total=self.mem.n
        self.lim=0
        self.peak=0
        self.largest=0

    def key(self,i):
        z=read(self.buf,i*14,3)
        return (z&511)-128,((z>>9)&511)-128

    def value(self,i):
        return w.vec(read(self.buf,i*14,14)>>30)

    def write(self,i,p,z):
        need(0<=i<2048 and any(z),'occupied record')
        q=(p[0]+128)+((p[1]+128)<<9)+(1<<18)+(w.pack(z)<<30)
        store(self.buf,i*14,14,q)

    def save(self,h,X,Y,color):
        self.k+=1
        i=self.lim-self.k
        need(i>=self.n and 1<=h<=8,'undo stack')
        z=(X+128)+((Y+128)<<9)+((h-1)<<18)+(w.pack(color)<<21)
        store(self.buf,i*14,14,z)

    def history(self,i):
        z=read(self.buf,14*(self.lim-i-1),14)
        return 1+((z>>18)&7),(z&511)-128,((z>>9)&511)-128,w.vec(z>>21)

    def reverse(self):
        for i in range(self.n//2):
            j=self.n-1-i
            p,q=14*i,14*j
            t=self.buf[p:p+14]
            self.buf[p:p+14]=self.buf[q:q+14]
            self.buf[q:q+14]=t

    def start(self,shape,rev):
        self.rev=rev
        self.shape=shape
        self.k=self.n=self.frozen=0
        self.vol=[0]*4
        self.packet[15616:]=bytes(256)
        zeros=bits=0
        for x,y,count,z in self.mem.grouped():
            bits+=count
            self.packet[15616+(bits-1)//8]|=1<<((bits-1)%8)
            if any(z):
                self.write(self.n,(x,y),z)
                self.n+=1
                for i,a in enumerate(z):self.vol[i]+=abs(a)
            else:
                store(self.mem.w,zeros*3,3,(x+128)+((y+128)<<9))
                zeros+=1
        need(bits==2048 and zeros+self.n==self.total,'grouping')
        self.lim=self.n
        for j in range(zeros):
            store(self.buf,14*(self.lim+j),14,read(self.mem.w,j*3,3))
        if rev:self.reverse()

    def seek(self,p):
        first,last=0,self.n
        while first<last:
            j=(first+last)//2
            if (self.key(j)>p if self.rev else self.key(j)<p):first=j+1
            else:last=j
        return first

    def lookup(self,p):
        i=self.seek(p)
        return self.value(i) if i<self.n and self.key(i)==p else ZERO

    def remove(self,i):
        for k in range(i+1,self.n):
            self.buf[14*(k-1):14*k]=self.buf[14*k:14*k+14]
        self.n-=1

    def insert(self,i,p,z):
        need(self.n+self.k<self.lim,'insertion would overwrite history')
        for k in range(self.n-1,i-1,-1):
            self.buf[14*k+14:14*k+28]=self.buf[14*k:14*k+14]
        self.n+=1
        self.write(i,p,z)

    def change(self,h,X,Y,color,sign):
        Z=self.shape[1]
        volumes=self.vol.copy()
        missing=0
        for t,((i,j),m)in enumerate(Z):
            p=X+h*i,Y+h*j
            old=self.lookup(p)
            if not any(old):missing|=1<<t
            for a,z in enumerate(old):
                value=z+sign*m*color[a]
                need(abs(value)<1<<31,'intermediate overflow')
                volumes[a]+=abs(value)-abs(z)
                need(0<=volumes[a]<1<<31,'volume accumulator')
        if max(volumes)>w.B:return False
        for t,((i,j),m) in enumerate(Z):
            if (missing>>t)&1:continue
            p=X+h*i,Y+h*j
            k=self.seek(p)
            need(k>=self.frozen and self.key(k)==p,'unreachable prefix')
            v=tuple(a+sign*m*b for a,b in zip(self.value(k),color,strict=True))
            if any(v):self.write(k,p,v)
            else:self.remove(k)
        for t,((i,j),m) in enumerate(Z):
            if not (missing>>t)&1:continue
            p=X+h*i,Y+h*j
            k=self.seek(p)
            need(k>=self.frozen,'new prefix point')
            self.insert(k,p,tuple(sign*m*b for b in color))
        self.vol=volumes
        return True

    def peel(self):
        K,Z,d=self.shape
        pos=self.key(self.frozen)
        end,mult=Z[-1] if self.rev else Z[0]
        need(abs(mult)==1,'endpoint unit')
        color=tuple(t*mult for t in self.value(self.frozen))
        # Independent shift test over actual expanded support.
        best=None
        for h in range(1,d+1):
            X=pos[0]-h*end[0]
            Y=pos[1]-h*end[1]
            hits=holes=0
            for (x,y),m in Z:
                p=X+h*x,Y+h*y
                if max(map(abs,p))>128:break
                z=self.lookup(p)
                if not any(z):holes+=1
                elif z==tuple(a*m for a in color):hits+=1
            else:
                self.stats['tested']+=1
                rank=hits-holes,hits,-h,X,Y
                if hits>len(Z)//2 and (best is None or rank>best):best=rank
        if best is None:
            self.frozen+=1
            return True
        gain,hits,neg,X,Y=best
        before=self.n
        if not self.change(-neg,X,Y,color,-1):return False
        need(self.n+gain==before and gain>=1 and self.lookup(pos)==ZERO,'support decrease')
        self.save(-neg,X,Y,color)
        self.stats['peeled']+=1
        return True

    def scan(self):
        self.stats=Counter()
        while self.frozen<self.n:
            if not self.peel():return False
        if self.k:self.stats['left']=self.n
        return self.k>0

    def restore(self):
        self.frozen=0
        while self.k:
            h,x,y,v=self.history(self.k-1)
            self.k-=1
            need(self.change(h,x,y,v,1),'undo rejected')
        need(self.n==self.lim,'recovered support')
        if self.rev:self.reverse()
        active=0
        zero=self.lim
        bits=0
        for i in range(self.total):
            if zero==self.total or (active<self.lim and self.key(active)<self.key(zero)):
                p,v=self.key(active),self.value(active)
                active+=1
            else:
                p,v=self.key(zero),ZERO
                zero+=1
            now=bits
            while True:
                more=(self.packet[15616+bits//8]>>(bits%8))&1
                bits+=1
                if more:break
            z=(p[0]+128)+((p[1]+128)<<9)+((bits-now)<<18)+(w.pack(v)<<30)
            store(self.mem.w,14*i,14,z)
        need(bits==2048 and active==self.lim and zero==self.total,'recovered counts')
        for i in range(self.total):
            store(self.buf,14*i,14,read(self.mem.w,14*i,14))
        self.mem.n=self.total
