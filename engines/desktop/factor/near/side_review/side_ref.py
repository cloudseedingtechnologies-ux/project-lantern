"""Side102 offline wire and nearestness checks. Independent of candidate code and panels."""
from bisect import bisect_left
from functools import lru_cache
from hashlib import sha256
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

def check(ok,msg):
    if not ok:raise ValueError(msg)

P=Path(__file__).resolve().parents[1]/'duplex_review/duplex_ref.py'
check(sha256(P.read_bytes()).hexdigest()=='0f1f39e5414bd0bf9246904d29d39b7bb51cbcdf3c43714c74b8f7239328acb4',
      'sealed Duplex dependency')
spec=spec_from_file_location('_side_duplex_reference',P)
duplex=module_from_spec(spec)
spec.loader.exec_module(duplex)
table=duplex.table
QUERIES=duplex.QUERIES

# Every finite nonnegative level from zero through the largest physical magnitude.
_grid=[0]
for w in range(0x3f80):
    _grid.append(_grid[-1]+(1<<max(0,w//128-1)))
check(_grid[-1]==1<<133,'grid endpoint')
MID=tuple(x+y for x,y in zip(_grid,_grid[1:]))

def contact(x,f):
    """Return the doubled midpoint in range via a sorted grid, independent of bit tests."""
    p=1<<(f-1)
    j=bisect_left(MID,(abs(x)-1+p-1)//p)
    if j<len(MID) and MID[j]*p<=abs(x)+1:
        return MID[j]
    return None

def compare(n,d,t,bits):
    """One test of the true magnitude side. Zero denotes an undecided interval."""
    y=abs(n)<<127
    if (y<<bits)>t*(d<<bits)+d:return 1
    if (y<<bits)<t*(d<<bits)-d:return -1
    return 0

def resolve(x,t,n,d,values,i,refine):
    sign=1 if n>0 else -1
    check(n!=0 and x*n>0,'contact sign')
    side=compare(n,d,t,109)
    if side:route='q250'
    elif (abs(n)<<127)==t*d and all((sign*g[i+1]<<127)==t*g[0] for g in values):
        route='tie'
    else:
        den,cols=refine()
        check(cols[i]*n>0,'refined sign')
        side=compare(cols[i],den,t,512)
        if not side:return x,'unknown'
        route='q656'
    new=sign*((t<<101)+side)
    check(abs(new-x)<=2 and abs(new)<=1<<235,'corrected range')
    return new,route

@lru_cache(1)
def _forecast(raw):
    mask,base=duplex.survey(raw)
    g=duplex.grouped(raw)
    result=[]
    for q in QUERIES:
        (centers,f,r,m),low=base[q]
        corrected=list(centers)
        channels=[]
        high=None
        def refine():
            nonlocal high
            if high is None:
                w=duplex.powers(abs(q))
                high=duplex.totals(g,lambda k:w[128+(k if q>0 else -k)])
            return high
        for i,x in enumerate(centers):
            t=contact(x,f)
            if mask>>i&1:route='zero'
            elif f==498:route='marked' if t is None else 'unknown'
            elif t is None:route='away'
            else:
                d,nums=low
                corrected[i],route=resolve(x,t,nums[i],d,g.values(),i,refine)
            channels.append(route)
        result.append(((tuple(corrected),f,r,m),tuple(channels)))
    return tuple(result)

def _verified(raw,packet,rom):
    check(len(raw)==20480 and len(packet)==15872 and len(rom)==69649,'length')
    check(rom==table(),'ROM')
    rows=_forecast(bytes(raw))
    for q,((x,f,r,m),_) in zip(QUERIES,rows,strict=True):
        i=512*(abs(q)-1)+256*int(q>0)
        slot=packet[i:i+256]
        check(slot[:2]==bytes((m,f==498)) and slot[254:]==b'\0\0',('slot',q))
        y=tuple(int.from_bytes(slot[j:j+63],'little',signed=True)for j in (2,65,128,191))
        check(y==x,('centers',q))
    check(not any(packet[8192:]),'unused records')
    return rows

def layout(raw,packet,rom):
    """Return all centers, radii, masks, fractions and one-based physical record numbers."""
    return {q:(box,[abs(q)]) for q,(box,_) in zip(QUERIES,_verified(raw,packet,rom),strict=True)}

def routes(raw,packet,rom):
    """Per-lane evidence. Unknown is conservative, with no alternative marked oracle."""
    return {q:k for q,(_,k) in zip(QUERIES,_verified(raw,packet,rom),strict=True)}

def certified(raw,packet,rom):
    """True exactly when all four nearest-even numeric results are certified, using +0."""
    return {q:'unknown' not in k for q,k in routes(raw,packet,rom).items()}
