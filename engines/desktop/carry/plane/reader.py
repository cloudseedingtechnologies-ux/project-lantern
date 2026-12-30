"""Planar synthetic receiver. No read of the raw store after sealing."""
from pathlib import Path
import sys,math
BASE=Path(__file__).resolve().parent
ROOT=BASE.parent
sys.path[:0]=[str(BASE),str(ROOT/'study'),str(ROOT/'plane_truth'),str(ROOT/'plane_challenge')]
from sources import need,digest,clock,dump,jwrite,save,rows,meter,ind,words
import device,bank
from bank import RAYS,ALL,PAIR,enc,dec,Q,slots,triangular,widths,basis
from bisect import bisect_left
from functools import lru_cache
from collections import defaultdict,Counter
from itertools import product
KERNEL=device.compile_one(BASE/'project.py')
GRIDS=(10,14,16)
POLICIES=('Raw','Group','Pair','Sieve','Rays')
LEVELS=(0,1,2,4,8,16,32,64,128,256,512,1024,4096,16384,65536,262144)
def make(d):
    buf=bytearray(bank.gen(d))
    for i,h in enumerate(LEVELS):buf[8000+3*i:8003+3*i]=enc(h,3,False)
    return bytes(buf)
class Bill(device.Bill):
    def __init__(self,cap,buf,d):
        super().__init__(cap,buf);self.d=d
        exec(KERNEL,self.fn.__dict__)
        self.mult=0;self.peak=0
    def op(self,s,*xs):
        v=super().op(s,*xs)
        if s=='Mult':
            vbits=max(xs[0].bit_length(),xs[1].bit_length())
            self.mult=max(self.mult,vbits)
            need(vbits<=511,'multiplicand')
        self.peak=max(self.peak,v.bit_length())
        return v
    def io(self,what,x):
        if what in ('transform','coef'):
            for _ in range(triangular(self.d)):self.toll(8 if what=='transform'else 30)
        elif what=='cap':
            self.toll(3)
            return dec(self.rom_bytes[8000+3*x:8003+3*x],False)
        else:self.toll(29 if what=='price'else 1)
        return bank.fetch(self.rom_bytes,self.d,what,x)
def pack(rows):
    need(len(rows)==2048,'count')
    z=bytearray()
    for v in rows:
        need(len(v)==6 and all(type(t)is int and -128<=t<=128 for t in v),'ticks')
        z.extend(enc(sum((x+128)<<(j*9)for j,x in enumerate(v)),7,False))
    return bytes(z).ljust(20480,b'\0')
def unpack(raw):
    need(len(raw)==20480 and not any(raw[14336:]),'raw padding')
    for offset in range(0,14336,7):
        x=dec(raw[offset:offset+7],False)
        v=tuple(((x>>i)&511)-128 for i in range(0,54,9))
        need(x>>54==0 and max(v)<=128,'wire')
        yield v
def table(raw):
    bins=defaultdict(lambda:[0]*5)
    absolute=[0]*4
    for x,y,*row in unpack(raw):
        c=bins[x,y];c[0]+=1
        for j,v in enumerate(row):
            absolute[j]+=abs(v)
            c[1+j]+=v
    return dict(bins),absolute
def local(bins):
    p={k:row[1:] for k,row in bins.items()if any(row[1:])}
    q=[[0]*4 for _ in PAIR]
    for x,y in sorted(p):
        s=p[x,y]
        for col,(a,b) in zip(q,PAIR):
            t=p.get((x+a,y+b))
            if t is None:continue
            for j,(u,v) in enumerate(zip(s,t)):
                if u*v<0:
                    value=min(abs(u),abs(v))
                    col[j]+=value
                    delta=value if u>0 else -value
                    s[j]-=delta;t[j]+=delta
    rest=[sum(abs(v[j])for v in p.values())for j in range(4)]
    return list(zip(rest,*q,strict=True))
def charges(bins,absolute):
    return [(a,0,0,0,0)for a in absolute]
def after(bins):
    return charges(bins,tuple(sum(abs(v[j])for v in bins.values()) for j in range(1,5)))
def calc(bins,d):
    res=[[0]*triangular(d) for _ in range(5)]
    # One pair of scalar feature arrays at a time.
    for (x,y),r in bins.items():
        if d==16:
            a=tuple(basis(x,d));b=tuple(basis(y,d))
        else:
            a=tuple(x**i for i in range(d+1));b=tuple(y**j for j in range(d+1))
        weights=[u*t for j,t in enumerate(b)for u in a[:d+1-j]]
        for v,s in zip(r,res,strict=True):
            if v:
                for j,w in enumerate(weights):s[j]+=v*w
    return res
