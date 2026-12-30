"""Packed demonstration of the large mutable structures for grouped sealing.

A logical storage witness, not a measurement of Python container or call-frame
memory. Original rows are read once. The caller supplies the fixed-size records.
No queries, scored streams or study modules are used here.
"""
from pathlib import Path
from math import gcd
from itertools import chain
from importlib.util import spec_from_file_location,module_from_spec

ROOT=Path(__file__).resolve().parent.parent
spec=spec_from_file_location('_packed_division',ROOT/'stride_proof/inplace.py')
D=module_from_spec(spec)
spec.loader.exec_module(D)
B=1<<18
MASK=(1<<20)-1
EYE=tuple(tuple(int(i==j) for i in range(4)) for j in range(4))

def need(ok,why):
    if not ok:
        raise ArithmeticError(why)

def read(buf,pos,n,signed=False):
    return int.from_bytes(buf[pos:pos+n],'little',signed=signed)

def store(buf,pos,n,v,signed=False):
    need(0<=pos<=len(buf)-n,'packed write')
    buf[pos:pos+n]=v.to_bytes(n,'little',signed=signed)

def pack(v):
    need(len(v)==4 and max(map(abs,v))<=B,'signed field')
    return sum((z&MASK)<<(20*j)for j,z in enumerate(v))

def signed(x):
    return ((x&MASK)^(1<<19))-(1<<19)

def vec(x):
    return tuple(signed(x>>(j*20))for j in range(4))

