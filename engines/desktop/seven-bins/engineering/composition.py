"""Offline lossless 16,445-byte bank frame. CPU proof of construction, variable cost.
Sort high digits, record permutations, concatenate differences as one composition.
Python uses wide arbitrary-precision integers for this codec, outside the online verifier.
"""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"theory"))
from packed_bank import expand,need
RAD=134
U=1<<133
WIDTH=64
RANKS=455
SIZE=16445
PERM=math.factorial(WIDTH)
FACT=math.factorial(RANKS)
CUTOFF=64512
PERM_BITS=(PERM**7-1).bit_length()
def lowbits(x,n):
    return x&((1<<n)-1)
def product(a,k):
    """a(a-1)...(a-k+1), balanced multiplication of nonnegative terms."""
    if a<k:
        return 0
    if k<10:
        return math.prod(range(a-k+1,a+1))
    h=k>>1
    return product(a,h)*product(a-h,k-h)
def rank(parts):
    i=z=n=0
    for q in parts:
        i+=1
        z+=q
        n=n*i+product(z+i-1,i)
    h,r=divmod(n,FACT)
    need(i==RANKS and r==0,"rank")
    return h

def choose_digit(n,k,upper):
    """Largest a < upper with falling(a,k) <= n. All decisions use exact integers.
    A floating estimate only initializes the search. Exact fallback is always available.
    """
    if n==0:
        return k-1,0
    if k==1:
        need(n<upper,"range")
        return n,n
    b=n.bit_length()
    shift,r=divmod(b,k)
    length=min(53,b)
    top=(n>>(b-length))/float(1<<length)
    x=max(1,int(math.ldexp(2.0**((r+math.log2(top))/k),shift)))
    for _ in range(2):
        x=((k-1)*x+n//pow(x,k-1))//k
    a=min(upper-1,max(k-1,x+((k-1)>>1)))
    w=product(a,k)
    for _ in range(3):
        if w>n:
            w=w*(a-k)//a
            a-=1
        elif a+1==upper or (a>=k and (a+1)*w>(a+1-k)*n):
            return a,w
        elif a<k:
            w=math.factorial(k)
            a=k
        else:
            w=w*(a+1)//(a+1-k)
            a+=1
    # Monotone exact fallback even for a very poor initial approximation.
    lo,hi=k-1,upper
    while hi-lo>1:
        mid=(lo+hi)//2
        if product(mid,k)<=n:
            lo=mid
        else:
            hi=mid
    return lo,product(lo,k)

def unrank(code,cap):
    need(0<=code<math.comb(cap+RANKS,RANKS),"composition range")
    n=code*FACT
    upper=cap+RANKS
    digits=[0]*RANKS
    for i in range(RANKS,0,-1):
        if not n:
            break
        a,w=choose_digit(n,i,upper)
        n,r=divmod(n-w,i)
        need(r==0 and n>=0 and i-1<=a<upper,"falling product")
        digits[i-1]=a-i+1
        upper=a
    need(n==0,"rank drain")
    return [q-x for q,x in zip(digits,[0]+digits[:-1])]

def order_code(ids):
    seq=list(range(WIDTH))
    val=0
    for i in ids:
        val=val*len(seq)+seq.index(i)
        seq.remove(i)
    return val
def restore(num):
    indices=[]
    for d in range(1,WIDTH+1):
        num,a=divmod(num,d)
        indices.append(a)
    need(num==0,"permutation")
    seq=list(range(WIDTH))
    return [seq.pop(i) for i in reversed(indices)]

def pack(state):
    ds,_=expand(state)
    count,status,bins=state
    if count>CUTOFF:
        base=1|(status<<1)|((count-1-CUTOFF)<<9)
        pos=19
    else:
        base=(status<<1)|(count<<9)
        pos=25
    perm=0
    parts=[]
    lows=0
    for j,row in enumerate(bins):
        src=[x+(ds[j]<<133) for x in row[1:]]
        hi=[x>>RAD for x in src]
        for k,x in enumerate(src):
            lows|=lowbits(x,RAD)<<(RAD*(j*64+k))
        ids=sorted(range(64),key=hi.__getitem__)
        perm=perm*PERM+order_code(ids)
        prev=0
        for i in ids:
            parts.append(hi[i]-prev)
            prev=hi[i]
        parts.append(ds[j]-prev)
    val=base|(lows<<pos)|(perm<<(pos+RAD*448))|(rank(parts)<<(pos+RAD*448+PERM_BITS))
    need(val.bit_length()<=SIZE*8,"storage bound")
    return val.to_bytes(SIZE,"little")

def unpack(buf):
    need(type(buf) is bytes and len(buf)==SIZE,"frame")
    x=int.from_bytes(buf,"little")
    status=lowbits(x>>1,8)
    if x&1:
        pos=19
        count=lowbits(x>>9,10)+CUTOFF+1
    else:
        pos=25
        count=lowbits(x>>9,16)
        need(count<=CUTOFF,"count")
    lo=x>>pos
    code=lo>>(RAD*448)
    p=lowbits(code,PERM_BITS)
    parts=unrank(code>>PERM_BITS,count<<144)
    bins=[]
    for j in range(6,-1,-1):
        p,q=divmod(p,PERM)
        ids=restore(q)
        block=parts[65*j:65*(j+1)]
        D=sum(block)
        v=[0]*65
        v[0]=D
        prev=0
        k=-1
        for i,step in zip(ids,block[:64],strict=True):
            need(step>0 or k<i,"noncanonical tie permutation")
            k=i
            prev+=step
            v[i+1]=((prev<<RAD)|lowbits(lo>>(RAD*(64*j+i)),RAD))-(D<<133)
        bins.append(tuple(v))
    need(p==0,"permutation rank")
    result=count,status,tuple(reversed(bins))
    expand(result)
    return result
