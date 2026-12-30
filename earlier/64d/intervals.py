"""Offline reference for actual real-valued softmax on BF16 K,V and binary32 Q.
Exact Python integers throughout. No calls to a floating-point exponential.
"""
from geometry import S, magnitude, decode
from struct import pack,unpack
from functools import lru_cache

QB=149
B=104
ONE=1<<B
def ceildiv(a,b):
    return -((-a)//b)

def expbound(x):
    """Scaled interval for exp(-x/2^282), x a nonnegative integer."""
    if x<0:
        raise ValueError("common shift")
    if x==0:
        return ONE,ONE
    scale=QB+133
    if x>=128<<scale:
        return 0,1  # e>2
    # Reduce to [0,1/8]. Alternating partial sums 25 and 26 give a bracket.
    k=max(0,x.bit_length()-scale+3)
    grid=1<<164
    base=1<<(scale+k)
    tl=tu=lo=hi=grid
    for n in range(1,27):
        tl=(tl*x)//(n*base)
        tu=ceildiv(tu*x,n*base)
        if n%2:
            lo-=tu
            hi-=tl
        else:
            if n<26:
                lo+=tl
            hi+=tu
    if not 0<=lo<=hi:
        raise ArithmeticError("Taylor bounds")
    for _ in range(k):
        lo=lo*lo//grid
        hi=ceildiv(hi*hi,grid)
    return lo*ONE//grid, min(ONE,ceildiv(hi*ONE,grid))

def binary32(x):
    a,b=float(x).as_integer_ratio()
    v,r=divmod(a<<QB,b)
    if r:raise ValueError("query must fit the input grid")
    return v

def bfcodes(rows):
    def word(x):
        v=unpack('<I',pack('<f',x))[0]
        if v&65535 or (v&0x7f800000)==0x7f800000:
            raise ValueError("input must be finite BF16")
        return v>>16
    return [[word(x) for x in row] for row in rows]

def getw(K,q):
    q=list(map(binary32,q))
    if len(q)!=64 or not all(len(row)==64 for row in K):
        raise ValueError('dimensions')
    scores=[sum(x*y for x,y in zip(r,q)) for r in K]
    peak=max(scores)
    pairs=[expbound(peak-a) for a in scores]
    lo,hi=map(list,zip(*pairs))
    if sum(lo)<ONE or min(b-a for a,b in pairs)<0:
        raise ArithmeticError('normalizer')
    return lo,hi

def seal(words,extrema):
    """Offline page setup. Return visible metadata and storage words separately."""
    if len(words)!=128 or any(len(r)!=64 for r in words):
        raise ValueError("page shape")
    top=max((u>>7)&255 for r in words for u in r)
    codes=[]; exceptions={}
    for i,r in enumerate(words):
        out=[]
        for j,v in enumerate(r):
            delta=top-((v>>7)&255)
            c=(v&0x8000)|((delta&7)<<12)|((delta&8)<<8)|((v&127)<<4)|(delta>>4)
            if c&15:
                exceptions[i*64+j]=c&15
            out.append(c)
        codes.append(out)
    if len(exceptions)>8:
        exceptions=None
    cols=[list(map(decode,x)) for x in zip(*words)]
    totals=tuple(sum(x) for x in cols)
    # Restriction of this replay. Every mean AND the sequential binary64 sum
    # must be exact for the raw-mean header. Otherwise reject the input.
    for col,total in zip(cols,totals):
        s=0.
        for v in col:
            s+=v/S
        if (s/128)*(128*S)!=total:
            raise ArithmeticError("mean header needs an outward error allowance")
    cap=magnitude(128*top+127)
    ranges=tuple((min(x),max(x)) if extrema else (-cap,cap) for x in cols)
    return (top,exceptions,totals,ranges),codes

@lru_cache(maxsize=300000)
def limits(top,level,prefix,high):
    """Envelope over all completions of a revealed sign/exponent/mantissa prefix."""
    if level not in (4,8,12,16):
        raise ValueError('bad level')
    q=prefix<<(16-level)
    low=(q>>12)&7
    if level>=8: low|=(q>>8)&8
    step=8 if level==4 else 16
    if level==16:
        high=q&15
    start=16*high+low if high is not None else low
    if start>top:
        raise ArithmeticError("invalid exponent")
    end=start+((top-start)//step)*step if high is None else start+(8 if level==4 and start+8<=top else 0)
    m=(q>>4)&127
    mask=(1<<min(7,max(0,12-level)))-1
    left=magnitude((top-end)*128+m)
    right=magnitude((top-start)*128+m+mask)
    return (-right,-left) if q&32768 else (left,right)

def visible(meta,lev,prefix):
    top,exc,totals,ranges=meta
    if lev==0:
        if prefix is not None: raise ValueError('unread values')
        return tuple(([l]*128,[u]*128) for l,u in ranges)
    result=[]
    for j,(col,(a,b)) in enumerate(zip(zip(*prefix),ranges)):
        pairs=[limits(top,lev,v,None if exc is None else exc.get(64*i+j,0)) for i,v in enumerate(col)]
        L=[max(a,l) for l,h in pairs]
        H=[min(b,h) for l,h in pairs]
        if any(l>h for l,h in zip(L,H)):raise ArithmeticError("empty interval")
        result.append((L,H))
    return tuple(result)

def capped(weights,order,room,avail):
    """Min or max of a linear form at fixed sum and coordinate caps."""
    gain=0
    for i in order:
        x=min(room,avail[i]); room-=x
        gain+=x*weights[i]
        if not room:break
    if room: raise ArithmeticError("inconsistent sum")
    return gain

def contrib(vis,totals,lo,hi):
    err=sum(hi)-sum(lo)
    order=sorted(range(128),key=lo.__getitem__)
    answer=[]
    for (a,b),total in zip(vis,totals):
        room=total-sum(a)
        if room<0:raise ArithmeticError("negative slack")
        base=sum(x*w for x,w in zip(a,lo))
        cap=[y-x for x,y in zip(a,b)]
        down=capped(lo,order,room,cap)
        up=capped(lo,reversed(order),room,cap)
        answer.append((base+down+err*min(0,min(a)),base+up+err*max(0,max(b))))
    return answer

def exactpage(rows,lo,hi):
    if not len(rows)==len(lo)==len(hi):raise ValueError('exact shape')
    return [(sum(min(v*a,v*b) for v,a,b in zip(col,lo,hi)),
             sum(max(v*a,v*b) for v,a,b in zip(col,lo,hi))) for col in zip(*rows)]

def divide(boxes,L,H):
    if not 0<L<=H:raise ValueError('mass enclosure')
    result=[]
    for terms in zip(*boxes):
        a=sum(x for x,y in terms)
        b=sum(y for x,y in terms)
        result.append((a//(H if a>=0 else L),ceildiv(b,L if b>=0 else H)))
    return result
