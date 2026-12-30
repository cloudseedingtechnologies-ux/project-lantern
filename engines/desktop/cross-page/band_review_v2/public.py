"""Independent synthetic inputs and isolated arithmetic mock, without reader imports."""
from collections import Counter
from decimal import Decimal,localcontext
from functools import lru_cache
from math import comb

QUERY=tuple((a,b) for a in range(-16,17) for b in range(-16,17)if 0<abs(a)+abs(b)<=16)
C=1<<126
S=1<<344

@lru_cache(None)
def exp(t):
    with localcontext() as ctx:
        ctx.prec=115
        return (Decimal(t)/512).exp()

@lru_cache(None)
def axis(t):
    with localcontext() as ctx:
        ctx.prec=115
        return int(exp(t)*(1<<234))

def solve(target,origin=58):
    # Four signed channels sharing a thirteenth difference. Only zero-value
    # rows are moved to tune D across the 10/11-quantum decision boundary.
    signal=[]
    for j in range(14):
        v=4*comb(13,j)*(-1)**j
        while v:
            a=max(-128,min(128,v))
            signal.append((j,a))
            v-=a
    with localcontext() as ctx:
        ctx.prec=95
        desired=Decimal('1.1')*4*C*(exp(1)-1)**13+Decimal(target)
        count=Counter()
        moves=[]
        # Every elementary reassignment conserves row count. Its exact gain
        # is exp(origin/512) times a product of positive differences.
        for degree in range(2,9):
            for power in range(9 if degree<8 else 3):
                j=power if degree<8 else 8-power
                steps=[1<<((j+i)//degree)for i in range(degree)]
                poly=Counter({origin:1})
                gain=exp(origin)
                for d in steps:
                    nxt=Counter()
                    for k,v in poly.items():
                        nxt[k+d]+=v
                        nxt[k]-=v
                    poly=nxt
                    gain*=exp(d)-1
                for k,v in poly.items():
                    count[k]+=max(0,-v)
                moves.append((gain,poly))
        spare=2048-len(signal)-sum(count.values())
        rest=desired-sum(exp(x) for x,v in signal)-sum(n*exp(x)for x,n in count.items())
        t=max(x for x in range(-128,128) if spare*exp(x)<=rest)
        delta=exp(t+1)-exp(t)
        up=int((rest-spare*exp(t))/delta)
        count[t]+=spare-up
        count[t+1]+=up
        gap=rest-spare*exp(t)-up*delta
        for gain,poly in sorted(moves,key=lambda p:-p[0]):
            if gain<=gap:
                count.update(poly)
                gap-=gain
        if gap<0 or min(count.values())<0 or not 0<=up<=spare:raise ValueError('fixture')
        signal.extend((x,0)for x,n in count.items()for _ in range(n))
        if len(signal)!=2048:raise ValueError('row count')
        return tuple(signal),gap

def rows_for(signal,q,partial=False):
    a,b=q
    if abs(a)==1:point=lambda x:(a*x,0)
    elif abs(b)==1:point=lambda x:(0,b*x)
    else:raise ValueError(q)
    return tuple((*point(x),v,-v,0 if partial else v,-v)for x,v in signal)

def raw(rows,q):
    # Group by y before applying that axis factor. The audit contracts every
    # row separately and gets its floors from the independent Padé oracle.
    rowsum={}
    witness={}
    a,b=q
    for x,y,*z in rows:
        p=rowsum.setdefault(y,[0]*5)
        v=witness.setdefault(a*x+b*y,[0]*4)
        for j,w in enumerate((1,*z)):p[j]+=w*axis(a*x)
        for j,w in enumerate(z):v[j]+=w
    fields=[sum(axis(b*y)*v[j]for y,v in rowsum.items())>>124 for j in range(5)]
    mask=sum(1<<j for j in range(4) if not any(v[j]for v in witness.values()))
    return fields,mask

def center_word(n,d):
    x=min(abs(n),d*(1<<133))
    s=max(0,(x//d).bit_length()-8)
    div=d<<s
    k,r=divmod(x,div)
    k+=int(2*r>div or (2*r==div and k%2))
    w=k+128*s
    return w+(32768 if n<0 and w else 0)

def unit(w):
    sign=-1 if w&32768 else 1
    e,m=divmod(w&32767,128)
    return sign*(m if e==0 else (128+m)<<(e-1))

def vote(fields,mask,powers):
    box=[]
    for j,(v,s)in enumerate(zip(fields,powers,strict=True)):
        e=(56*(1<<110)*(262144 if j else 2048))+1
        value=v>>s
        box.append((0,0)if j and (mask>>(j-1))&1 else
                   ((value<<s)-e,((value+1)<<s)-1+e))
    dl,dh=box[0]
    den=dl+dh
    words=tuple(center_word((l+h)*C,den) for l,h in box[1:])
    ticks=tuple(map(unit,words))
    good=True
    for d in (dl,dh):
        loss=sum(max((100*d*w-99*l*C)**2,(100*d*w-99*h*C)**2)
                 for w,(l,h) in zip(ticks,box[1:],strict=True))
        if loss>100*sum((w*d)**2 for w in ticks):good=False
    stage=dict(box=box,scale=S,ok=good,words=words)
    if good:return stage,'YES'
    tiny=True
    left=right=0
    for w,(l,h) in zip(ticks,box[1:],strict=True):
        a=(l+h)*C
        gap=abs(a-w*den)
        penalty=((gap+abs(a))*(dh-dl)+den-1)//den
        low=max(0,gap-(h-l)*C-penalty)
        size=max(abs(l),abs(h))*2*C
        left+=(10*low)**2
        right+=size**2
        tiny &= size<=dl
    bad=bool(mask!=15 and (tiny or left>right))
    stage['negative']=dict(nonzero=mask!=15,impossible=bad,rule='relative_denominator_or_subnormal')
    return stage,'IMPOSSIBLE' if bad else 'HOLD'

def fixture(rows,q,code):
    fields,mask=raw(rows,q)
    db=fields[0].bit_length()-40
    nb=max(0,max(abs(t)for t in fields[1:]).bit_length()-39)
    page,j=divmod(QUERY.index(q),18)
    at=page*512+j*28
    shifts=(db,nb,nb,nb,nb)
    hi=[z>>s for z,s in zip(fields,shifts,strict=True)]
    packed=sum((z%(1<<40))<<(40*k) for k,z in enumerate(hi))
    packed|=(mask<<216)+((db-310)<<220)+(nb<<200)
    base=bytearray(15872)
    base[at:at+28]=packed.to_bytes(28,'little')
    tree=base.copy()
    tree[at+26]|=2*code
    bits,index=(32,code-1)if code<33 else(16,code-33)
    slots=[(31,j)for j in range(112,512)]
    slots.extend((i,j)for i in range(1,31) for j in range(504,512))
    path=[page+1]
    chunk=b''.join(((v>>(s-bits))&((1<<bits)-1)).to_bytes(bits//8,'little')
                  for v,s in zip(fields,shifts,strict=True))
    start=index*len(chunk)
    for i,b in enumerate(chunk):
        slot,k=slots[start+i]
        tree[512*(slot-1)+k]=b
        if slot not in path:path.append(slot)
    first,old=vote(fields,mask,shifts)
    if old!='HOLD':raise ValueError(('initial decision',old))
    second,decision=vote(fields,mask,tuple(s-bits for s in shifts))
    e=dict(visits=path,opens=[],denied=None,attempts=2,trace=[first,second],
           outcome=decision,status='YES' if second['ok']else'HOLD',
           words=second['words'] if second['ok'] else (),negative=second.get('negative'))
    return bytes(base),bytes(tree),e


def masked_rows(signal):
    # Equal projected ticks at different two-axis keys. The true third
    # channel vanishes. Force its rounded product sum to be strictly negative.
    rows=list(rows_for(signal,(1,1),True))
    t=next(x for x,n in Counter(x for x,v in signal if not v).items()
           if n>1 and axis(x-1)*axis(1)!=axis(x)*axis(0))
    i,j=[k for k,r in enumerate(rows) if r==(t,0,0,0,0,0)][:2]
    sign=1 if axis(t-1)*axis(1)<axis(t)*axis(0) else -1
    rows[i]=(t,0,0,0,-sign,0)
    rows[j]=(t-1,1,0,0,sign,0)
    return tuple(rows)
