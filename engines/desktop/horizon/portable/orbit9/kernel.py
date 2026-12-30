"""Bounded two-key reader. Arithmetic on the decision path uses explicit numerical debits.
Only indices, field/address decoding, loop/dispatch, flags and diagnostic bookkeeping are structural.
"""
from powers import FAST,FP
UNIT={f:1<<f for f in (FAST,FP)}
BIGMASK=(1<<336)-1
HALF=(1<<266)-1
FULL=(1<<532)-1
BIG={f:15<<f for f in (FAST,FP)}
TINY={f:1<<(f-1) for f in (FAST,FP)}

def project(op,sites,a,b):
    slots=[None]*4097
    live=[]
    for x,y,co in sites:
        s=op("Add",op("Mult",a,x),op("Mult",b,y))
        at=s+2048
        prev=slots[at]
        if op("Eq",0 if prev is None else prev[0],0):
            slots[at]=list(co)
            live.append((s,slots[at]))
        else:
            for j in range(5):prev[j]=op('Add',prev[j],co[j])
    return live

def direct(op,sites,a,b):
    for x,y,co in sites:yield op("Add",op("Mult",a,x),op("Mult",b,y)),co

def sums(op,groups,rom,high):
    rom.begin()
    t=[0,0,0,0,0]
    u=[0,0,0,0,0]
    hit=[True,False,False,False,False]
    for s,co in groups:
        h=op('RShift',s,6)+32
        i=op('BitAnd',s,63)+65
        if high:
            a,b=rom.large(h)
            c,d=rom.large(i)
            z=op("Mult",a,c)
            w=op("RShift",z,336)
            lo=op("BitAnd",z,BIGMASK)
            lo=op("Add",lo,op("RShift",op("Mult",a,d),248))
            lo=op("Add",lo,op("RShift",op("Mult",c,b),424))
        else:
            w=op("RShift",op("Mult",rom.small(h),rom.small(i)),248)
        for j,v in enumerate(co):
            if not hit[j]:
                if op('Eq',v,0):continue
                hit[j]=True
            t[j]=op('Add',t[j],op('Mult',w,v))
            if high:u[j]=op('Add',u[j],op('Mult',lo,v))
    if high:
        t=[op("Add",op("LShift",x,336),y) for x,y in zip(t,u)]
    return t,hit[1:]

def digit(op,x,s,d,h,l):
    v=op('LShift',x,s)
    q=op('FloorDiv',v,d)
    r=op("Sub",v,op("Add",op("LShift",op("Mult",h,q),336),op("Mult",l,q)))
    return q,r

def centers(op,t,high):
    d=t[0];ans=[]
    if high:h=op('RShift',d,336);l=op('BitAnd',d,BIGMASK)
    for x in t[1:]:
        if high:
            q,r=digit(op,x,327,d,h,l)
            p,s=digit(op,r,331,d,h,l)
            y=op('Add',op('LShift',q,331),p)
        else:
            v=op("LShift",x,234)
            p=op('FloorDiv',v,d)
            s=op("Sub",v,op('Mult',p,d))
            y=p
        if op("NotEq",s,0) and op("Eq",op("BitAnd",p,1),0):y=op('Add',y,1)
        ans.append(y)
    return tuple(ans)

def round_word(op,x,t,f,large,guard):
    if large:
        p=op("max",0,op("Sub",op("bit_length",x),f+8))
        s=op("Add",p,f)
        unit=op("LShift",1,s)
    else:
        s=f;unit=UNIT[f]
    q=op("RShift",x,s)
    rem=op("LShift",op("Sub",x,op("LShift",q,s)),1)
    risky=False
    if guard:
        risky=op('LtE',x,1) or op("LtE",op("abs",op("Sub",rem,unit)),2)
    if op("Gt",rem,unit) or (op("Eq",rem,unit)and op("NotEq",op("BitAnd",q,1),0)):
        q=op('Add',q,1)
    word=op("Add",op("LShift",p,7),q) if large else q
    if op("Lt",t,0):word=op('Add',word,32768)
    return q,word,risky

