"""Construct a numerical sign relation along a line of queries without seeing any query.
Only centered directions at a zero or BF16 midpoint of the *unweighted* mean are considered.
The signed order identifies a factorization, never an accuracy decision or a BF16 answer.
"""
from pathlib import Path
import sys,math
from collections import namedtuple
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from spectrum import Meter,Stop,need,sha,old
import compact
# A data-independent traversal of the canonical primitive directions.
RAYS=tuple((u,v) for u in range(17) for v in range(-16,17)
    if (u>0 or v>0) and u+abs(v)<=16 and math.gcd(u,v)==1)
Budget=1400000
Evidence=namedtuple('Evidence','seal fee mult width status proofs public_reads')
def boundary(op,v):
    if op('Eq',v,0):return True
    a=op('abs',v)
    s=op('Sub',op('bit_length',a),9)
    if op('Lt',s,0):return False
    half=op('LShift',1,s)
    period=op('LShift',half,1)
    return op('Eq',op('BitAnd',a,op('Sub',period,1)),half)
def direction(m,ss):
    """The first nonzero homogeneous moment has at most its degree in projective roots."""
    op=m.op
    for d in (1,2,3,4):
        coeff=[0]*(d+1)
        for x,y,r in ss:
            for i in range(d+1):
                t=r
                for j in range(d):t=op('Mult',t,y if j<i else x)
                coeff[i]=op('Add',coeff[i],t)
        coeff=[op('Mult',z,math.comb(d,i))for i,z in enumerate(coeff)]
        if all(op('Eq',z,0)for z in coeff):continue
        # Charge all 320 direction bytes, whether or not a root is found.
        for _ in range(4):m.debit('rom')
        roots=[]
        for u,v in RAYS:
            h=0
            for i,z in enumerate(coeff):
                k=z
                for j in range(d):k=op('Mult',k,v if j<i else u)
                h=op('Add',h,k)
            if op('Eq',h,0):
                roots.append((u,v))
                if len(roots)==d:break
        return roots
    return []
def factor(op,ss,u,v):
    def score(x,y):return op('Add',op('Mult',x,u),op('Mult',y,v))
    l=2048;h=-2048
    for x,y,r in ss:
        s=score(x,y)
        l=l if op('Lt',l,s)else s;h=op('max',h,s)
    n=op('Add',op('Sub',h,l),1)
    if op('LtE',n,1):return None
    width=256 if op('LtE',n,1024)else 128 if op('LtE',n,2048)else 64
    limit=op('LShift',1,width-1)
    arr=[0]*n
    # Include one initialization per coefficient in the numerical account.
    for _ in range(n):op('Add',0,0)
    for x,y,r in ss:
        s=op('Sub',score(x,y),l)
        arr[s]=op('Add',arr[s],r)
    for order in range(128):
        total=0
        for i in range(n):
            total=op('Add',total,arr[i])
            # Limit before each write, including a nonzero final remainder.
            if op('GtE',op('abs',total),limit):return None
            arr[i]=total
        if op('Eq',total,0):
            if op('LtE',n,1):return None
            n=op('Sub',n,1)
            continue
        # Prefix sums in [0,total] (or reversed) imply a common strict sign
        # for the polynomial on BOTH (0,1] and [1,+infinity) by Abel summation.
        lo=0 if op('Lt',0,total)else total;hi=op('max',0,total)
        for i in range(n):
            if op('Lt',arr[i],lo) or op('Gt',arr[i],hi):return None
        if op('Lt',order,2):return None
        return op('USub',order)if op('Lt',total,0)else order
    return None
def issue(m,sites,fixed):
    op=m.op;claims=[]
    for j in range(4):
        if fixed & (1<<j):continue
        total=0
        for x,y,co in sites:total=op('Add',total,co[j+1])
        if not boundary(op,total):continue
        ss=[]
        for x,y,co in sites:
            r=op('Sub',op('LShift',co[j+1],11),op('Mult',total,co[0]))
            if op('NotEq',r,0):ss.append((x,y,r))
        for u,v in direction(m,ss):
            k=factor(op,ss,u,v)
            if k is not None:claims.append((j,total,u,v,k))
    return tuple(claims)
def encode(seal,claims):
    n=len(claims)
    need(n<=16 and seal.used+6*n<=15*512 and (seal.packet[7]>>3)==0,'capacity')
    p=bytearray(seal.packet[:compact.HEADER])
    p[7]|=n<<3
    for j,t,u,v,k in claims:
        code=j|((t&1048575)<<2)|(u<<22)|((v&63)<<28)|((k&255)<<34)
        p.extend(code.to_bytes(6,'little'))
    p.extend(seal.packet[compact.HEADER:seal.used])
    b=bytes(p).ljust(compact.SIZE,b'\0')
    return seal._replace(packet=b,digest=sha(b),used=len(p))
def proofs(p):
    for j in range(p[7]>>3):
        s=compact.HEADER+6*j
        z=int.from_bytes(p[s:s+6],'little')
        yield z&3,old.signed((z>>2)&1048575,20),(z>>22)&63,old.signed((z>>28)&63,6),old.signed((z>>34)&255,8)
def add(s):
    m=Meter(Budget)
    try:
        terms=issue(m,tuple(compact.decode(s.packet)),s.fixed)
        status='ready'
    except Stop:
        terms=()
        status='spent'
    z=encode(s,terms)
    need(tuple(proofs(z.packet))==terms,'encoding')
    return Evidence(z,m.credits,m.mul_width,m.width,status,terms,80*m.units['rom'])
