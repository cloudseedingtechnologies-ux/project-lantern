"""Receipt reconstruction from the independently verified layout, physical
reference, corner enumeration, and a tariff schedule separate from the meter.
"""
from collections import Counter
from pathlib import Path
from runpy import run_path
ROOT=Path(__file__).resolve().parents[1]
V=run_path(str(ROOT/'halo_review/verify.py'))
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
    need((first and F==4)or(not first and F in range(24,327)),'scale')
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
    act='header' if first else 'tail'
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
def verify(v,boxes,q,packet,method):
    first,second,m=boxes
    i=INDEX[q]
    visits=[1+i//46]
    loc=(i//46)*512+(i%46)*11
    ptr=packet[loc+10]
    if method=='Lite':second=None
    need(ptr<=244 and ((ptr<16 and second is None and ptr==m)or
         (16<=ptr and second is not None)),'pointer')
    c=Counter(rom=1,Compare=1)
    trace=[];decision='HOLD'
    prism=method in ('Axis480','Key480','Prism')
    if (method!='Jump'and not prism)or second is None:
        rec,decision=stage(c,first,m,True)
        trace.append(rec)
    if second and decision=='HOLD':
        f=second[0][0].bit_length()-134
        if prism:
            pos=512*(i//46)+506
            width=packet[pos]
            k=ptr-16+int.from_bytes(packet[pos+1:pos+3],'little')
            need(min(326,8*width-8)==f,'width')
            offset=k//(128//width)
            c.update(min=1,Sub=1,Mult=1,FloorDiv=1)
        else:
            offset,probes={326:((ptr-16)//3,1),248:((ptr-73)//4,2),
                           192:((ptr-149)//5,3),24:(i//32,3)}[f]
            c.update(Compare=probes)
        visits.append(13+offset)
        rec,decision=stage(c,second,0,False)
        trace.append(rec)
    ok=decision=='YES'
    expected=dict(status='YES'if ok else'HOLD',outcome=decision,words=trace[-1]['words']if ok else(),
             reason='uncertain'if decision=='HOLD'else trace[-1]['action'],trace=trace,visits=visits,
             opens=[],attempts=len(trace),credits=cost(c),units={k:c[k]for k in PRICE},rom_bytes=2,
             denied=None,negative=trace[-1].get('negative'))
    for k,val in expected.items():
        need(k in v and v[k]==val,'receipt '+k)
    need(set(v)==set(expected)and all(type(t['ok'])is bool for t in v['trace']),'fields')
    return True
def lite(packet):
    out=bytearray(len(packet))
    out[:6144]=packet[:6144]
    for i in range(544):
        pos=(i//46)*512+(i%46)*11+10
        if out[pos]>15:out[pos]=0
    return bytes(out)
