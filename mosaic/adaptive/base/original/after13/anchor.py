"""Harbor post-Valley correction. Center at a representable nearby contact. Reuse the projected direction across centered lanes.
Operate entirely on one compact source before the first query.
"""
from pathlib import Path
from collections import Counter
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crest import LIMIT,Stop,need,Meter,ck,S,beam

def table(m,items):
    """Two levels in Q960. Return a finite radial sign lookup, never an output word."""
    op=m.op
    unit=op('LShift',1,960)
    mask=op('Sub',op('LShift',1,480),1)
    edge=op('LShift',1,62)
    def limbs(v):return beam.split(op,v,480,mask)
    def multiply(l,r):return beam.mul(op,*l,*r,480)
    def step(sign):
        u=unit
        for i in range(96,0,-1):
            u=op('Add'if sign>0 else'Sub',unit,op('FloorDiv',u,op('LShift',i,9)))
        return limbs(u)
    def evaluate(n,lanes,r):
        stride=32
        size=op('Sub',n[1],n[0])
        steps=op('Add',op('RShift',size,5),1)
        ticks=min(size,stride)
        op('Gt',size,stride)
        # Precompute micro steps W(0),...,W(min(d,32)). The final term is
        # also the macro step if another block follows.
        micro=[limbs(unit)]
        if ticks:
            micro.append(r)
            for j in range(2,ticks+1):
                micro.append(limbs(multiply(micro[-1],r)))
        block=limbs(unit)
        totals=[0]*4
        for j in range(steps):
            hi=[0]*4;lo=[0]*4
            for i in range(stride):
                v=n[0]+j*stride+i
                if v>n[1]:break
                if v not in items:continue
                row=items[v];h,l=micro[i]
                for a in lanes:
                    z=row[a+1]
                    if op('Eq',z,0):continue
                    hi[a]=op('Add',hi[a],op('Mult',z,h))
                    lo[a]=op('Add',lo[a],op('Mult',z,l))
            for a in lanes:
                totals[a]=op('Add',totals[a],multiply((hi[a],lo[a]),block))
            if j+1<steps:block=limbs(multiply(block,micro[-1]))
        return {j:0 if op('LtE',op('abs',totals[j]),edge)else -1 if op('Lt',totals[j],0)else 1 for j in lanes}
    def grid(n,lanes,last):
        # No state crosses an address. This is a preparation pass only.
        for sgn in (1,-1):
            y=r=step(sgn)
            for i in range(1,last+1):
                if i>1:y=limbs(multiply(y,r))
                yield op('Mult',i,sgn),evaluate(n,lanes,y)
    return grid
def collect(op,sites,u,v,possible):
    lo=2048;hi=-2048;items={};totals=[0]*4
    for x,y,z in sites:
        i=op('Add',op('Mult',x,u),op('Mult',y,v))
        if op('Lt',i,lo):lo=i
        hi=op('max',hi,i)
        if i not in items:items[i]=[0]*5
        r=items[i];r[0]=op('Add',r[0],z[0])
        for j in possible:
            totals[j]=op('Add',totals[j],z[j+1])
            r[1+j]=op('Add',r[1+j],z[j+1])
    anchors={};hit=set()
    for i in possible:
        t=totals[i]
        # An unweighted sum away from a cell wall does not exclude a
        # projected contact at a nonzero query. Prove the residual sign
        # about the chosen wall directly for every stored integer radius.
        from slope import c as core
        t,odd,e=core.anchor(op,t)
        anchors[i]=odd,e
        for row in items.values():
            c=op('Sub',op('LShift',row[i+1],11),op('Mult',row[0],t))
            row[i+1]=c
            if op('NotEq',c,0):hit.add(i)
    return (lo,hi),items,anchors,sorted(hit)
def ray(m,op,s,u,v,possible):
    n,items,anchors,lanes=collect(op,ck.decode(s.packet),u,v,possible)
    out={j:(o,e,0,())for j,(o,e)in anchors.items()if j not in lanes}
    if not lanes:return out
    grid=table(m,items)
    last=op('FloorDiv',16,op('Add',u,op('abs',v)))
    current={};initial={};changes={j:[] for j in lanes}
    bad=set()
    for k,ans in grid(n,lanes,last):
        first=op('Eq',op('abs',k),1)
        for j,z in ans.items():
            if op('Eq',z,0):bad.add(j)
            if first:initial[k,j]=z
            elif op('NotEq',z,current[j]):changes[j].append(k)
            current[j]=z
    for j in lanes:
        if j in bad or not(u and v)and len(changes[j])>3:continue
        # Match the initial sign on each HALF ray, then store flips for |k|>=2.
        # The tag's absolute value selects parity. It need not equal a zero order.
        left,right=initial[-1,j],initial[1,j]
        tag=op('Mult',left,1 if op('NotEq',left,right)else 2)
        out[j]=(*anchors[j],tag,tuple(changes[j]))
    return out
def extra(s,ev,notes,maximum=LIMIT):
    need(ev.fee<=maximum<=LIMIT,'cap')
    m=Meter(maximum-ev.fee);op=m.op
    terms=[(*t[:6],tuple(t[6:]))for t in ev.proofs]
    before=len(terms)
    count=Counter(t[0]for t in terms)
    done={(t[0],t[3],t[4])for t in terms}
    rays={};reads=0;status='unused';log=[]
    try:
        for j,u,v,reason,_ in notes:
            if reason!='uncertain':continue
            for _ in range(6):m.debit('Add')
            rays[u,v]=1
            if len(rays)>=16:break
        for u,v in rays:
            active=[]
            for j in range(4):
                if op('Lt',count[j],4) and not s.fixed&(1<<j)and(j,u,v)not in done:active.append(j)
            if not active:continue
            reads+=512*((s.used+511)//512);status='complete'
            result=ray(m,op,s,u,v,active)
            for j,(o,e,k,cuts) in result.items():
                for _ in range(8+5*len(cuts)):m.debit('Add')
                terms.append((j,o,e,u,v,k,cuts));count[j]+=1
                log.append([u,v,j,'complete',k,list(cuts)])
    except Stop:status='spent'
    seal=S.pack(s,terms) if len(terms)>before else ev.seal
    need(sum(count.values())<=16 and max(count.values(),default=0)<=4,'slots')
    return seal,dict(status=status,additional=m.credits,total=m.credits+ev.fee,
        mult=max(ev.mult,m.mul_width),width=max(ev.width,m.width),plus=len(terms)-before,
        reads=reads,prior=ev.fee,radials=log,packet=seal.digest,used=seal.used,denied=m.denied)