def square(op,pair,x,high):
    if not high:return op('Add',pair,op('Mult',x,x))
    a=op('RShift',x,266)
    b=op('BitAnd',x,HALF)
    hi,lo=pair
    c=op('Add',op('Add',op('Mult',b,b),op('LShift',op('Mult',a,b),267)),lo)
    h=op('Add',op('Add',hi,op('Mult',a,a)),op('RShift',c,532))
    return h,op('BitAnd',c,FULL)

def decide(op,ts,high,signs,guard):
    """Caller has established exact nonzero from projected sums or an exact integer witness."""
    f=FP if high else FAST
    xs=[op("abs",v)for v in ts]
    peak=op('max',*xs)
    large=op("GtE",peak,BIG[f])
    if not large and op('LtE',op('Add',peak,2),TINY[f]):return 'IMPOSSIBLE',(),'tiny',False
    start=(0,0) if high else 0
    pos=start
    bound=0
    terms=[];words=[]
    contact=False
    for j,(x,t) in enumerate(zip(xs,ts)):
        k,w,danger=round_word(op,x,t,f,large,guard and signs[j])
        contact=contact or danger
        words.append(w)
        if large:continue
        terms.append((x,op('LShift',k,f)))
        if high:
            left=op('Add',op('Add',op('LShift',x,6),op('LShift',x,5)),op('Add',op('LShift',x,1),x))
        else:left=op('Mult',x,99)
        delta=op('Sub',left,op("LShift",op("Mult",k,100),f))
        pos=square(op,pos,op("Add",op("abs",delta),198),high)
        bound=op('Add',bound,op('Mult',100,op('Mult',k,k)))
    if large:return 'YES',tuple(words),'ordinary',contact
    if high:
        u=op('LShift',bound,532)
        yes=op("Lt",pos[0],u)or (op('Eq',pos[0],u) and op('Eq',pos[1],0))
    else:yes=op("LtE",pos,op("LShift",bound,216))
    if yes:return 'YES',tuple(words),'small',contact
    l=r=start
    for x,z in terms:
        m=op("max",0,op("Sub",op('abs',op("Sub",x,z)),2))
        e=op("Add",op("LShift",m,3),op("LShift",m,1)) if high else op("Mult",10,m)
        l=square(op,l,e,high)
        r=square(op,r,op("Add",x,2),high)
    if high:strict=op('Gt',l[0],r[0]) or(op('Eq',l[0],r[0])and op('Gt',l[1],r[1]))
    else:strict=op('Gt',l,r)
    if strict:return 'IMPOSSIBLE',(),'strict',False
    return 'HOLD',(),'overlap',False

def run(op,sites,a,b,rom,method,trace):
    simple=method=='Direct'
    if simple:
        bins=direct(op,sites,a,b)
        n=len(sites)
    else:
        bins=project(op,sites,a,b)
        n=len(bins)
    trace['bins']=n
    high=method=='Far'
    flexible=method in ('Orbit','Relay')
    # If the reserve cannot cover two passes, keep only the stronger calculation.
    if flexible:
        high=op("Gt",op("Add",op('Mult',11,len(sites)),op('Mult',69,n)),21976)
    while True:
        t,hit=sums(op,bins,rom,high)
        trace['attempts']+=1
        if simple and all(op('Eq',z,0)for z in t[1:]):
            # A retained zero needs a true-zero witness. No other retained numerator
            # can occur when every actual projected signed sum vanishes.
            rom.begin()  # free the low entries before the exact-zero projection
            check=project(op,sites,a,b)
            hit=[any(op('NotEq',co[j],0)for s,co in check)for j in range(1,5)]
        f=FP if high else FAST
        if not any(hit):
            y,w,route,risk='YES',(0,0,0,0),'zero',False
            vals=(0,0,0,0)
        else:
            vals=centers(op,t,high)
            y,w,route,risk=decide(op,vals,high,hit,method=='Orbit' and not high)
        trace['stages'].append((f,tuple(t),vals,tuple(hit),y,w,route,risk))
        if high or not flexible or (y!='HOLD'and not risk):return y,w
        high=True
