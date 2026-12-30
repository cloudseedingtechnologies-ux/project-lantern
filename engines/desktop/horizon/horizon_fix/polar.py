"""Find exceptional rational query directions even when several low moments vanish.
Each proposed direction must then independently pass the original exact prefix proof.
"""
import moment
from moment import Meter,need,Stop,Evidence
import compact,math
def roots(op,m,coeff):
    d=len(coeff)-1
    if d==0:return []
    for _ in range(4):m.debit('rom')
    ans=[]
    for u,v in moment.RAYS:
        total=0
        for i,c in enumerate(coeff):
            z=c
            for j in range(d):z=op('Mult',z,v if j<i else u)
            total=op('Add',total,z)
        if op('Eq',total,0):
            ans.append((u,v))
            if len(ans)==d:break
    return ans
def search(m,ss):
    op=m.op
    # First derivatives cheaply isolate a line for most non-flat contacts.
    ax=ay=0
    for x,y,w in ss:
        ax=op('Add',ax,op('Mult',w,x))
        ay=op('Add',ay,op('Mult',w,y))
    if op('NotEq',ax,0)or op('NotEq',ay,0):return roots(op,m,[ax,ay])
    # Strip an axis valuation in simultaneous exact power sums.
    # At iteration j, weights are the original residuals times x^dx y^dy.
    values=[w for _,_,w in ss]
    degree=[0,0]
    for axis in (0,1):
        while True:
            bins=[0]*257
            for _ in range(257):op('Add',0,0)
            for i,k in enumerate(ss):
                a=k[1-axis]+128
                bins[a]=op('Add',bins[a],values[i])
            if any(op('NotEq',z,0)for z in bins):break
            if op('GtE',op('Add',*degree),28):return []
            for i,k in enumerate(ss):values[i]=op('Mult',values[i],k[axis])
            degree[axis]=op('Add',degree[axis],1)
    dx,dy=degree
    base=op('Add',dx,dy)
    for d in range(5):
        coeff=[0]*(d+1)
        for (x,y,r),z in zip(ss,values):
            for i in range(d+1):
                t=z
                for j in range(d):t=op('Mult',t,y if j<i else x)
                coeff[i]=op('Add',coeff[i],t)
        # d <= 4 but base may be nonzero. Construct each of the small binomials
        # with an exact integer recurrence. No implicit floating polynomial weights.
        n=op('Add',base,d)
        for i in range(d+1):
            k=op('Add',dy,i)
            choose=1
            for j in range(k):
                choose=op('FloorDiv',op('Mult',choose,op('Sub',n,j)),j+1)
            coeff[i]=op('Mult',coeff[i],choose)
        if any(op('NotEq',q,0)for q in coeff):
            return roots(op,m,coeff)
    return []
def claims(m,sites,fixed):
    out=[];op=m.op
    for j in range(4):
        if fixed&(1<<j):continue
        total=0
        for x,y,co in sites:total=op('Add',total,co[j+1])
        if not moment.boundary(op,total):continue
        ss=[]
        for x,y,co in sites:
            t=op('Sub',op('LShift',co[j+1],11),op('Mult',co[0],total))
            if op('NotEq',t,0):ss.append((x,y,t))
        for u,v in search(m,ss):
            k=moment.factor(op,ss,u,v)
            if k is not None:out.append((j,total,u,v,k))
    return tuple(out)
def add(s):
    m=Meter(moment.Budget)
    try:
        out=claims(m,tuple(compact.decode(s.packet)),s.fixed)
        status='ready'
    except Stop:
        out=()
        status='spent'
    z=moment.encode(s,out)
    need(tuple(moment.proofs(z.packet))==out,'proof packing')
    return Evidence(z,m.credits,m.mul_width,m.width,status,out,80*m.units['rom'])
