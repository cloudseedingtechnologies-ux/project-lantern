"""Fold. Exact translated-strip reader for the four-lane Horizon contract.
Independent Python implementation. No reader or answer imported.
"""
import operator,hashlib
from collections import Counter
from functools import lru_cache
from fractions import Fraction
CAP=24576
PRICE=dict(Add=1,Sub=1,Mult=2,USub=1,LShift=1,RShift=1,BitAnd=1,FloorDiv=8,
           abs=1,max=1,bit_length=1,Compare=1,wide=2,rom=4)
OPS=dict(Add=operator.add,Sub=operator.sub,Mult=operator.mul,USub=operator.neg,
    LShift=operator.lshift,RShift=operator.rshift,BitAnd=operator.and_,FloorDiv=operator.floordiv,
    abs=abs,max=max,bit_length=int.bit_length,Gt=operator.gt,GtE=operator.ge,Lt=operator.lt,
    LtE=operator.le,Eq=operator.eq,NotEq=operator.ne)
def check(b):
    if not b: raise ValueError('Fold integrity')
class Stop(Exception):pass
class Meter:
    def __init__(self,cap):
        self.cost=0; self.wide=self.mul=0; self.cap=cap; self.counts=Counter()
    def charge(self,unit):
        if self.cost+PRICE[unit]>self.cap: raise Stop()
        self.cost+=PRICE[unit]; self.counts[unit]+=1
    def __call__(self,cmd,*args):
        self.charge(cmd if cmd in PRICE else 'Compare')
        if cmd=='Mult':
            self.mul=max(self.mul,max(t.bit_length() for t in args))
            check(self.mul<=511)
        if any(t.bit_length()>511 for t in args) or cmd=='Mult' and sum(t.bit_length() for t in args)>511:
            self.charge('wide')
        v=OPS[cmd](*args)
        self.wide=max(self.wide,v.bit_length())
        check(self.wide<=1023)
        return v

def limbs(m,x,bits=408):
    return m('RShift',x,bits),m('BitAnd',x,(1<<bits)-1)
def times(m,ab,cd,bits=408):
    a,b=ab; c,d=cd
    cross=m('Add',m('Mult',a,d),m('Mult',b,c))
    cross=m('Add',cross,m('RShift',m('Mult',b,d),bits))
    return m('Add',m('Mult',a,c),m('RShift',cross,bits))

