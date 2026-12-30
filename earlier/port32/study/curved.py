"""Fold exact polynomial moments plus distance-dependent residual prices into one record."""
import functools
from sources import need,HERE,meter
from device import raw_bins,list_code,decode_list,charges,field3,scan3,padded,Bill,Reader,compile_one
from rom import BIG,enc,dec,slots
from arc_math import read_weights,sizes,getpoly,basis,generate
from pairing import close
KERNEL=compile_one(HERE/'projection.py')
# Root header has the number of occupied keys and the exact absolute charges for direct retry.
def params(name):
    policy=name[0];d=int(name[1:])
    need(policy in ('A','U','G','L') and d in range(6,14),'method')
    return policy,d
def tables(names):
    t={}
    for deg in sorted({params(n)[1] for n in names}):t[deg]=generate(deg)
    return {n:t[params(n)[1]]for n in names}
def pack(bins,buf,policy,d):
    A,B=read_weights(buf)
    raw=[[0]*257 for _ in range(5)]
    moments=[[0]*(d+1)for _ in range(5)]
    for k,row in bins:
        seq=tuple(basis(k,d))
        for x,s,v in zip(row,raw,moments,strict=True):
            if x:
                s[k+128]=x
                for i,a in enumerate(seq):v[i]+=a*x
    radius=[]
    for i,x in enumerate(raw):
        # All count signs agree. For a one-sided column use the direct price.
        method='U' if policy=='U' or min(x)>=0 or max(x)<=0 else policy
        radius.append(close(x,A,B,method))
    head=b''.join(enc(x,4,False)for x in radius)
    return head+b''.join(enc(x,n) for column,layout in zip(moments,sizes(d),strict=True)
                                  for x,n in zip(column,layout,strict=True))
def unpack(root,d):
    radii=tuple(slots(root[:20],[4]*5,False))
    start=20
    columns=[]
    for w in sizes(d):
        nxt=start+sum(w)
        columns.append(tuple(slots(root[start:nxt],w)))
        start=nxt
    return columns,radii
def build(t,raw,m,tab):
    policy,d=params(t)
    bins=raw_bins(raw)
    n=len(bins)
    header=enc(n,2,False)+field3(charges(bins)[1])
    details=list_code(bins)
    if n<=13:out=padded(header+details)
    else:out=padded(header+pack(bins,tab,policy,d))+details
    return out.ljust(31*512,b'\0')
class PB(Bill):
    def __init__(self,cap,table):
        super().__init__(cap,table)
        exec(KERNEL,self.fn.__dict__)
    def grab(self,kind,t,m):
        if kind=='poly':
            for _ in range(m+2):self.toll(44)
            return getpoly(self.rom_bytes,t,m)
        return super().grab(kind,t,m)
class Project(Reader):
    def original(self):
        _,d=params(self.t)
        root=self.get(1)
        n=dec(root[:2],False)
        r=scan3(root[2:17])
        if self.f.nonempty(r):
            self.met.tick('Compare')
            if n<=13:
                listing=root[17:]
            else:
                v,e=unpack(root[17:],d)
                box=self.f.projection(self.met.grab,self.q,d,v,e,r)
                if self.vote(box,'projection',BIG):return
                listing=self.detail(n)
            self.high(listing,n,r)
        else:
            self.vote(self.f.positive_zero(),'zero',1)
def read(t,rom,q,m,tree,cap):
    return Project(t,rom,q,m,tree,cap,PB).run()
