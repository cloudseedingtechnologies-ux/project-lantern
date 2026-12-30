"""Whole-reader comparisons at structural and price boundaries."""
from pathlib import Path
import sys,hashlib,json,itertools
from collections import Counter
from math import comb
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import need,sha,data,update,quote,PINS,x,sc,ck,spec,fast,BANK
Q=[(a,b)for a in range(-16,17)for b in range(-16,17)if 1<=abs(a)+abs(b)<=16]
EDGE=[(16,0),(-16,0),(0,16),(0,-16),(1,0),(0,1),(8,8),(-8,-8),(8,-8),(-8,8),(15,1),(1,-15),(-6,1),(-13,-3)]
def count_classes(t):
    # Whole powers and near-maximal low-bit fields spanning the 12 count classes.
    first=[1<<j for j in range(11) if j!=t]
    sizes=first+[3,7,15,31,63,127]
    sizes+=[2048-sum(sizes)]
    pts=[(-128,-128),(-128,128),(128,-128),(128,128)]
    pts.extend((i*19%257-128,i*33%257-128)for i in range(1,len(sizes)-3))
    need(len(set(pts))==len(sizes)and min(sizes)>0,'class sizes')
    return [(a,b,128 if j&1 else -128,-128 if j&2 else 128,0 if j<12 else 1,-128)for j,((a,b),n)in enumerate(zip(pts,sizes))for _ in range(n)]

