"""Signed radial certificates. Source preparation only. Scalar shifts are charged.
No floating-point operation. No query, BF16 output or feasibility verdict is an input.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'horizon_fix'))
import moment,compact,tensor,spectrum
from moment import Meter,Stop,need,Evidence,old,sha

F=96
def side(m,poly,n,tick):
    """Sign of the factored quotient at exp(tick/512) by interval Horner.
    The Q486 weight is a lower enclosure with relative loss <=56/2^243.
    For |tick|<=16, two Q96 units cover both this error and truncation.
    """
    op=m.op
    rom=spectrum.Reader(spectrum.public(),m)
    rom.start(105)
    h=op('Add',op('RShift',tick,6),32)
    q=op('Add',op('BitAnd',tick,63),65)
    w=op('Mult',rom.near(h),rom.near(q))
    L=op('RShift',w,486-F)
    U=op('Add',L,2)
    bias=op('Sub',op('LShift',1,F),1)
    lo=hi=op('LShift',poly[n-1],F)
    for i in range(n-2,-1,-1):
        c=op('LShift',poly[i],F)
        lo=op('Add',c,op('RShift',op('Mult',lo,U if op('Lt',lo,0)else L),F))
        hi=op('Add',c,op('RShift',op('Add',bias,op('Mult',hi,L if op('Lt',hi,0)else U)),F))
    if op('Gt',lo,0):return 1
    if op('Lt',hi,0):return -1
    return 0

def partition(m,arr,n,u,v,base):
    """At most two certified changes of quotient sign on the finite signed radii."""
    op=m.op
    # Recover the actual quotient in place, from its prefix sums.
    for i in range(n-1,0,-1):
        arr[i]=op('Sub',arr[i],arr[i-1])
    last=op('FloorDiv',16,op('Add',u,op('abs',v)))
    cuts=[]
    for mul in (1,-1):
        t=base
        for r in range(1,last+1):
            k=op('Mult',mul,r)
            s=side(m,arr,n,k)
            if op('Eq',s,0):return None
            if op('NotEq',s,t):
                if len(cuts)==2:return None
                cuts.append(k)
                t=s
    return tuple((cuts+[0,0])[:2])

def polynomial(m,ss,u,v):
    """Score shifts remove a positive monomial. Prefix sums implement division by 1-T.
    Order zero is reserved for the identically zero projected polynomial.
    """
    op=m.op
    def score(x,y):return op('Add',op('Mult',x,u),op('Mult',y,v))
    l=2048;h=-2048
    for x,y,r in ss:
        b=score(x,y)
        l=l if op('Lt',l,b)else b
        h=op('max',h,b)
    n=op('Add',op('Sub',h,l),1)
    if op('Eq',n,1):return (0,0,0),'identity'
    width=256 if op('LtE',n,1024)else 128 if op('LtE',n,2048)else 64
    lim=op('LShift',1,width-1)
    a=[op('Add',0,0)for _ in range(n)]
    for x,y,r in ss:
        s=op('Sub',score(x,y),l)
        a[s]=op('Add',a[s],r)
    if all(op('Eq',v0,0) for v0 in a):return (0,0,0),'identity'
    for j in range(128):
        total=0
        for i in range(n):
            total=op('Add',total,a[i])
            if op('GtE',op('abs',total),lim):return None,'width'
            a[i]=total
        if op('Eq',total,0):
            n=op('Sub',n,1)
            continue
        if op('Lt',j,2):return None,'degree'
        positive=op('Gt',total,0)
        sign=j if positive else op('USub',j)
        lo,hi=(0,total) if positive else (total,0)
        if all(op('GtE',a[i],lo) and op('LtE',a[i],hi)for i in range(n)):
            return (sign,0,0),'abel'
        t=partition(m,a,n,u,v,1 if positive else -1)
        return ((sign,*t),'radial' if t[0] else 'grid')if t is not None else (None,'uncertain')
    return None,'order'

def pack(seal,claims):
    """48 bits. Coordinates of an exact midpoint need only a signed odd part and a shift."""
    n=len(claims)
    need(n<=16 and seal.used+6*n<=15*512 and not(seal.packet[7]>>3),'capacity')
    p=bytearray(seal.packet[:compact.HEADER])
    p[7]|=n<<3
    for j,odd,exp,u,v,k,c,d in claims:
        need((odd==exp==0 or 257<=abs(odd)<=511 and odd%2==1 and 0<=exp<=9)
            and 0<=u<=16 and -16<=v<=16 and abs(k)<=127 and max(abs(c),abs(d))<=16,'field')
        word=j|((odd&1023)<<2)|(exp<<12)|(u<<16)|((v&63)<<21)|((k&255)<<27)|((c&63)<<35)|((d&63)<<41)
        p.extend(word.to_bytes(6,'little'))
    p.extend(seal.packet[compact.HEADER:seal.used])
    data=bytes(p).ljust(compact.SIZE,b'\0')
    return seal._replace(packet=data,digest=sha(data),used=len(p))
def proofs(p):
    for i in range(p[7]>>3):
        k=compact.HEADER+6*i
        z=int.from_bytes(p[k:k+6],'little')
        yield (z&3,old.signed((z>>2)&1023,10),(z>>12)&15,(z>>16)&31,old.signed((z>>21)&63,6),
            old.signed((z>>27)&255,8),old.signed((z>>35)&63,6),old.signed((z>>41)&63,6))
def orientation(op,ss):
    # Roll powers over the narrower marginal. Dead cells do not vote.
    X=[op('Add',0,0)for i in range(257)]
    Y=[op('Add',0,0)for i in range(257)]
    a=b=0
    for x,y,r in ss:
        if op('Eq',X[x+128],0):
            X[x+128]=op('Add',0,1);a=op('Add',a,1)
        if op('Eq',Y[y+128],0):
            Y[y+128]=op('Add',0,1);b=op('Add',b,1)
    return op('Lt',a,b)

def issue(m,sites,fixed,terms,notes):
    op=m.op
    prev=[]
    for j in range(4):
        if fixed&(1<<j):continue
        total=0
        for x,y,v in sites:total=op('Add',total,v[j+1])
        if not moment.boundary(op,total):continue
        exp=op('Sub',op('bit_length',op('abs',total)),9)if op('NotEq',total,0)else 0
        odd=op('RShift',total,exp)
        def residual(v,i,t):return op('Sub',op('LShift',v[i+1],11),op('Mult',v[0],t))
        ss=[];first=None
        for h,(x,y,v) in enumerate(sites):
            r=residual(v,j,total)
            if op('NotEq',r,0):
                if first is None:first=h
                ss.append((x,y,r))
        need(ss,'fixed site')
        # Match proportional *centered* lanes by exact cross products, including zeros.
        data=[]
        for peer,base,index,old_r,old_terms in prev:
            if op('NotEq',first,index):continue
            z=ss[0][2]
            if all(op('Eq',op('Mult',residual(v,j,total),old_r),op('Mult',residual(v,peer,base),z))
                   for x,y,v in sites):
                flip=op('Lt',op('Mult',old_r,z),0)
                for u,v,k,c,d in old_terms:
                    a=(u,v,op('USub',k)if flip else k,c,d)
                    terms.append((j,odd,exp,*a))
                    notes.append([j,u,v,'copy',peer])
                break
        else:
            swapped=orientation(op,ss)
            co=tensor.form(m,[(y,x,v)for x,y,v in ss] if swapped else ss)
            if swapped:co.reverse()
            rays=tensor.roots(m,co)
            del co
            for u,v in rays:
                info,reason=polynomial(m,ss,u,v)
                notes.append([j,u,v,reason,None])
                if info is not None:
                    a=(u,v,*info)
                    terms.append((j,odd,exp,*a))
                    data.append(a)
                    if len(data)==4:break
            prev.append((j,total,first,ss[0][2],data))
        del ss
def prepare(s):
    m=Meter(moment.Budget)
    terms=[];notes=[]
    try:
        issue(m,tuple(compact.decode(s.packet)),s.fixed,terms,notes)
        status='ready'
    except Stop:status='spent'
    t=pack(s,terms)
    need(tuple(proofs(t.packet))==tuple(terms),'packing')
    # Each paid block is either 80 bytes of primitive directions or at most 64 of factors.
    # Count a full 80 for both, even when a search stopped without making a claim.
    return Evidence(t,m.credits,m.mul_width,m.width,status,tuple(terms),80*m.units['rom']),notes