@lru_cache(maxsize=1)
def bank():
    # Desktop's Beam bank order and construction. No imported reader code.
    m=Meter(50000)
    unit=m('LShift',1,960)
    m('Sub',m('LShift',1,480),1)
    def start(op):
        z=unit
        for k in range(96,0,-1):
            z=m(op,unit,m('FloorDiv',z,m('LShift',k,9)))
        return z
    def pair(x):return limbs(m,x,480)
    pos=start('Add')
    arr=[unit,pos]; f=pair(pos)
    for i in range(2,256):
        arr.append(times(m,pair(arr[-1]),f,480))
    tails={0:unit}
    for sign,x in ((1,pos),(-1,start('Sub'))):
        for _ in range(8):
            y=pair(x); x=times(m,y,y,480)
        y=pair(x); tails[sign]=x
        for j in range(2,9):
            x=times(m,pair(x),y,480); tails[sign*j]=x
    arr.extend(tails[i] for i in range(-8,9))
    zz=[m('RShift',x,144).to_bytes(103,'little') for x in arr]
    body=b''.join(x[:83] for x in zz)+b''.join(x[83:] for x in zz)
    fixed=[m('Sub',m('LShift',1,408),1),m('LShift',1,176),m('LShift',1,177),
           m('LShift',1,214),m('USub',1<<214)]
    return body,dict(credits=m.cost,ops=m.counts,width=m.wide,mult=m.mul,rom_bytes=len(body),
                     constants=sum((abs(k).bit_length()+7)//8 for k in fixed),
                     sha256=hashlib.sha256(body).hexdigest())
def audit_bank():
    # Offline referee, not used in the reader.
    body,_=bank()
    for i,h in enumerate(list(range(256))+[256*j for j in range(-8,9)]):
        u=Fraction(1); t=u
        for k in range(1,226):
            t=t*Fraction(h,512*k)
            if k<225:u+=t
        a,b=(int((u+s*2*abs(t))*(1<<816)) for s in (-1,1))
        w=int.from_bytes(body[i*83:i*83+83]+body[273*83+i*20:273*83+i*20+20],'little')
        check(a==b==w)
class ROM:
    def __init__(self,m):
        self.m=m; self.image=bank()[0]
        self.cache={};self.ext=set();self.read=0
    def lookup(self,i):
        check(0<=i<273)
        if i not in self.cache:
            self.m.charge('rom'); self.read+=83
            if i//4 not in self.ext:
                self.m.charge('rom'); self.read+=80 if i//4<68 else 20
                self.ext.add(i//4)
            h=self.image[i*83:i*83+83]+self.image[273*83+i*20:273*83+i*20+20]
            self.cache[i]=int.from_bytes(h[51:],'little'),int.from_bytes(h[:51],'little')
        return self.cache[i]

def prepare(raw):
    # Fixed-field wire checks and indexing are structural. Check all signed
    # tick ranges and zero padding even on rejection. Use axis occupancy bitmaps.
    check(len(raw)==20480 and not any(raw[14336:]))
    m=Meter(1400000)
    seen=[[],[]]; rows=[]
    for i in range(2048):
        row=int.from_bytes(raw[7*i:7*i+7],'little')
        check(row<1<<54)
        a=tuple(((row>>9*j)&511)-128 for j in range(6))
        check(all(v<=128 for v in a))
        rows.append(a)
        for k in range(2):
            if len(seen[k])<=4:
                found=False
                for x in seen[k]:
                    if m('Eq',x,a[k]):
                        found=True;break
                if not found:seen[k].append(a[k])
    def ret(packet=b''):
        return packet,dict(setup=m.cost,setup_ops=m.counts,active=bool(packet),raw_bytes=20480,
             wire_sha256=hashlib.sha256(raw).hexdigest(),packet_sha256=hashlib.sha256(packet).hexdigest(),
             bytes=len(packet),records=(len(packet)+511)//512,width=m.wide,mult=m.mul)
    axis=next((k for k in range(2) if m('Eq',len(seen[k]),4)),None)
    if axis is None:return ret()
    tables={x:{} for x in seen[axis]}
    for r in rows:
        a=tables[r[axis]].setdefault(r[1-axis],[0]*5)
        for l,b in enumerate((1,*r[2:])):a[l]=m('Add',a[l],b)
    ids=[]; profiles=[]; shifts=[]
    for k,t in tables.items():
        if not m('Eq',len(t),256):return ret()
        dx=0 if -128 in t else 1
        v=[t.get(j+dx) for j in range(-128,128)]
        if None in v:return ret()
        shifts.append((k,dx))
        for col in zip(*v):
            if any(m('Gt',m('abs',x),32767) for x in col):return ret()
            ix=None
            for j,p in enumerate(profiles):
                if all(m('Eq',x,y) for x,y in zip(col,p)):
                    ix=j;break
            if ix is None:
                if m('GtE',len(profiles),9):return ret()
                ix=len(profiles); profiles.append(col)
            ids.append(ix)
    head=bytes((axis,len(profiles)))+b''.join(k.to_bytes(2,'little',signed=True)+bytes((dx,)) for k,dx in shifts)+bytes(ids)
    return ret(head.ljust(64,b'\0')+b''.join(x.to_bytes(2,'little',signed=True) for p in profiles for x in p))

def parse(packet):
    axis,n=packet[:2]
    check(axis in [0,1] and 1<=n<=9 and len(packet)==64+n*512)
    shifts=[(int.from_bytes(packet[k:k+2],'little',signed=True),packet[k+2]) for k in range(2,14,3)]
    ids=list(packet[14:34]); check(max(ids)<n)
    rows=[tuple(int.from_bytes(packet[j:j+2],'little',signed=True) for j in range(i,i+512,2))
          for i in range(64,len(packet),512)]
    return axis,shifts,ids,rows

def sums(m,rom,packet,a,b):
    axis,shifts,ids,P=parse(packet)
    v,u=(a,b) if axis==0 else (b,a)
    n=len(P)
    # Evaluate each distinct long-axis profile once.
    coeff=[0]*n
    def flush(high,low,j):
        d=rom.lookup(j+264)
        for i in range(n):
            coeff[i]=m('Add',coeff[i],times(m,(high[i],low[i]),d))
    cur=None
    for x,col in enumerate(zip(*P),-128):
        tick=m('Mult',x,u)
        j=m('RShift',tick,8)
        a0,b0=rom.lookup(m('BitAnd',tick,255))
        if cur is None or m('NotEq',j,cur):
            if cur is not None:flush(hi,lo,cur)
            cur=j;hi=[0]*n;lo=[0]*n
        for i,c in enumerate(col):
            hi[i]=m('Add',hi[i],m('Mult',a0,c))
            lo[i]=m('Add',lo[i],m('Mult',b0,c))
    flush(hi,lo,cur)
    vals=[0]*5
    for k,(j,dx) in enumerate(shifts):
        tick=m('Add',m('Mult',v,j),m('Mult',u,dx))
        hh=rom.lookup(m('RShift',tick,8)+264)
        ll=rom.lookup(m('BitAnd',tick,255))
        d=limbs(m,times(m,hh,ll))
        for l in range(5):
            h=limbs(m,coeff[ids[5*k+l]])
            vals[l]=m('Add',vals[l],times(m,h,d))
    return vals


def gate(m,vals):
    D,*V=vals
    words=[];risk=0;peak=0;chunks=[];dh=limbs(m,D)
    for j,v in enumerate(V):
        p=m('LShift',m('abs',v),126)
        peak=m('max',peak,p)
        n=m('FloorDiv',p,D)
        h=m('max',0,m('Sub',m('bit_length',n),8))
        r=m('RShift',n,h)
        step=m('LShift',D,h)
        k=m('LShift',m('Add',m('LShift',m('Mult',dh[0],r),408),m('Mult',dh[1],r)),h)
        gap=m('Sub',m('LShift',m('Sub',p,k),1),step)
        if m('LtE',p,1<<176) or m('LtE',m('abs',gap),1<<177):risk|=1<<j
        if m('Gt',gap,0) or (m('Eq',gap,0) and m('BitAnd',r,1)):
            r=m('Add',r,1)
            k=m('Add',k,step)
        word=m('Add',m('LShift',h,7),r)
        words.append(m('Add',32768,word) if m('Lt',v,0) else word)
        chunks.append((p,k))
    if m('GtE',peak,m('Sub',m('LShift',D,4),D)):
        return 'YES',tuple(words),risk
    if risk:return 'HOLD',(),risk
    total=0
    for p,k in chunks:
        e=m('Sub',p,k)
        diff=m('Add',m('LShift',e,3),m('LShift',e,1))
        total=m('Add',total,times(m,limbs(m,m('Sub',diff,p)),limbs(m,m('Add',diff,p))))
    if m('LtE',total,-(1<<214)):return 'YES',tuple(words),0
    if m('GtE',total,1<<214):return 'IMPOSSIBLE',(),0
    return 'HOLD',(),0


def ask(packet,a,b,cap=CAP):
    check(type(a)==type(b)==type(cap)==int and 0<=cap<=CAP and 1<=abs(a)+abs(b)<=16)
    m=Meter(cap);rom=ROM(m)
    try:
        vals=sums(m,rom,packet,a,b)
        y,w,risk=gate(m,vals)
        done=True
    except Stop:
        y,w,risk='HOLD',(),15
        done=False
    return dict(y=y,words=' '.join(f'{k:04x}' for k in w),cost=m.cost,ops=m.counts,
                width=m.wide,mult=m.mul,reads=rom.read,visits=(len(packet)+511)//512,done=done,risk=risk)

