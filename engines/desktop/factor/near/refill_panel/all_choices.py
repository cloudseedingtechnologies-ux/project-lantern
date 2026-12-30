"""Finite integer checks of the fixed template book. Independent of any OS draw.
Use the witness.py exponential bounds, without importing a candidate reader.
"""
from pathlib import Path
from collections import Counter
from functools import lru_cache
from itertools import product
import json,sys
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE))
from witness import ex,expfloor,need,digest

def series(f,n,terms):
    out=[0]*256
    for more,shift,m in terms:
        p={shift:m}
        for step in f[:n]+more:
            q=Counter()
            for key,value in p.items():
                q[key+step]+=value
                q[key]-=value
            p=q
        for j,x in p.items():out[j]+=x
    return out

@lru_cache(None)
def sig(c):
    l=h=0
    for k,x in enumerate(c,-128):
        u,v=ex(k)
        l+=min(u*x,v*x)
        h+=max(u*x,v*x)
    return l,h

def bounds(mass,cols):
    # Inputs are unrotated. The nearest numerical vector has first word one.
    den=sig(mass)
    S=1<<480
    low=high=0;delta=0
    for j,c in enumerate(cols):
        u,v=sig(c)
        a=min((u<<606)//d for d in den)
        b=max(-((-v<<606)//d) for d in den)
        z=S if j==0 else 0
        delta+=max(abs(a-z),abs(b-z))
        low+=200*z*a-100*z*z-99*max(a*a,b*b)
        high+=200*z*b-100*z*z-99*(min(a*a,b*b)if a*b>0 else 0)
    need(delta<S//8,'rounded word under any signed combination')
    return low>>560,-((-high)>>560)

def product_sums(weights,cols):return [sum(x*y for x,y in zip(weights,c)) for c in cols]

def packets(book,side):
    # Any possible H4 lane is ±(x ± y ± z ± w). Siblings act separately on the signs.
    protected=set(book['aligned'])
    need(len(protected)==len(book['aligned'])==719,'aligned count')
    allcol=list(side.values())
    order={k:i for i,k in enumerate(side)}
    pm=list(product((-1,1),repeat=3))
    d,e=book['counts'];x,y=book['coordinates']
    total=Counter()
    selected=[(order[tuple(a)],order[tuple(b)])for i,(a,b) in enumerate(book['choices'])if i in protected]
    columns=[d,e,x,y]+allcol
    for q in (-1,1):
        w=[1<<480]
        incr=expfloor(1,480)
        for j in range(255):w.append(w[-1]*incr>>480)
        d0,d1,x0,y0,*z=product_sums(w if q>0 else w[::-1],columns)
        for i,j in selected:
            for t,u,v in pm:
                a=x0+t*y0+u*z[i]+v*z[j]
                for val in [a,-a]:
                    f=(val<<352)//d0
                    need(f==(val<<352)//d1 and 2**223<abs(f)<2**231,'same 29-byte field')
                    total['signed_high_floors']+=1
    for q in range(-16,17):
        if not q:continue
        for shift in (0,1):
            w=[expfloor(k*q,250)for k in range(-128+shift,128+shift)]
            d0,d1,x0,y0,*z=product_sums(w,columns)
            for i,j in selected:
                for t,u,v in pm:
                    # Mask, width and marks never depend on the sign of the full lane.
                    num=abs(x0+t*y0+u*z[i]+v*z[j])<<129
                    if abs(q)==1:
                        need(2*max(d0,d1)<=num<128*min(d0,d1),'hard')
                        total['single_lane_marks']+=1
                    else:
                        need(num>=128*max(d0,d1),'ordinary')
                        e0=max(0,(num//d0).bit_length()-10)
                        e1=max(0,(num//d1).bit_length()-10)
                        need(e0==e1 and e0<128,'shift')
                        m0,r0=divmod(num,d0<<e0)
                        m1,r1=divmod(num,d1<<e1)
                        need(1<(m0|int(bool(r0)))==(m1|int(bool(r1)))<1024,'full ordinary field')
                        total['unchanged_jammed_fields']+=1
    return total

def proof():
    blob=(BASE/'data.json').read_bytes()
    need(digest(blob)=='7edcfc199618c8a748e36b49b10d25b938e381d08ffde9e811aaf46e8ba126ce','book')
    data=json.loads(blob)
    f=data['F']
    book=data['packet']
    d,e=book['counts'];x,y=book['coordinates']
    need(sum(d)==sum(e)==2048 and min(*d,*e)>0,'counts')
    cols=[tuple(x),tuple(y)]
    side={tuple(s):tuple(series(f,s[0],[([],s[1],1)]))for s in sorted({tuple(k)for p in book['choices']for k in p})}
    low=min(128*min(n,m)-abs(i)-abs(j)-abs(z)-abs(w)
            for a,b in book['choices']for n,m,i,j,z,w in zip(d,e,x,y,side[tuple(a)],side[tuple(b)]))
    need(low>=0,'signed capacity')
    margins=[]
    for k,mass in enumerate([d,e]):
        tab=[]
        for a,b in book['choices']:
            l,h=bounds(tuple(mass),cols+[side[tuple(a)],side[tuple(b)]])
            need((l>0 if k==0 else h<0) and max(abs(l),abs(h))<1<<180,'mass sign')
            tab.append((l,h))
        margins.append([min(x for x,y in tab),max(y for x,y in tab)])
    meta=packets(book,side)
    other=data['contact'];u,v=other['coordinates'];direct=[]
    for k,g in enumerate(other['classes']):
        z=series(f,*g['third'])
        for sign,bucket in enumerate(g['fourth']):
            controls=[]
            for term in bucket:
                w=series(f,*term)
                need(max(abs(a)+abs(b)for a,b in zip(u,z))<=1024 and
                     max(abs(a)+abs(b)for a,b in zip(v,w))<=1024,'rotated capacity')
                l,h=bounds((8,)*256,list(map(tuple,[u,v,z,w])))
                need((l>0 if sign else h<0)and max(abs(l),abs(h))<1<<60,'deep sign')
                controls.append((l,h))
            direct.append(dict(group=k,sign=sign,count=len(bucket),min_lower=min(i for i,j in controls),max_upper=max(j for i,j in controls)))
    return dict(status='PASS',slack_bits=400,counts_low=low,mass_templates=len(book['choices']),mass_bounds=margins,
                identical_quartet_recipes=len(book['aligned']),alias_checks=meta,wave_groups=direct)
if __name__=='__main__':print(json.dumps(proof(),sort_keys=True,indent=2))
