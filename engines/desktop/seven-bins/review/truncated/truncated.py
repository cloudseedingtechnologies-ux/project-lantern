"""Offline lossless 16,445-byte frames, one rank or two shorter ranks.
The marker separates these two variants only. Always require an external format tag.
"""
from pathlib import Path
from math import comb, factorial, exp, lgamma, log
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"theory"))
from packed_bank import expand,need

SIZE=16445
SINGLE='single'
SPLIT='split'
LOW=278
MASK=(1<<LOW)-1
PER=factorial(64)
HEAD=492
ORD=259
START=HEAD+ORD+126
MARK=128
GROUP=227
# (highest count, bits after prefix). First five prefixes are 1, 01, ... in wire order.
CLASSES=((65536,7),(65408,7),(65280,8),(65024,9),(64512,10),(63488,16))
CENTER=28672
LIMIT=36864

def order(ids):
    rem=(1<<64)-1
    code=0
    for k,i in enumerate(ids):
        bit=1<<i
        code=code*(64-k)+((bit-1)&rem).bit_count()
        rem ^= bit
    return code

def restore(code):
    digits=[]
    for i in range(1,65):
        code,d=divmod(code,i)
        digits.append(d)
    remain=list(range(64))
    return [remain.pop(x) for x in reversed(digits)]

def rank(parts):
    # Colex rank of cumulative sums shifted by 0,1,... . Reuse adjacent binomials.
    h=-1
    w=1
    r=0
    for k,v in enumerate(parts,1):
        h+=v+1
        if v==0:
            w=w*h//k
        else:
            w=comb(h,k)
        r+=w
    return r

def guess(n,k,upper):
    # No floating comparison can certify a digit. Seed the exact bracket search only.
    rhs=log(n)+lgamma(k+1)
    x=max(k,exp(rhs/k)+(k-1)*0.5)
    for _ in range(3):
        slope=log((x+0.5)/(x-k+0.5))
        x=max(k,min(upper-1,x+(rhs-lgamma(x+1)+lgamma(x-k+1))/slope))
    return min(upper-1,max(k,int(x)))

def digit(n,k,upper):
    if k==1:
        need(n<upper,'last rank')
        return n,n
    h=guess(n,k,upper)
    w=comb(h,k)
    for _ in range(3):
        if w>n:
            w=w*(h-k)//h
            h-=1
        elif h+1==upper or w*(h+1)>(h+1-k)*n:
            return h,w
        else:
            h+=1
            w=w*h//(h-k)
    lo,hi=k-1,upper
    while hi>lo+1:
        t=(hi+lo)//2
        if comb(t,k)<=n:lo=t
        else:hi=t
    return lo,comb(lo,k)