def corner(n):
    # Occupancy pattern including the axis endpoints and projection collisions.
    pts=[(-128,-128),(128,128),(128,-128),(-128,128)][:n]
    seen=set(pts)
    for i in range(257*257):
        if len(pts)==n:break
        p=(i*173%257-128,(i//257+i*29)%257-128)
        if p not in seen:seen.add(p);pts.append(p)
    return [(*pts[j%n],-128 if (j%n)%3 else 128,128,0,-1 if j%n==n-1 else 0)for j in range(2048)]

def contacts(n,mid):
    # Four vanishing directions in all lanes, verifying sixteen signed records.
    # An odd shift is a genuine midpoint. Zero is a different direct exit.
    pairs=((1,0),(0,3),(7,-7),(19,-38))
    pts=[]
    for digits in itertools.product((0,1),repeat=4):
        x,y=map(sum,zip(*[(t*a,t*b)for t,(a,b)in zip(digits,pairs)]))
        pts.append((x,y,1 if sum(digits)%2==0 else -1))
    need(len({z[:2] for z in pts})==16,'disjoint product')
    used={v[:2]for v in pts}
    for r in corner(n+16):
        if len(pts)==n:break
        if r[:2] not in used:
            pts.append((*r[:2],0));used.add(r[:2])
    need(2048%n==0 and len(pts)==n,'sites')
    rows=[];c=2048//n
    for x,y,r in pts:
        z=r+(257*c//4 if mid else 0)
        u,v=divmod(z,c)
        for k in range(c):
            t=u+(k<v)
            rows.append((x,y,t,-t,t,-t))
    return rows

def tiny(amp):
    rows=[]
    for i in range(14):
        z=amp*comb(13,i)*(-1)**i
        while z:
            k=max(-128,min(127,z));z-=k
            rows.append((i-6,0,k,0,0,0))
    return rows+[(0,0,0,0,0,0)]*(2048-len(rows))

def wave(d=42):
    p=[1]
    for _ in range(d):
        def poly(j):return [x-y for x,y in zip(p+[0]*j,[0]*j+p)]
        p=min((sum(map(abs,v)),j,v) for j in range(1,13)for v in [poly(j)])[2]
    return p
def scores(n,p,radial=False):
    # Determine exactly J sites and P bins for q=(15,1) or q=(4,1).
    a=4 if radial else 15
    body=wave(40 if radial else 42)
    if radial:body=[x-2*y for x,y in zip(body+[0]*180,[0]*180+body)]
    if len(body)>p:body=[1,-1]
    t0=len(body)//2
    focus=dict(enumerate(body,-t0))
    ticks=list(focus)
    k=(a+1)*128
    for i in range(2*k+1):
        if len(ticks)==p:break
        z=(i*151)%(2*k+1)-k
        if z not in focus:ticks.append(z)
    if len(ticks)<p:
        for z in range(-k,k+1):
            if len(ticks)==p:break
            if z not in ticks:ticks.append(z)
    need(len(set(ticks))==p,'projected support')
    extra=[];rows=[]
    for z in ticks:
        eligible=[(x,z-a*x)for x in range(-128,129)if abs(z-a*x)<=128]
        key=eligible[(z*53)%len(eligible)]
        extra.extend(t for t in eligible if t!=key)
        h=focus.get(z,0)
        while True:
            d=max(-127,min(127,h));h-=d
            rows.append((*key,128,d,-d,-128))
            if not h:break
    rows.extend((*t,128,0,0,-128) for t in extra[:n-p])
    check=2048-len(rows)
    need(check>=0 and len(set(r[:2]for r in rows))==n,'site occupancy')
    return rows+[(*rows[0][:2],128,0,0,-128)]*check

def cases():
    yield 'fixed',[(128,-128,128,-128,1,-1)]*2048,EDGE
    for n in [2,14,15,16,64,257,1024,1025]:yield 'sites%04d'%n,corner(n),Q if n==15 else EDGE
    for j in (9,10):yield 'classes'+str(j),count_classes(j),Q
    for n,mid in ((16,1),(512,1),(1024,0)):
        yield 'four'+str(n),contacts(n,mid),[(2,1),(-2,-1),(1,1),(-1,-1),*EDGE]
    for j in (1,2,3,4,7,8):yield 'tiny'+str(j),tiny(j),[(1,0),(-1,0),(1,15),(0,1),(2,1)]
    for p in (226,227,228,287,288,308,309,402,403,408,497,498,559,897,898,1024):
        yield 'grain'+str(p),scores(p,p),[(15,1),(-15,-1),(1,0)]
    for p in (163,164,211,212,313,314,400,401,850,851):
        yield 'fill'+str(p),scores(1024,p),[(15,1),(-15,-1)]
    yield 'radial',scores(920,920,True),[(4*i,i)for i in range(-3,4)if i]

def projection(s,a,b,c):
    # Recompute using ordinary signed coordinates and the independent packet
    # traversal. Compare the ordered groups and the pre-sum tariff state.
    merged={}
    for i,j,v in ck.decode(s.packet):
        z=merged.setdefault(a*i+b*j,[0]*5)
        for k in range(5):z[k]+=v[k]
    pairs=[]
    for fn in (sc.project,fast.project):
        m=spec.Meter(24576);rom=spec.Reader(BANK,m)
        obs=fn(m.op,s.packet,s.n,a,b,rom)
        need(obs==list(merged.items()),'bins')
        pairs.append((m.credits,m.units,rom.count,rom.size,m.mul_width,m.width))
    need(pairs[0][:-1]==pairs[1][:-1],'prefix debit')
    e,f=pairs
    need(e[5]==f[5] or (s.n>14 and e[5]<=19 and f[5]==1),'omitted width')
    c['temporary_width_differences']+=e[5]!=f[5];c['projection_checks']+=1
    return len(merged)

def run():
    meta=[];prefixes=set();types=set();units=Counter();branches=Counter()
    h=hashlib.sha256();peak=Counter();declines=Counter();plans=Counter()
    for name,rows,qs in cases():
        need(len(rows)==2048,'length')
        raw=spec.old.pack(rows)
        # A short declared batch keeps the small-case pressures on the grouped path.
        obj=x.make(raw,len(qs));s=obj.state;grouped=obj.route=='Arc12'
        if grouped:
            terms=tuple(x.arc.witness.proofs(s.packet))
            for i in range(12):
                if int.from_bytes(s.packet[8+i*2:10+i*2],'little'):types.add(i)
            if name.startswith('four'):need(len(terms)==16,'witness count')
            if name=='four1024':need(s.used==7680,'saturated packet')
        else:
            need(name=='sites1025','route')
            terms=()
        prices=[];c=Counter()
        for i,(a,b)in enumerate(qs):
            t=x.response(obj,a,b)
            u=fast.response(obj,a,b)
            need(t==u and data(t)==data(u),('full',name,a,b,{k:(t[k],u[k])for k in t if t[k]!=u[k]}))
            paid=t['credits']
            need(quote(t['units'])==paid and 0<paid<=24576 and t['denied']is None,'price')
            prices.append(paid)
            update(h,t)
            c[t['decision']]+=1;branches[obj.route]+=1
            for field in ('width','mult','credits','visits','prefix','extra','loads','public_reads'):
                peak[field]=max(peak[field],t.get(field,0))
            if grouped:
                need(paid<=t['reserve'],'reserve')
                labels='/'.join(map(str,t['plan'])) or 'direct'
                plans[labels]+=1
                for item in t['stages']:c['F'+str(item[0])]+=1
                c['fixes']+=len(t['fixes']);c['direct']+=t['direct']
                prefixes.add(t['prefix'])
                if not t['direct']and not t['zero_prefix']:
                    p=projection(s,a,b,units)
                    need(p==t['bins'],'projection count')
                    if name.startswith(('grain','fill'))and i==0:
                        need(p==int(name[5:]if name.startswith('grain')else name[4:]),'controlled scores')
            caps=[paid,paid-1,0]
            if i==0 and name in ('four16','sites14','tiny4','fixed'):
                # All intermediate sub-caps, including cuts inside a multi-credit op.
                caps=range(paid+1)
            for cap in caps:
                p=x.response(obj,a,b,cap)
                f=fast.response(obj,a,b,cap)
                need(p==f and data(p)==data(f),('cut',name,a,b,cap))
                need(quote(p['units'])==p['credits']<=cap,'subcap ledger')
                if cap<paid:
                    need(p['decision']=='HOLD'and not p['words']and p['denied']and not p.get('stages'),'partial')
                    declines[p['denied']]+=1
                else:
                    q=dict(p,cap=24576)
                    need(q==t,'exact')
                update(h,p)
                units['subcaps']+=1
        meta.append(dict(name=name,addresses=len(qs),route=obj.route,wire=sha(raw),packet=sha(s.packet),
                    claims=len(terms),used=s.used if grouped else 15872,price=sum(prices),peak=max(prices),stats=c))
    need(set(types)==set(range(12)) and len(plans)==6,'coverage')
    return dict(streams=meta,branches=branches,plans=plans,maximum=peak,types=sorted(types),prefixes=sorted(prefixes),
                budget_and_projection=units,denied=declines,trace=h.hexdigest())
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
