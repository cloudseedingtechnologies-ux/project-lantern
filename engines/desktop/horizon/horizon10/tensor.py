"""Moment search through total degree 32. Direction candidates carry no voting power.
Only exact integer polynomial factorizations accepted by moment.factor yield a bound.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import moment,compact
from moment import Meter,Stop,need,Evidence
LIMIT=32
def form(m,ss):
    """Compute all coefficients at the first nonzero degree without building the full tensor.
    At x order i, the first nonzero y power j provides an upper bound i+j.
    Future coefficients of lower degree invalidate that row. Higher degrees never help.
    """
    op=m.op
    x1=y1=0
    for x,y,r in ss:
        x1=op('Add',x1,op('Mult',x,r))
        y1=op('Add',y1,op('Mult',y,r))
    if op('NotEq',x1,0) or op('NotEq',y1,0):return [x1,y1]
    w=[r for _,_,r in ss]
    best=LIMIT+1;co=[0]*(LIMIT+1)
    for i in range(LIMIT+1):
        if op('Gt',i,best):break
        levels=[0]*257
        for j in range(257):op('Add',0,0)
        for j,(x,y,r)in enumerate(ss):
            if i:w[j]=op('Mult',w[j],x)
            levels[y+128]=op('Add',levels[y+128],w[j])
        active=[k for k,t in enumerate(levels)if op('NotEq',t,0)]
        if not active:continue
        for j in range(LIMIT-i+1):
            degree=op('Add',i,j)
            if op('Gt',degree,best):break
            c=0
            for t in active:
                if j:levels[t]=op('Mult',levels[t],op('Sub',t,128))
                c=op('Add',c,levels[t])
            if op('NotEq',c,0):
                if op('Lt',degree,best):
                    best=degree
                    for k in range(best+1):co[k]=op('Add',0,0)
                co[j]=c
                break
    if op('Gt',best,LIMIT):return []
    choose=1
    for i in range(best+1):
        co[i]=op('Mult',co[i],choose)
        if i<best:choose=op('FloorDiv',op('Mult',choose,op('Sub',best,i)),i+1)
    return co[:best+1]
def roots(m,co):
    if len(co)<2:return []
    op=m.op
    for _ in range(4):m.debit('rom')
    ans=[]
    for u,v in moment.RAYS:
        h=co[0];p=1
        for z in co[1:]:
            p=op('Mult',p,v)
            h=op('Add',op('Mult',h,u),op('Mult',z,p))
        if op('Eq',h,0):
            ans.append((u,v))
            if len(ans)==len(co)-1:break
    return ans
def lanes(m,sites,fixed):
    op=m.op
    for j in range(4):
        if fixed&(1<<j):continue
        total=0
        for x,y,co in sites:total=op('Add',total,co[j+1])
        if not moment.boundary(op,total):continue
        ss=[]
        for x,y,co in sites:
            r=op('Sub',op('LShift',co[j+1],11),op('Mult',co[0],total))
            if op('NotEq',r,0):ss.append((x,y,r))
        coeffs=form(m,ss)
        rays=roots(m,coeffs)
        del coeffs
        yield j,total,ss,rays
def add(s):
    m=Meter(moment.Budget)
    terms=[]
    try:
        for j,total,ss,rays in lanes(m,tuple(compact.decode(s.packet)),s.fixed):
            accepted=0
            for u,v in rays:
                k=moment.factor(m.op,ss,u,v)
                if k is not None:
                    terms.append((j,total,u,v,k))
                    accepted+=1
                    if accepted==4:break
            del ss,rays
        status='ready'
    except Stop:
        # Each appended factor was complete before the missed debit.
        status='spent'
    claims=tuple(terms)
    t=moment.encode(s,claims)
    need(tuple(moment.proofs(t.packet))==claims,'pack')
    return Evidence(t,m.credits,m.mul_width,m.width,status,claims,80*m.units['rom'])