def unrank(code,cap,k=455):
    upper=cap+k
    limit=comb(upper,k)
    need(0<=code<limit,'rank range')
    values=[0]*k
    last=0
    for i in range(k,0,-1):
        if code==0:break
        # For adjacent positions C(h-1,i) = C(h,i+1)*(i+1)/h.
        if last and (adj:=last*(i+1)//upper)<=code:
            h,last=upper-1,adj
        else:
            h,last=digit(code,i,upper)
        values[i-1]=h-i+1
        code-=last
        upper=h
    need(code==0,'rank residue')
    for i in range(k-1,0,-1):values[i]-=values[i-1]
    return values

def count_header(n):
    for j,(top,bits) in enumerate(CLASSES):
        if j==5:return n<<5,21
        if top-n<(1<<bits):return (1<<j)|((top-n)<<(j+1)),j+1+bits
    raise ArithmeticError('count')

def parse_count(x):
    for j,(top,bits) in enumerate(CLASSES):
        if j==5:
            n=(x>>5)&65535
            need(n<=top,'count')
            return n,21
        if x&(1<<j):
            return top-((x>>(j+1))&((1<<bits)-1)),j+1+bits
    raise ArithmeticError('count')

def head(count,status,parts,mode):
    if mode==SINGLE:
        if count>64512:
            word=1|(status<<1)|((count-64513)<<9)
            pos=19
        else:
            word=(count<<9)|(status<<1)
            pos=25
        word|=rank(parts)<<pos
        need(word.bit_length()<=3935,'one-rank width')
        return word.to_bytes(HEAD,'little')
    need(mode==SPLIT,'unknown layout')
    bits,pos=count_header(count)
    bits=(bits<<8)|status
    pos+=8
    t=sum(parts[:GROUP])
    if CENTER<=t<LIMIT:
        bits|=(t-CENTER)<<(pos+1)
        pos+=14
    else:
        bits|=(1|(t<<1))<<pos
        pos+=18
    first=rank(parts[:GROUP-1])
    first_bits=(comb(t+GROUP-1,GROUP-1)-1).bit_length()
    left=bits|(first<<pos)
    right=rank(parts[GROUP:])
    total=pos+first_bits
    need(total+right.bit_length()<=3935,'split rank width')
    ix,sh=divmod(total,8)
    b=bytearray(left.to_bytes(ix+1,'little'))
    hi=(right<<sh).to_bytes(HEAD-ix,'little')
    b[ix]|=hi[0]
    b.extend(hi[1:])
    b[-1]|=MARK
    return b

def parse_head(h,mode=None):
    split=h[-1]&MARK
    need(mode is None or mode==(SPLIT if split else SINGLE),'wrong frame variant')
    if not split:
        word=int.from_bytes(h,'little')
        status=(word>>1)&255
        if word&1:
            n=64513+((word>>9)&1023)
            pos=19
        else:
            n=(word>>9)&65535
            pos=25
            need(n<=64512,'count')
        return n,status,unrank(word>>pos,n)
    status=h[0]
    x=int.from_bytes(h[1:7],'little')
    n,pos=parse_count(x)
    if x&(1<<pos):
        t=(x>>(pos+1))&131071
        need(t<=n and not CENTER<=t<LIMIT,'t range')
        pos+=18
    else:
        t=CENTER+((x>>(pos+1))&8191)
        need(t<=n,'t exceeds count')
        pos+=14
    pos+=8
    width=(comb(t+GROUP-1,GROUP-1)-1).bit_length()
    total=pos+width
    left=(int.from_bytes(h[:(total+7)//8],'little')>>pos)&((1<<width)-1)
    cap=n-t
    top=(comb(cap+228,228)-1).bit_length()
    # The second rank may begin thousands of bits below the marker. Inspect only
    # its true width. Reject all higher padding, avoiding any large frame integer.
    first=total//8
    end=total+top
    stop=(end+7)//8
    need(end<=3935,'second width')
    h=bytearray(h)
    h[-1]^=MARK
    need(not any(h[stop:]),'padding')
    right=int.from_bytes(h[first:stop],'little')>>(total&7)
    a=unrank(left,t,GROUP-1)
    b=unrank(right,cap,228)
    return n,status,a+[t-sum(a)]+b

def pack(state,mode=SPLIT):
    masses,offsets=expand(state)
    n,status,rows=state
    buf=bytearray(SIZE)
    p=0
    gaps=[]
    loc=START
    for j,row in enumerate(rows):
        d=masses[j]
        at=HEAD+ORD+18*j
        buf[at:at+18]=(d&((1<<144)-1)).to_bytes(18,'little')
        vals=[v+offsets[j] for v in row[1:]]
        hi=[v>>LOW for v in vals]
        ids=sorted(range(64),key=hi.__getitem__)
        p=p*PER+order(ids)
        prev=0
        for i in ids:
            gaps.append(hi[i]-prev)
            prev=hi[i]
        gaps.append((d>>144)-prev)
        for k in range(0,64,8):
            chunk=0
            for i in range(k+7,k-1,-1):
                chunk=(chunk<<LOW)|(vals[i]&MASK)
            buf[loc:loc+LOW]=chunk.to_bytes(LOW,'little')
            loc+=LOW
    need(loc==SIZE,'offsets')
    buf[:HEAD]=head(n,status,gaps,mode)
    buf[HEAD:HEAD+ORD]=p.to_bytes(ORD,'little')
    return bytes(buf)

def unpack(buf,mode=None):
    need(type(buf) is bytes and len(buf)==SIZE,'frame')
    n,status,gaps=parse_head(buf[:HEAD],mode)
    p=int.from_bytes(buf[HEAD:HEAD+ORD],'little')
    rows=[]
    for j in range(6,-1,-1):
        p,code=divmod(p,PER)
        ids=restore(code)
        block=gaps[65*j:65*(j+1)]
        at=HEAD+ORD+18*j
        d=(sum(block)<<144)|int.from_bytes(buf[at:at+18],'little')
        hi=[0]*64
        v=0
        last=-1
        for i,step in zip(ids,block[:64],strict=True):
            need(step>0 or i>last,'order of ties')
            v+=step
            hi[i]=v
            last=i
        values=[]
        for k in range(0,64,8):
            at=START+(j*8+k//8)*LOW
            chunk=int.from_bytes(buf[at:at+LOW],'little')
            for i in range(k,k+8):
                values.append(((hi[i]<<LOW)|(chunk&MASK))-(d<<133))
                chunk>>=LOW
        rows.append((d,*values))
    need(p==0,'permutation rank')
    state=n,status,tuple(reversed(rows))
    expand(state)
    return state
