"""Bounded arithmetic for Horizon. op() is the tariff boundary.
Wire field placement, index generation, visit sets, loop and mode control are structural.
"""
from spectrum import PREC
from compact import decode,header
UNIT={f:1<<f for f in PREC}
BIGMASK=(1<<336)-1
HALF=(1<<266)-1
FULL=(1<<532)-1
BIG={f:15<<f for f in PREC}
TINY={f:1<<(f-1)for f in PREC}
def axis(data,k):
    p=2*(k+128)
    return int.from_bytes(data[p:p+2],'little',signed=True)
def project(op,packet,n,a,b,rom):
    slots=[None]*4097
    live=[]
    table=op('Gt',n,14)
    if table:xrow=rom.axis(a);yrow=rom.axis(b)
    for x,y,co in decode(packet):
        if table:s=op('Add',axis(xrow,x),axis(yrow,y))
        else:s=op('Add',op('Mult',a,x),op('Mult',b,y))
        at=s+2048
        prev=slots[at]
        if op('Eq',0 if prev is None else prev[0],0):
            slots[at]=list(co)
            live.append((s,slots[at]))
        else:
            for j in range(5):prev[j]=op('Add',prev[j],co[j])
    return live
def classes(op,ns,P,lean):
    if not lean:return [0]*4
    k=op('LShift',P,1)
    # A merged numerator can only be active at scores touched by an active site.
    # Visit all terms only when this upper bound justifies the extra comparisons.
    return [2 if op('Eq',n,0) else 1 if op('LtE',op('Mult',n,3),k)else 0 for n in ns]
def sums(op,groups,rom,f,policy):
    rom.start(f)
    high=f==532
    t=[0,0,0,0,0]
    u=[0,0,0,0,0]
    hit=[True,False,False,False,False]
    mask=[0,*policy]
    for s,co in groups:
        h=op('RShift',s,6)+32
        i=op('BitAnd',s,63)+65
        if high:
            a,b=rom.large(h)
            c,d=rom.large(i)
            z=op('Mult',a,c)
            w=op('RShift',z,336)
            lo=op('BitAnd',z,BIGMASK)
            lo=op('Add',lo,op('RShift',op('Mult',a,d),248))
            lo=op('Add',lo,op('RShift',op('Mult',c,b),424))
        elif f==348:w=op('RShift',op('Mult',rom.medium(h),rom.medium(i)),506)
        else:w=op('Mult',rom.near(h),rom.near(i))
        for j,v in enumerate(co):
            if mask[j]==2:continue
            if mask[j]==1 or not hit[j]:
                if op('Eq',v,0):continue
                hit[j]=True
            t[j]=op('Add',t[j],op('Mult',w,v))
            if high:u[j]=op('Add',u[j],op('Mult',lo,v))
    if high:t=[op('Add',op('LShift',x,336),y) for x,y in zip(t,u)]
    return t,hit[1:]

def digit(op,x,s,d,h,l):
    v=op('LShift',x,s)
    q=op('FloorDiv',v,d)
    r=op("Sub",v,op("Add",op("LShift",op("Mult",h,q),336),op("Mult",l,q)))
    return q,r

def centers(op,t,f):
    high=f==532
    d=t[0];ans=[]
    if high:h=op('RShift',d,336);l=op('BitAnd',d,BIGMASK)
    for x in t[1:]:
        if high:
            q,r=digit(op,x,327,d,h,l)
            p,s=digit(op,r,331,d,h,l)
            y=op('Add',op('LShift',q,331),p)
        else:
            v=op("LShift",x,126+f)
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

def decide(op,ts,f,signs,guard):
    """Caller has established exact nonzero from projected sums or an exact integer witness."""
    high=f==532
    xs=[op("abs",v)for v in ts]
    peak=op('max',*xs)
    large=op("GtE",peak,BIG[f])
    if not large and op('LtE',op('Add',peak,2),TINY[f]):return 'IMPOSSIBLE',(),'tiny',False
    start=(0,0) if high else 0
    pos=start
    bound=0
    terms=[];words=[]
    contact=0
    for j,(x,t) in enumerate(zip(xs,ts)):
        k,w,danger=round_word(op,x,t,f,large,guard and signs[j])
        if danger:contact|=1<<j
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
    else:yes=op("LtE",pos,op("LShift",bound,2*f))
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

def reserve(op,n,p,style):
    if style=='Light':return (105,),False
    u=op('Mult',7,n)
    if style!='Mono':
        # Includes both stage constants, all masks, dispatch, and the two axis lookups.
        if op('LtE',op('Add',u,op('Mult',68,p)),21576):
            return (105,532),op('LtE',op('Add',u,op('Mult',88,p)),21576)
        if op('LtE',op('Add',u,op('Mult',49,p)),22526):return (532,),False
        if op('LtE',op('Add',u,op('Mult',38,p)),22376):
            return (105,348),op('LtE',op('Add',u,op('Mult',58,p)),22376)
    if op('LtE',op('Add',u,op('Mult',19,p)),23326):return (348,),False
    return (105,),False
def constant(op,bins,j):
    # A rational lane after projection requires these cross products to agree.
    _,first=bins[0]
    for _,co in bins:
        if op('NotEq',op('Mult',first[0],co[j+1]),op('Mult',co[0],first[j+1])):return False
    return True
def run(op,packet,a,b,rom,style,trace):
    n,ns,fixed=header(packet)
    lean=style!='Plain'
    if lean and all(op('Eq',v,0)for v in ns):
        trace['zero_prefix']=True
        return 'YES',(0,0,0,0)
    bins=project(op,packet,n,a,b,rom)
    p=len(bins)
    trace['bins']=p
    levels,cross=reserve(op,n,p,style)
    policy=classes(op,ns,p,lean)
    trace['plan']=levels
    trace['can_prove']=bool(cross and lean)
    trace['classes']=policy
    for idx,f in enumerate(levels):
        t,hit=sums(op,bins,rom,f,policy)
        trace['attempts']+=1
        retry=idx+1<len(levels)
        if not any(hit):
            y,w,route,risk='YES',(0,0,0,0),'zero',0
            vals=(0,0,0,0)
        else:
            vals=centers(op,t,f)
            guard=[z and not (lean and fixed&(1<<j))for j,z in enumerate(hit)]
            y,w,route,risk=decide(op,vals,f,guard,True)
        trace['stages'].append((f,tuple(t),vals,tuple(hit),y,w,route,risk))
        if not retry:return y,w
        if y!='HOLD':
            if not risk:return y,w
            if cross and lean and all(constant(op,bins,j)for j in range(4)if risk&(1<<j)):
                trace['proved_contact']=True
                return y,w
