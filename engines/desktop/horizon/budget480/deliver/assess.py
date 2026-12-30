"""Independent design checks for single-stage projected signed attention. Standard library CPU only."""
from pathlib import Path
from math import comb
from itertools import product
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from runpy import run_path
import json

def need(b,k):
    if not b:raise ArithmeticError(k)

PINS={'orbit9/powers.py':'583a538544a4c398390b1688d90f9a05a9b6db4e6bf8c061b7cc93b479fdc8f5',
      'demand6/charge_gate.py':'adb77d169b8234faecee1ed91d7c33cdc39b6101ce92c46ae1cda0c985b40b66'}
D=Path(__file__).resolve().parent
root=next(p for p in (D.parent,D.parent.parent) if all((p/k).is_file()for k in PINS))
for k,h in PINS.items():need(sha256((root/k).read_bytes()).hexdigest()==h,k)
powers=run_path(str(root/'orbit9/powers.py'))
Meter,Stop=powers['Meter'],powers['Stop']
RAW,init=powers['build']()
BANK=RAW[:10965]
U=1<<1024
CAP=24576

@lru_cache(maxsize=None)
def enclosure(s):
    # exp(s/512) = exp((s/16)/512)^16. Signed interval by Horner and a tail.
    # Each remaining term has ratio below 1/2, then repeated squaring rounds outward.
    n=d=1
    for j in range(135,0,-1):
        d*=8192*j
        n=d+s*n
    n*=8192*136
    d*=8192*136
    delta=2*abs(s)**136
    l=(n-delta)*U//d
    h=((n+delta)*U+d-1)//d
    for _ in range(4):
        l=l*l//U
        h=(h*h+U-1)//U
    need(0<l<=h,'interval')
    return l,h

