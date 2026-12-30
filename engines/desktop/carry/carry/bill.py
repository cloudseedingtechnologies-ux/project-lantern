"""Receipt reconstruction from the independently verified layout, physical
reference, corner enumeration, and a tariff schedule separate from the meter.
"""
from collections import Counter
from pathlib import Path
from runpy import run_path
ROOT=Path(__file__).resolve().parents[1]
R=run_path(str(ROOT/'carry_review/verify.py'))
V=R['H']
G,Q,need=V['G'],V['Q'],V['need']
PRICE=G['TARIFF'];INDEX=Q['INDEX']
def cost(c):return sum(c[k]*w for k,w in PRICE.items())
def norms(c,pairs):
    # Only the two dot products and comparison can touch 512 bits online.
    total=[0,0]
    for a,b in pairs:
        for i,x in enumerate((a,b)):
            term=x*x
            c['wide']+=int(abs(x).bit_length()>255)+int(max(total[i],term).bit_length()>511)
            total[i]+=term
    return total
def stage(c,box,mask,first):
    F=box[0][0].bit_length()-134
    need((first and F==4)or(not first and F in range(44,497)),'scale')
    centers=tuple((l+h)//256 for l,h in box[1:])
    radius=max(h-l for l,h in box[1:])//256
    if first:
        need(radius in(0,2<<max(0,max(abs(x).bit_length()for x in centers)-12)),'step')
        # All-masked centers have an implicit common step of one.
        radius=radius or 2
        c.update(BitAnd=4,max=8,RShift=4,Sub=8,LShift=9,Compare=4,USub=sum(x<0 for x in centers))
    else:need(radius==2 and mask==0,'tail radius')
    words,ok,_=G['gate'](box)
    c.update(BitAnd=4,LShift=4,Mult=1)
    positive=[];negative=[];tiny=True
    for j,(h,w)in enumerate(zip(centers,words,strict=True)):
        if mask>>j&1:
            need(h==w==0,'empty')
            continue
        x=abs(h);z=abs(G['_unit'](w))<<F
        step=max(1<<F,1<<(x.bit_length()-8)if x>=256 else 1)
        up=bool(z>x)
        sign=h<0
        twice=2*(x%step)
        c.update(abs=2,bit_length=1,Sub=4,max=1,Add=5+int(up)+int(sign and z!=0),
                 RShift=1,LShift=5,Mult=5,Compare=2+int(twice<=step)+int(sign),BitAnd=int(twice==step))
        positive.append((abs(99*x-100*z)+99*radius,10*z))
        negative.append((10*max(0,abs(x-z)-radius),x+radius))
        if x+radius>1<<(F-1):tiny=False
    totals=norms(c,positive)
    need(ok==(totals[0]<=totals[1]),'corner comparison')
    c.update(Compare=1,wide=int(max(totals).bit_length()>511))
    act='header' if first else 'carry'
    trace=dict(action=act,centers=centers,fraction=F,radius=radius,mask=mask,words=words,ok=ok,cost=cost(c))
    if ok:return trace,'YES'
    no=Q['_exclude'](box,words,mask,Counter())
    n=len(negative)
    c.update(LShift=1,Sub=1+2*n,abs=n,max=n,Mult=3*n,Add=3*n,Compare=n)
    totals=norms(c,negative)
    if not tiny:c.update(Compare=1,wide=int(max(totals).bit_length()>511))
    need(no==(tiny or totals[0]>totals[1])and n,'strict comparison')
    trace['negative']=dict(rule='tiny_or_distance',impossible=no,cost=cost(c))
    return trace,'IMPOSSIBLE'if no else'HOLD'
def verify(boxes,q,packet,v):
    header,tail,mask=boxes
    i=INDEX[q];base=(i//46)*512
    visits=[1+i//46];c=Counter(rom=1,Compare=1)
    if tail:
        w=packet[base+506]
        ordinal=packet[base+(i%46)*11+10]-16+int.from_bytes(packet[base+507:base+509],'little')
        visits.append(13+ordinal//(128//w))
        c.update(min=1,Mult=1,Add=5,LShift=4,FloorDiv=1)
        vote,decision=stage(c,tail,0,False)
    else:vote,decision=stage(c,header,mask,True)
    ok=decision=='YES'
    wanted=dict(status='YES'if ok else'HOLD',outcome=decision,words=vote['words']if ok else(),
                reason='uncertain'if decision=='HOLD'else vote['action'],attempts=1,trace=[vote],visits=visits,
                credits=cost(c),negative=vote.get('negative'),rom_bytes=2,units={k:c[k]for k in PRICE},
                denied=None,opens=[])
    for k,name in wanted.items():need(k in v and v[k]==name,'reconstruction '+k)
    need(set(v)==set(wanted)and type(v['trace'][0]['ok'])is bool,'event integrity')
    return True