def moments(st,d):
    return b''.join(enc(a,b)for r,s in zip(st,widths(d),strict=True)for a,b in zip(r,s,strict=True))
class PackedCaps:
    def __init__(self,head):self.head=head
    def __getitem__(self,i):
        need(0<=i<160,'ray')
        x=dec(self.head[48+2*i:50+2*i],False)
        return tuple((x>>(4*j))&15 for j in range(4))
def read_stats(buf,d):
    i=0
    for w in widths(d):
        n=sum(w)
        yield slots(buf[i:i+n],w)
        i+=n
def first(st,d):
    # First nonzero homogeneous polynomial. Coefficient order x^(r-j) y^j.
    for r in range(d+1):
        for col in st[1:]:
            values=[]
            for j in range(r+1):
                idx=j*(d+1)-j*(j-1)//2+r-j
                values.append(col[idx]*(1 if d==16 else math.comb(r,j)))
            if any(values):return values
    return []
def project(bins,a,b):
    h=defaultdict(lambda:[0]*4)
    for (x,y),r in bins.items():
        if any(r[1:]):
            z=h[a*x+b*y]
            for j in range(4):z[j]+=r[1+j]
    return [sum(abs(r[j]) for r in h.values())for j in range(4)]
def sieve(bins,st,d):
    if not any(any(v[1:])for v in bins.values()):return bytes([255])*20,0
    u=first(st,d)
    bits=0;inspections=0
    for i,(a,b) in enumerate(RAYS):
        if sum(x*a**(len(u)-1-j)*b**j for j,x in enumerate(u)):continue
        inspections+=1
        if not any(project(bins,a,b)):bits+=1<<i
    return enc(bits,20,False),inspections
def caps(bins):
    out=bytearray()
    for a,b in RAYS:
        v=project(bins,a,b)
        out.extend(enc(sum(bisect_left(LEVELS,x)<<(4*j)for j,x in enumerate(v)),2,False))
    return bytes(out)
def encode_tally(v):
    return enc(sum(x<<(19*i)for i,x in enumerate(t for row in v for t in row)),48,False)
def records(policy,d,tally,supp,body):
    v=encode_tally(tally)+supp+body
    need(len(v)==size(policy,d) and len(v)<=15*512,'packet')
    return v.ljust(31*512,b'\0')
def size(policy,d):return bank.used(d)+48+{'Sieve':20,'Rays':320}.get(policy,0)
def read(policy,d,buf,x,y,tree,cap=24576,stats=False):
    need((x,y)in ALL and type(x)is type(y)is int and policy in POLICIES and d in GRIDS,'request')
    need(len(tree)==15872 and len(buf)==69649 and 0<=cap<=24576,'sizes')
    m=Bill(cap,buf,d)
    if not stats:m.fn.charge=meter.Meter.op.__get__(m)
    f=m.fn;idx=[];trace=[];tries=0
    def fetch(i):
        need(i not in idx and 1<=i<=15,'visits')
        idx.append(i)
        return tree[(i-1)*512:i*512]
    def finish(status,w=(),why=''):
        need(m.cost==sum(meter.PRICE[k]*n for k,n in m.t.items())<=cap,'tariff')
        return dict(status=status,words=w,reason=why,visits=idx,opens=[],attempts=tries,credits=m.cost,units=m.t,
                    trace=trace,denied=m.denied,rom_bytes=m.traffic,mult=m.mult,peak=m.peak)
    try:
        head=fetch(1)
        z=dec(head[:48],False)
        tally=[tuple((z>>(19*(i*5+j)))&524287 for j in range(5))for i in range(4)]
        if policy=='Rays':
            info=PackedCaps(head)
        else:info=head[48:68]
        pr=f.prices(m.io,x,y,info,tally,policy in ('Pair','Sieve','Rays'),policy=='Sieve',policy=='Rays')
        if pr is None:
            scale=1;box=f.positive_zero();which='zero'
        else:
            n=size(policy,d)
            cs=f.coeff(m.io,d,d==16,x,y)
            data=memoryview(b''.join([head]+[fetch(i) for i in range(2,1+(n+511)//512)]))[:n]
            st=read_stats(data[n-bank.used(d):],d)
            box=f.integrate(cs,st,pr)
            scale=Q;which='polynomial'
        tries=1
        words,ok=f.rectangle_wide(box)
        trace.append(dict(action=which,scale=scale,words=words,box=box,ok=ok,cost=m.cost))
        return finish('YES'if ok else 'HOLD',words if ok else (),which if ok else 'box')
    except meter.Halt:return finish('HOLD',(), 'budget')