def rom_table(q):
    table=[]
    for i in range(129):
        s=(i-32)*64 if i<65 else i-65
        low=BANK[129*83+2*i:129*83+2*i+2]
        high=BANK[83*i:83*(i+1)]
        v=int.from_bytes(low+high,'little')
        l,h=enclosure(s)
        need((l<<672)//U==v==(h<<672)//U,('original floor',s))
        f=v>>(672-q)
        need((l<<q)//U==f==(h<<q)//U,('new floor',q,s))
        if q==480:need(f==int.from_bytes(high[22:],'little'),'slice')
        table.append(f)
    return table

def wt(op,s,table,q):
    a=table[32+op('RShift',s,6)]
    b=table[65+op('BitAnd',s,63)]
    return op('RShift',op('Mult',a,b),q)

def grid(q,f):
    table=rom_table(q)
    peak=mx=prod=0
    hi=(-1,0)
    digest=sha256()
    for s in range(-2048,2049):
        m=Meter(9)
        v=wt(m.op,s,table,q)
        l,h=enclosure(s)
        need(v>0 and v*U<=(l<<q),'lower')
        upper=(1<<q)-v*U//h
        hi=max(hi,(upper,s))
        peak=max(m.credits,peak)
        mx=max(m.width,mx)
        prod=max(m.mul_width,prod)
        digest.update(v.to_bytes((q+13)//8,'little'))
    need(hi[0]<=111 and (111<<(132+f))<(1<<q)-111,'ratio error')
    return dict(points=4097,q=q,f_limit=f,ceil_loss=hi[0],example_score=hi[1],
        price=peak,max_result=mx,max_operand=prod,weight_sha256=digest.hexdigest())

def pack(sites):
    # 16-bit site count and 34 descriptive bits per site followed by four signed fields.
    need(1<=len(sites)<=1023 and sum(g[2]for g in sites)==2048,'sites')
    out=bytearray(len(sites).to_bytes(2,'little'))
    buf=at=0
    for x,y,c,*v in sites:
        need(abs(x)<=128 and abs(y)<=128 and c>=1 and len(v)==4 and max(map(abs,v))<=128*c,'site')
        t=c.bit_length()-1
        bits=9+t
        code=(x&511)|((y&511)<<9)|(c<<18)|(t<<30)
        for j,z in enumerate(v):code|=(z&((1<<bits)-1))<<(34+j*bits)
        buf|=code<<at
        at+=34+4*bits
        k=at//8
        out.extend((buf&((1<<(k*8))-1)).to_bytes(k,'little'))
        buf>>=k*8
        at-=k*8
    if at:out.append(buf)
    return bytes(out)

def decode(buf):
    # Freeze twelve record layouts by t. Only numerical payloads feed the query.
    count=int.from_bytes(buf[:2],'little')
    need(1<=count<=1023,'header')
    offset=2
    acc=n=0
    def take(w,signed):
        nonlocal offset,acc,n
        while n<w:
            need(offset<len(buf),'truncated')
            acc|=buf[offset]<<n
            offset+=1
            n+=8
        value=acc&((1<<w)-1)
        acc>>=w
        n-=w
        return value-(1<<w) if signed and value>>(w-1) else value
    out=[]
    for _ in range(count):
        x=take(9,True)
        y=take(9,True)
        c=take(12,False)
        t=take(4,False)
        need(c>0 and c.bit_length()==t+1,'format')
        out.append((x,y,c,*(take(9+t,True)for _ in range(4))))
    need(acc==0 and offset==len(buf) and pack(out)==buf,'noncanonical')
    return out

def worst(j):
    # Tight upper envelope of sum floor(log2 c) by integer powers of two.
    k=(2048//j).bit_length()-1
    e=(2048>>k)-j
    high=[2<<k]*e+[1<<k]*(j-e)
    high[-1]+=2048-sum(high)
    need(sum(c.bit_length()-1 for c in high)==j*k+e,'envelope')
    return high

def lengths():
    numbers=[]
    for j in range(1,1024):
        values=worst(j)
        t=sum(c.bit_length()-1 for c in values)
        n=(16+70*j+4*t+7)//8
        numbers.append((j,n,t))
        need(t<=1024,'at most half rows')
    for j in (1,2,3,4,11,31,73,128,257,381,558,559,697,790,818,819,970,1023):
        sites=[(i//257-128,i%257-128,c,-128*c,128*c,c,0) for i,c in enumerate(worst(j))]
        buf=pack(sites)
        need(len(buf)==numbers[j-1][1] and sites==decode(buf),'packet')
        for broken in (buf[:-1],buf+b'\0',buf[:5]+bytes([buf[5]^64])+buf[6:]):
            try:decode(broken)
            except ArithmeticError:pass
            else:raise ArithmeticError('altered packet')
    return dict(largest=max(j for j,n,_ in numbers if n<=7680),
        checks=1023,roundtrips=18,invalid=54,
        envelope=[dict(J=j,P=j,max_bytes=n,pages=(n+511)//512,extra_widths=t,
            scratch=49164+2*j+4096+7869,first_hit=11*j+19*j+859,always_test=11*j+23*j+855)
            for j,n,t in numbers if j in (381,558,697,698,790,791,818,819)])

def signed_ratio(op,n,d,f):
    top=op('LShift',n,f+126)
    q=op('FloorDiv',top,d)
    r=op('Sub',top,op('Mult',q,d))
    if op('NotEq',r,0) and op('Eq',op('BitAnd',q,1),0):q=op('Add',q,1)
    return q

def gate(op,centers,f):
    # Include the optional contact detector on all lanes, even for a single pass.
    K=1<<f
    x=[op('abs',a)for a in centers]
    peak=op('max',*x)
    big=op('GtE',peak,15*K)
    if not big and op('LtE',op('Add',peak,2),K//2):return 'IMPOSSIBLE',[],'tiny'
    words=[]
    left=right=0
    terms=[]
    for mag,c in zip(x,centers):
        if big:
            b=op('max',0,op('Sub',op('bit_length',mag),f+8))
            shift=op('Add',f,b)
            stride=op('LShift',1,shift)
        else:shift=f;stride=K
        k=op('RShift',mag,shift)
        rem=op('LShift',op('Sub',mag,op('LShift',k,shift)),1)
        _=op('LtE',mag,1) or op('LtE',op('abs',op('Sub',rem,stride)),2)
        if op('Gt',rem,stride) or (op('Eq',rem,stride) and op('NotEq',op('BitAnd',k,1),0)):k=op('Add',k,1)
        word=op('Add',op('LShift',b,7),k) if big else k
        if op('Lt',c,0):word=op('Add',word,32768)
        words.append(word)
        if big:continue
        terms.append((mag,op('LShift',k,f)))
        a=op('Sub',op('Mult',99,mag),op('LShift',op('Mult',100,k),f))
        b=op('Add',op('abs',a),198)
        left=op('Add',left,op('Mult',b,b))
        right=op('Add',right,op('Mult',100,op('Mult',k,k)))
    if big:return 'YES',words,'ordinary'
    if op('LtE',left,op('LShift',right,2*f)):return 'YES',words,'small'
    left=right=0
    for mag,z in terms:
        a=op('Mult',10,op('max',0,op('Sub',op('abs',op('Sub',mag,z)),2)))
        left=op('Add',left,op('Mult',a,a))
        b=op('Add',mag,2)
        right=op('Add',right,op('Mult',b,b))
    if op('Gt',left,right):return 'IMPOSSIBLE',[],'strict'
    return 'HOLD',[],'overlap'

def query(sites,a,b,q,f,mode,table,cap):
    m=Meter(cap)
    op=m.op
    cache={}
    class Active:
        def __getitem__(self,i):
            if i not in cache:
                m.debit('rom')
                cache[i]=table[i]
            return cache[i]
    groups={}
    try:
        for x,y,*v in sites:
            s=op('Add',op('Mult',a,x),op('Mult',b,y))
            if op('Eq',groups[s][0] if s in groups else 0,0):groups[s]=v
            else:groups[s]=[op('Add',i,k)for i,k in zip(v,groups[s])]
        j,p=len(sites),len(groups)
        need(m.credits==11*j-5*p,'projection')
        t=[0]*5
        hit=[True]+[False]*4
        for score,co in groups.items():
            w=wt(op,score,Active(),q)
            for i,x in enumerate(co):
                if i and (mode=='always' or not hit[i]):
                    if op('Eq',x,0):continue
                    hit[i]=True
                t[i]=op('Add',t[i],op('Mult',w,x))
        need(m.credits<=11*j+(19*p+4 if mode=='first'else 23*p)+4*len(cache),'dots')
        before=m.credits
        mu=[]
        for x in t[1:]:
            mu.append(signed_ratio(op,x,t[0],f))
            need(abs((x<<(f+126))-mu[-1]*t[0])<t[0],'jam')
        need(m.credits-before<=88,'centers')
        before=m.credits
        result=gate(op,mu,f) if any(hit[1:]) else ('YES',[0]*4,'zero')
        need(m.credits-before<=245,'gate')
        return dict(outcome=result[0],route=result[2],words=result[1],J=j,P=p,Q=q,F=f,mode=mode,
            hits=hit[1:],cache=len(cache),fee=m.credits,peak=m.width,mul=m.mul_width,centers=mu)
    except Stop:return dict(outcome='HOLD',route='cap',words=[],fee=m.credits)

