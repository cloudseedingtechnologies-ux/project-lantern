"""Meridian 1.2. Signed radial certificates with packed boundary crossings and affine-line detection. Source preparation only. Scalar shifts are charged.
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
    """All quotient changes for non-axis projections and up to three for an axis."""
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
                if len(cuts)==3 and not (u and v):return None
                cuts.append(k)
                t=s
    return tuple(cuts)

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
    if op('Eq',n,1):return (0,()),'identity'
    width=256 if op('LtE',n,1024)else 128 if op('LtE',n,2048)else 64
    lim=op('LShift',1,width-1)
    a=[op('Add',0,0)for _ in range(n)]
    for x,y,r in ss:
        s=op('Sub',score(x,y),l)
        a[s]=op('Add',a[s],r)
    if all(op('Eq',v0,0) for v0 in a):return (0,()),'identity'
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
            return (sign,()),'abel'
        t=partition(m,a,n,u,v,1 if positive else -1)
        return ((sign,t),'radial' if t else 'grid')if t is not None else (None,'uncertain')
    return None,'order'

def tag(k):
    return (2-(abs(k)&1))*(1 if k>0 else -1) if k else 0
def fields(u,v,cuts):
    # Fixed wire field placement. Non-axis directions have radius at most eight.
    if u and v:
        need(all(1<=abs(z)<=8 for z in cuts),'non-axis')
        return sum(1<<(abs(z)-1+(8 if z<0 else 0)) for z in cuts)
    need(len(cuts)<=3 and all(1<=abs(z)<=16 for z in cuts),'axis')
    return sum((t&63)<<(6*i) for i,t in enumerate(cuts))
def pack(seal,claims):
    n=len(claims)
    need(n<=16 and seal.used+6*n<=15*512 and not(seal.packet[7]>>3),'capacity')
    p=bytearray(seal.packet[:compact.HEADER])
    p[7]|=n<<3
    for j,odd,exp,u,v,k,cuts in claims:
        need((odd==exp==0 or 257<=abs(odd)<=511 and odd%2 and 0<=exp<=9) and
            0<=u<=16 and -16<=v<=16 and abs(k)<=127,'field')
        w=j|((odd&1023)<<2)|(exp<<12)|(u<<16)|((v&63)<<21)|((tag(k)&7)<<27)|(fields(u,v,cuts)<<30)
        p.extend(w.to_bytes(6,'little'))
    p.extend(seal.packet[compact.HEADER:seal.used])
    data=bytes(p).ljust(compact.SIZE,b'\0')
    return seal._replace(packet=data,digest=sha(data),used=len(p))
def proofs(p):
    for i in range(p[7]>>3):
        k=compact.HEADER+6*i
        z=int.from_bytes(p[k:k+6],'little')
        yield (z&3,old.signed((z>>2)&1023,10),(z>>12)&15,(z>>16)&31,old.signed((z>>21)&63,6),
            old.signed((z>>27)&7,3),z>>30)

def direction(m,ss):
    """Points of a nonzero centered lane lie on one line, or use the moment search.
    On a line, the only possible projective root of the initial form is its normal.
    Verify all partial sums before signing an identity, as for every other proposal.
    """
    op=m.op
    x0,y0,_=ss[0]
    dx=op('Sub',ss[1][0],x0)
    dy=op('Sub',ss[1][1],y0)
    if all(op('Eq',op('Mult',dx,op('Sub',y,y0)),op('Mult',dy,op('Sub',x,x0)))for x,y,_ in ss):
        a=op('abs',dx);b=op('abs',dy)
        while op('NotEq',b,0):
            t=op('FloorDiv',a,b)
            a,b=b,op('Sub',a,op('Mult',b,t))
        u=op('FloorDiv',dy,a);v=op('USub',op('FloorDiv',dx,a))
        if op('Lt',u,0)or(op('Eq',u,0)and op('Lt',v,0)):
            u=op('USub',u);v=op('USub',v)
        return ([(u,v)]if op('LtE',op('Add',u,op('abs',v)),16)else []),True
    swapped=orientation(op,ss)
    co=tensor.form(m,[(y,x,v)for x,y,v in ss] if swapped else ss)
    if swapped:co.reverse()
    return tensor.roots(m,co),False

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
                for u,v,k,cuts in old_terms:
                    a=(u,v,op('USub',k)if flip else k,cuts)
                    for _ in range(8+5*len(cuts)):m.debit('Add')
                    terms.append((j,odd,exp,*a))
                    notes.append([j,u,v,'copy',peer])
                break
        else:
            rays,aligned=direction(m,ss)
            for u,v in rays:
                info,reason=polynomial(m,ss,u,v)
                notes.append([j,u,v,'line'if aligned and reason=='identity'else reason,None])
                if info is not None:
                    a=(u,v,*info)
                    # Pay for a sign, parity, and each stored transition, including failed charges.
                    for _ in range(8+5*len(info[1])):m.debit('Add')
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
    need(tuple(proofs(t.packet))==tuple((j,z,e,u,v,tag(k),fields(u,v,c))for j,z,e,u,v,k,c in terms),'packing')
    # Each paid block is either 80 bytes of primitive directions or at most 64 of factors.
    # Count a full 80 for both, even when a search stopped without making a claim.
    return Evidence(t,m.credits,m.mul_width,m.width,status,tuple((*p[:-1],*p[-1])for p in terms),80*m.units['rom']),notes
