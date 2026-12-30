"""Independent full-cap Quartz arithmetic and packet audit. No reader imports."""
from functools import lru_cache
from pathlib import Path
from runpy import run_path

ROOT=Path(__file__).resolve().parent.parent
T=run_path(str(ROOT/'plane_truth/oracle.py'))
G=run_path(str(ROOT/'plane_math/audit.py'))
S=1<<344
DM=(56*2048<<110)+1
DN=(56*262144<<110)+1
QUERIES=G['QUERIES']
INDEX={q:i for i,q in enumerate(QUERIES)}
PRICE=G['TARIFF']

def need(ok,msg):
    if not ok:raise ValueError(msg)

@lru_cache(maxsize=1)
def _canonical():
    ticks=sorted({a*x for a in range(-16,17)for x in range(-128,129)})
    need(len(ticks)==1913,'axis alphabet')
    ranks={t:i for i,t in enumerate(ticks)}
    direct=[None]*4097
    wire=bytearray(69649)
    for i,(x,y) in enumerate(QUERIES):
        j=2*((x+16)*33+y+16)
        wire[j:j+2]=bytes((1+i//18,i%18))
        wire[2178+2*i:2180+2*i]=bytes((y+16,G['DINDEX'][x,y]))
    for j,t in enumerate(range(-2048,2049)):
        wire[3266+2*j:3268+2*j]=ranks.get(t,65535).to_bytes(2,'little')
    for i,t in enumerate(ticks):
        lo,hi=T['_weight'](t,384)
        need(lo>>150==hi>>150,'unresolved Q234 floor')
        direct[t+2048]=v=lo>>150
        wire[11460+30*i:11490+30*i]=v.to_bytes(30,'little')
    return bytes(wire),tuple(direct)

def verify_rom(buf):
    """Verify every byte and return weights[t+2048], None outside the alphabet."""
    wire,weights=_canonical()
    need(buf==wire,'noncanonical Quartz ROM')
    return weights

def _exclude(box,words,mask,C):
    C.update(Compare=1)
    if mask==15:return False
    dl,dh=box[0]
    d,t=dl+dh,dh-dl
    C.update(Add=1,Sub=1)
    total=[0,0]
    tiny=True
    for (lo,hi),w in zip(box[1:],words,strict=True):
        size=max(abs(lo),abs(hi))<<127
        tiny &= size<=dl
        a=(lo+hi)<<126
        p=abs(a-d*G['_unit'](w))
        # Floor the entire lower bound before the nonnegative clamp.
        left=max(0,(2*dl*p-t*abs(a))//d-((hi-lo)<<126))
        normal=int((w&32767)>=128)
        C.update(abs=4,max=2,LShift=3+normal,Compare=4,Add=4+normal,Sub=4+normal,
                 Mult=5,USub=2+int(w>=32768),FloorDiv=1,BitAnd=1+normal,RShift=normal)
        v=p+abs(a)
        C['wide']+=int(v.bit_length()+t.bit_length()>511)+2*int((v*t).bit_length()>511)
        for j,x in enumerate((10*left,size)):
            term=x*x
            C['wide']+=int(2*x.bit_length()>511)+int(max(term,total[j]).bit_length()>511)
            total[j]+=term
    if not tiny:C.update(Compare=1,wide=int(max(total).bit_length()>511))
    return tiny or total[0]>total[1]

def verify(rows,q,weights,tree,event):
    """Verify all fields and the full native event for q. Return True or raise."""
    need(type(rows) in (tuple,list) and len(rows)==2048,'rows')
    need(weights is _canonical()[1] or weights==_canonical()[1],'axis weights')
    groups=T['_project'](rows,q)  # validates row and query domains
    truth=T['_prepared'](groups)
    mask=sum(1<<j for j in range(4) if all(not v[j]for _,_,v in groups))
    a,b=q
    d=u=v=w=z=0
    for x,y,i,j,k,l in rows:
        product=weights[a*x+2048]*weights[b*y+2048]
        d+=product
        u+=i*product
        v+=j*product
        w+=k*product
        z+=l*product
    mass=d>>124
    vals=tuple(t>>124 for t in (u,v,w,z))
    db=mass.bit_length()-40
    nb=max(0,max(map(abs,vals)).bit_length()-39)
    need(310<=db<=321 and nb<=329,'packing exponents')
    code=mass>>db
    coeff=tuple(t>>nb for t in vals)
    raw=code+(nb<<200)+(mask<<216)+((db-310)<<220)
    raw+=sum((t%(1<<40))<<(40*j)for j,t in enumerate(coeff,1))
    page,index=divmod(INDEX[q],18)
    at=page*512+index*28
    need(len(tree)==15872 and tree[at:at+28]==raw.to_bytes(28,'little'),'packed entry')
    need(all(not any(tree[512*i+28*min(18,544-18*i):512*(i+1)])for i in range(31)),'record padding')
    box=[((code<<db)-DM,((code+1)<<db)+DM-1)]
    box.extend((0,0) if mask&(1<<j) else ((t<<nb)-DN,((t+1)<<nb)+DN-1)
               for j,t in enumerate(coeff))
    lower,upper=zip(*box[1:])
    need(truth.contains(*box[0],lower,upper,S),'true enclosure')
    words,ok,C=G['gate'](box)  # exhaustive BF16 grid search and corner test
    n=4-mask.bit_count()
    C.update(rom=1,Add=3+2*n,Sub=2+2*n,LShift=6+2*n,BitAnd=4)
    def cost():return sum(PRICE[k]*C[k] for k in PRICE)
    vote=dict(action='atlas',scale=S,box=box,words=words,ok=ok,cost=cost())
    neg=None
    if ok:
        outcome,reason='YES','atlas'
        need(truth.check(words)[0]=='PASS' and truth.feasibility=='POSSIBLE','unsafe delivery')
    else:
        bad=_exclude(box,words,mask,C)
        outcome,reason=('IMPOSSIBLE','impossible') if bad else ('HOLD','box')
        neg=dict(rule='relative_denominator_or_subnormal',nonzero=mask!=15,
                 impossible=bad,cost=cost())
        vote['negative']=neg
        if bad:need(truth.feasibility=='IMPOSSIBLE','unsafe exclusion')
    expected=dict(status='YES' if ok else 'HOLD',outcome=outcome,words=words if ok else (),
                  reason=reason,visits=[page+1],opens=[],attempts=1,credits=cost(),
                  units={k:C[k] for k in PRICE},trace=[vote],rom_bytes=2,denied=None,negative=neg)
    need(cost()<=24576 and isinstance(event,dict),'budget or event')
    for k,val in expected.items():
        need(k in event and event[k]==val,'event field '+k)
    need(event['trace'][0]['ok'] is ok,'gate boolean')
    return True