def prim(v):
    g=gcd(*v)
    if not g:return ()
    g=g if next(x for x in v if x)>0 else -g
    return tuple(i//g for i in v)

def dot(x,y):
    return sum(a*b for a,b in zip(x,y,strict=True))

def by_rank(buf,n,key):
    # Heapsort 12-byte primitive rows without saving a permutation.
    def swap(i,j):
        x,y=12*i,12*j
        tmp=bytes(buf[x:x+12])
        buf[x:x+12]=buf[y:y+12]
        buf[y:y+12]=tmp
    def sift(i,m):
        while 2*i+1<m:
            j=2*i+1
            if j+1<m and key(j)<key(j+1):j+=1
            if key(i)>=key(j):break
            swap(i,j)
            i=j
    for i in range(n//2-1,-1,-1):sift(i,n)
    for j in range(n-1,0,-1):
        swap(0,j)
        sift(0,j)

class Arena:
    def __init__(self,rows):
        # The independent heapsort swaps bytearray slices by value. A
        # memoryview slice would alias overwritten bytes during the swap.
        self.bins=bytearray(28672)
        self.w=bytearray(28672)
        self.aux=bytearray(8192)
        self.packet=bytearray(15872)
        self.peak=0
        length=0
        for x,y,*v in rows:
            need(max(map(abs,v))<=128,'physical row')
            D.store(self.bins,length,D.encode(x,y,v))
            length+=1
        need(length==2048,'source size')
        D.heapsort(self.bins,2048,0,-1)
        k=i=0
        while i<2048:
            p=D.point(self.bins,i)
            old=i
            z=[0]*4
            while i<2048 and D.point(self.bins,i)==p:
                for j,v in enumerate(D.record(self.bins,i)[2]):z[j]+=v
                i+=1
            x,y=p
            field=x+128+((y+128)<<9)+((i-old)<<18)+(pack(z)<<30)
            need(k<=old,'unread input')
            store(self.bins,14*k,14,field)
            k+=1
        self.n=k

    def grouped(self):
        for i in range(self.n):
            z=read(self.bins,14*i,14)
            yield (z&511)-128,((z>>9)&511)-128,(z>>18)&4095,vec(z>>30)

    def active(self):
        for x,y,m,v in self.grouped():
            if any(v):yield x,y,v

    def frequencies(self,by_count):
        def key(i):
            return vec(read(self.w,i*12,10))
        n=0
        for x,y,v in self.active():
            store(self.w,12*n,10,pack(prim(v)))
            n+=1
        by_rank(self.w,n,key)
        i=j=0
        while i<n:
            p=key(i)
            start=i
            i+=1
            while i<n and key(i)==p:i+=1
            store(self.w,12*j,10,pack(p))
            store(self.w,12*j+10,2,i-start)
            j+=1
        if by_count:
            by_rank(self.w,j,lambda i:(-read(self.w,12*i+10,2),sum(map(abs,key(i))),key(i)))
        return j

    def frequent(self,b):
        n=self.frequencies(True)
        directions=(vec(read(self.w,i*12,10)) for i in range(n))
        return b.independent(chain(directions,EYE))[0]

    def null(self,b):
        # Count at most 36 signed primitive normals from the fixed twelve slopes.
        # A normal has four signed 64-bit entries and a one-byte frequency.
        count=0
        def normal(i):
            return tuple(read(self.w,10250+33*i+8*j,8,True) for j in range(4))
        for u,v in b.RAYS:
            for i in range(1025):store(self.w,i*10,10,0)
            for x,y,z in self.active():
                off=(512+u*y-v*x)*10
                w=vec(read(self.w,off,10))
                store(self.w,off,10,pack(tuple(a+t for a,t in zip(z,w,strict=True))))
            rows=(vec(read(self.w,i*10,10)) for i in range(1025))
            for h in b.complement(z for z in rows if any(z)):
                ix=next((i for i in range(count) if normal(i)==h),count)
                if ix==count:
                    need(count<36,'normal slots')
                    for k,t in enumerate(h):store(self.w,10250+33*ix+8*k,8,t,True)
                    self.w[10250+33*ix+32]=0
                    count+=1
                self.w[10250+33*ix+32]+=1
        def priority(i):
            return -self.w[10250+33*i+32],sum(map(abs,normal(i))),normal(i)
        # The index list uses at most 36 one-byte positions.
        ids=sorted(range(count),key=priority)
        return b.duals(b.independent(chain((normal(i) for i in ids),EYE))[0])

    def mass(self,offset=0,snapshot=True):
        # Reuse division memory for one 276-entry moment column.
        for k in range(276):store(self.w,k*22,22,0)
        for x,y,n,v in self.grouped():
            i=0
            for r in range(23):
                for j in range(r+1):
                    z=read(self.w,22*i,22,True)
                    store(self.w,22*i,22,z+n*x**j*y**(r-j),True)
                    i+=1
        at=0
        for r in range(23):
            width=(20+min(64,7*r))//8
            shift=max(0,7*r-64)
            for j in range(r+1):
                k=r*(r+1)//2+j
                v=read(self.w,k*22,22,True)
                store(self.packet,offset+at,width,(v+((1<<shift)//2))>>shift,True)
                at+=width
        need(at==2610,'mass length')
        return bytes(self.packet[offset:offset+at]) if snapshot else at

    def antipodes(self,n):
        # Sorted points, a bounded chain stack, then a compact list of
        # original directions. The quotient may change during the pass.
        D.heapsort(self.w,n,0,-1)
        def point(i):
            return D.point(self.w,read(self.aux,3072+2*i,2))
        edges=0
        for indices in (range(n),range(n-1,-1,-1)):
            top=0
            for i in indices:
                x,y=D.point(self.w,i)
                while top>=2:
                    a,b=point(top-2)
                    u,v=point(top-1)
                    if (u-a)*(y-v)>(v-b)*(x-u):break
                    top-=1
                need(top<1025,'monotone chain')
                store(self.aux,3072+2*top,2,i)
                top+=1
            for i in range(1,top):
                u,v=point(i-1)
                x,y=point(i)
                need(edges<1024,'lattice perimeter')
                store(self.aux,3*edges,3,(x-u+256)+((y-v+256)<<10))
                edges+=1
        def edge(i):
            t=read(self.aux,3*i,3)
            x,y=(t&1023)-256,(t>>10)-256
            g=gcd(x,y)
            return x//g,y//g,g
        count=0
        for i in range(edges):
            u,v,g=edge(i)
            if u<0 or (u==0 and v<0):continue
            for j in range(edges):
                x,y,h=edge(j)
                if x==-u and y==-v:
                    need(count<512,'direction slots')
                    z=u+((v+256)<<9)+(min(g,h)<<19)
                    store(self.aux,3072+4*count,4,z)
                    count+=1
                    break
        def key(i):
            z=read(self.aux,3072+4*i,4)
            return -(z>>19),z&511,((z>>9)&1023)-256
        while count:
            pos=min(range(count),key=key)
            m,x,y=key(pos)
            count-=1
            store(self.aux,3072+4*pos,4,read(self.aux,3072+4*count,4))
            yield x,y,-m

    def cancels(self,n,u,v):
        D.heapsort(self.w,n,u,v)
        old=None
        total=0
        for i in range(n):
            x,y,w,_=D.record(self.w,i)
            label=u*y-v*x
            if old!=label and total:return False
            total+=sum(z<<(j*20) for j,z in enumerate(w))
            old=label
        return not total

    def reduce(self,n):
        length=fails=0
        while length<48:
            before=length
            for x,y,g in self.antipodes(n):
                if not self.cancels(n,x,y):continue
                a,b=min(D.point(self.w,j)for j in range(n))
                m=min(g,127//max(x,abs(y)))
                mask=0
                for i in range(n):
                    u,v=D.point(self.w,i)
                    if (u-a)*y!=(v-b)*x or (u,v)==(a,b):continue
                    gap=(u-a)//x if x else v-b
                    for d in range(1,m+1):
                        if gap%d==0:mask|=1<<d
                for d in range(m,0,-1):
                    if not (mask>>d)&1:continue
                    u,v=d*x,d*y
                    while length<48:
                        res=D.packed_divide(self.w,n,u,v)
                        if res is None:
                            fails+=1
                            break
                        n=res[0]
                        store(self.aux,5122+2*length,1,u,True)
                        store(self.aux,5123+2*length,1,v,True)
                        length+=1
                    if length==48:break
                if length==48:break
            if length==before:break
        K=tuple(sorted((read(self.aux,5122+2*j,1,True),read(self.aux,5123+2*j,1,True))
                       for j in range(length)))
        return n,K,fails

    def member(self,v,u):
        # v=None denotes whole, u=None the primitive color partition.
        for x,y,z in self.active():
            if v is None:
                yield x,y,z
            elif u is None:
                if prim(z)==v:yield x,y,z
            else:
                k,res=divmod(dot(z,u),dot(v,u))
                need(res==0,'frame previously admitted')
                if k:yield x,y,tuple(i*k for i in v)

    def load(self,v,u):
        n=0
        totals=[0]*4
        for x,y,z in self.member(v,u):
            for i,t in enumerate(z):totals[i]+=t
            D.store(self.w,n,D.encode(x,y,z))
            n+=1
        return n,not any(totals)

    def compact(self,v,u):
        n,zero=self.load(v,u)
        K=()
        fails=0
        if zero and n>3:
            m,K,fails=self.reduce(n)
            if m+2*len(K)<n:
                n=m
            else:
                K=()
                self.load(v,u)
        D.heapsort(self.w,n,0,-1)
        return n,K,fails

    def group_axis(self,F,b):
        if any(max(map(abs,row))>B for row in F):return ()
        rows=[]
        for v,u in zip(F,b.duals(F),strict=True):
            volume=0
            for x,y,z in self.active():
                q,r=divmod(dot(z,u),dot(v,u))
                if r:return ()
                volume+=abs(q)
                if volume*max(map(abs,v))>B:return ()
            if volume:rows.append((v,u))
        return rows

    def group_color(self):
        n=self.frequencies(False)
        if not 1<n<=96:return ()
        # These 960 bytes precede the run pointer region.
        for i in range(n):
            store(self.aux,5220+i*10,10,read(self.w,i*12,10))
        return ((vec(read(self.aux,5220+i*10,10)),None) for i in range(n))

    def spool(self,n,K,v):
        off=self.end
        need(self.runs<96 and off+13+2*len(K)+5*n<=15872,'spool')
        store(self.aux,6180+4*self.runs,2,off)
        store(self.aux,6182+4*self.runs,2,0)
        self.packet[off]=len(K)
        store(self.packet,off+1,2,n)
        store(self.packet,off+3,10,pack(v))
        pos=off+13
        for u,w in K:
            store(self.packet,pos,1,u,True)
            store(self.packet,pos+1,1,w,True)
            pos+=2
        j=next(i for i,t in enumerate(v)if t)
        for i in range(n):
            x,y,z,_=D.record(self.w,i)
            k=z[j]//v[j]
            need(0<abs(k)<=B and all(a==k*b for a,b in zip(z,v,strict=True)),'scalar run')
            store(self.packet,pos,5,(x+128)+((y+128)<<9)+((k&MASK)<<18))
            pos+=5
        self.end=pos
        self.peak=max(self.peak,self.end)
        self.runs+=1

    def run(self,i):
        p=read(self.aux,6180+4*i,2)
        k,n=self.packet[p],read(self.packet,p+1,2)
        v=vec(read(self.packet,p+3,10))
        K=tuple((read(self.packet,j,1,True),read(self.packet,j+1,1,True))
                for j in range(p+13,p+13+2*k,2))
        return K,v,n,p+13+2*k

    def head(self,i,K):
        L,v,n,off=self.run(i)
        j=read(self.aux,6182+4*i,2)
        if L!=K or j>=n:return None
        z=read(self.packet,off+5*j,5)
        return ((z&511)-128,((z>>9)&511)-128),signed(z>>18),v

    def merged(self,K):
        while True:
            p=min((h[0] for i in range(self.runs) if (h:=self.head(i,K))),default=None)
            if p is None:return
            z=[0]*4
            for i in range(self.runs):
                h=self.head(i,K)
                if h and h[0]==p:
                    for k,t in enumerate(h[2]):z[k]+=h[1]*t
                    off=6182+4*i
                    store(self.aux,off,2,1+read(self.aux,off,2))
            if any(z):yield *p,tuple(z)

    def emit(self,K,rows,buf):
        # Do not require space for a group whose coefficients all cancel.
        start=self.written
        p=start+15+2*len(K)
        vol=[0]*4
        n=0
        for x,y,z in rows:
            for j,t in enumerate(z):vol[j]+=abs(t)
            if p+13>5038 or max(vol)>B:return False
            store(buf,p,13,(x+128)+((y+128)<<9)+(pack(z)<<18))
            n+=1
            p+=13
        if not n:return True
        self.components+=1
        self.quote+=35*n+70*len(K)+208
        if self.components>64 or self.quote>16000:return False
        buf[start]=len(K)
        store(buf,start+1,2,n)
        for j,t in enumerate(vol):store(buf,start+3+3*j,3,t)
        for j,(u,v)in enumerate(K):
            store(buf,start+15+2*j,1,u,True)
            store(buf,start+16+2*j,1,v,True)
        self.written=p
        return True

    def visit(self,b,which,F=None,snapshot=True):
        # Returned bytes are a test snapshot. During selection only the score
        # and winning recipe need survive. Recompute the winner to serialize.
        self.considered=True
        self.written=self.quote=self.components=0
        self.runs=self.end=0
        if which=='whole':
            n,K,f=self.compact(None,None)
            rows=(D.record(self.w,i)[:3] for i in range(n))
            ok=self.emit(K,rows,self.packet)
            return ((bytes(self.packet[:self.written]) if snapshot else True) if ok else None),f
        groups=self.group_color() if which=='color' else self.group_axis(F,b)
        if not groups:
            self.considered=False
            return None,0
        impossible=False
        failures=0
        for v,u in groups:
            n,K,f=self.compact(v,u)
            failures+=f
            if which!='color' and n>386:
                impossible=True
            if not impossible:self.spool(n,K,v)
        if impossible:return None,failures
        prev=None
        while True:
            K=min((L for i in range(self.runs) if (L:=self.run(i)[0]) is not None and
                   (prev is None or L>prev)),default=None)
            if K is None:break
            if not self.emit(K,self.merged(K),self.w):return None,failures
            prev=K
        return ((bytes(self.w[:self.written]) if snapshot else True) if self.components else None),failures

    def powers(self):
        t=[0]*12
        for x,y,v in self.active():
            for i,z in enumerate(v):
                t[i]+=z
                t[4+i]+=x*z
                t[8+i]+=y*z
        return not any(t)

    def flags(self,rays):
        n,_=self.load(None,None)
        mask=0
        for u,v,g in self.antipodes(n):
            if abs(u)+abs(v)<=16 and self.cancels(n,u,v):
                direction=(v,-u) if v>0 else (-v,u)
                mask|=1<<rays.index(direction)
        return mask

    def plan(self,b,level):
        # Replay selection for the nonempty, >128-key branch.
        need(self.n>128 and any(True for _ in self.active()),'group route only')
        chosen=None
        best=(16001,7681,65)
        trials=fails=0
        def attempt(name,F=None):
            nonlocal chosen,best,trials,fails
            ok,f=self.visit(b,name,F,snapshot=False)
            trials+=self.considered
            fails+=f
            if ok:
                score=(self.quote,2642+self.written,self.components)
                if score<best:
                    best=score
                    chosen=(name,F)
        attempt('whole')
        if best[0]>2200:attempt('color')
        if level and best[0]>2200 and self.powers():
            seen=set()
            for name in ('axis','mode','null')[:level]:
                F=EYE if name=='axis' else self.frequent(b) if name=='mode' else self.null(b)
                if any(max(map(abs,v))>B for v in F):continue
                key=tuple(sorted(F))
                if key in seen:continue
                seen.add(key)
                attempt(name,F)
                if best[0]<=2200:break
        return chosen,trials,fails

    def finish(self,b,rays,chosen):
        flags=self.flags(rays)
        name,F=chosen
        ok,f=self.visit(b,name,F,snapshot=False)
        need(ok,'winning replay')
        p=32+self.written
        if name=='whole':
            for i in range(self.written-1,-1,-1):self.packet[32+i]=self.packet[i]
        else:
            for i in range(self.written):self.packet[32+i]=self.w[i]
        self.packet[0]=4
        self.packet[1]=self.components
        store(self.packet,2,2,p)
        store(self.packet,4,20,flags)
        store(self.packet,24,8,0)
        size=self.mass(p,snapshot=False)+p
        need(size<=7680,'final packet')
        for j in range(size,15872):self.packet[j]=0
        return self.packet

    def fallback(self,rays):
        """The prior Ladder packet, reusing the same bins, quotient and scratch."""
        from math import factorial
        n,_=self.load(None,None)
        for i in range(len(self.packet)):self.packet[i]=0
        if n==0:
            store(self.packet,4,20,(1<<160)-1)
            return self.packet
        mask=self.flags(rays)
        store(self.packet,4,20,mask)
        if self.n<=128:
            self.packet[0]=1
            store(self.packet,2,2,self.n)
            vol=[0]*4
            for i,(x,y,t,z)in enumerate(self.grouped()):
                for j in range(4):vol[j]+=abs(z[j])
                store(self.packet,80+14*i,14,read(self.bins,14*i,14))
            for j,v in enumerate(vol):store(self.packet,24+3*j,3,v)
            return self.packet
        # A first homogeneous witness permits the extended primitive search.
        # When every moment vanishes, the prior reader uses only query rays.
        def nonzero_moment():
            for r in range(23):
                for j in range(r+1):
                    t=[0]*4
                    for x,y,v in self.active():
                        m=x**j*y**(r-j)
                        for k in range(4):t[k]+=m*v[k]
                    if any(t):return True
            return False
        extend=nonzero_moment()
        count=0
        for x,y,g in self.antipodes(n):
            if (max(x,abs(y))<=64 if extend else x+abs(y)<=16) and self.cancels(n,x,y):
                need(count<(22 if extend else 160),'primitive candidates')
                store(self.aux,5300+2*count,1,x,True)
                store(self.aux,5301+2*count,1,y,True)
                count+=1
        def direction(i):
            return read(self.aux,5300+2*i,1,True),read(self.aux,5301+2*i,1,True)
        def order(i):
            u,v=direction(i)
            return u+abs(v),u,v
        direction_ids=sorted(range(count),key=order)
        length=0
        while length<18:
            before=length
            for i in direction_ids:
                u,v=direction(i)
                t=D.packed_divide(self.w,n,u,v)
                if t is not None:
                    n=t[0]
                    store(self.packet,36+2*length,1,u,True)
                    store(self.packet,37+2*length,1,v,True)
                    length+=1
                    if length==18:break
            if before==length:break
        dense=n>128
        self.packet[0]=3 if dense else 2
        self.packet[1]=length
        store(self.packet,2,2,n)
        D.heapsort(self.w,n,0,-1)
        vol=[0]*4
        off=80
        for i in range(n):
            x,y,z,_=D.record(self.w,i)
            for j,t in enumerate(z):vol[j]+=abs(t)
            if not dense:
                store(self.packet,off,13,(x+128)+((y+128)<<9)+(pack(z)<<18))
                off+=13
        for j,v in enumerate(vol):store(self.packet,24+3*j,3,v)
        # One degree at a time, at most 115 signed 176-bit fields. Exact
        # totals precede all rounding. The output is a continuous bit stream.
        bits=tail=0
        cols=5 if dense else 1
        for r in range(23):
            for j in range(cols*(r+1)):store(self.aux,j*22,22,0)
            for x,y,c,v in self.grouped():
                for j in range(r+1):
                    p=22*j*cols
                    total=read(self.aux,p,22,True)+c*x**j*y**(r-j)
                    store(self.aux,p,22,total,True)
            if dense:
                for i in range(n):
                    x,y,v,_=D.record(self.w,i)
                    for j in range(r+1):
                        m=x**j*y**(r-j)
                        for k,z in enumerate(v):
                            p=22*(j*cols+1+k)
                            store(self.aux,p,22,read(self.aux,p,22,True)+z*m,True)
            for j in range(r+1):
                for k in range(cols):
                    v=read(self.aux,22*(j*cols+k),22,True)
                    keep=min(7*r,(((23<<((36 if k else 16)+2*r))-1)//factorial(r)).bit_length())
                    width=keep+(20 if k else 13)
                    shift=7*r-keep
                    z=(v+((1<<shift)//2))>>shift
                    need(-(1<<(width-1))<=z<(1<<(width-1)),'fallback moment')
                    tail|=(z&((1<<width)-1))<<bits
                    bits+=width
                    while bits>=8:
                        self.packet[off]=tail&255
                        tail>>=8
                        bits-=8
                        off+=1
        if bits:self.packet[off]=tail
        need(off+int(bool(bits))<=7680,'fallback size')
        return self.packet
