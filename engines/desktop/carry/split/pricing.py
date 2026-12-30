"""Reconstruct the exact operation inventory outside the production meter.
Use unbounded products for the arithmetic identities and independent rounding.
"""
from pathlib import Path
from runpy import run_path
from collections import Counter
from copy import deepcopy
V=run_path(str(Path(__file__).resolve().parents[1]/'split_review/verify.py'))
need=V['need']
L=1<<522
H=1<<261
def big(*x):return int(any(abs(z).bit_length()>511 for z in x))
def wide_mul(x,y):return int(x.bit_length()+y.bit_length()>511)
def square(c,x,total):
    # Independent tariff accounting of the limb product and additions.
    hi,lo=divmod(total,L)
    a,b=divmod(x,H)
    u=b*b;v=a*b
    tmp=u+2*H*v
    c.update(RShift=2,BitAnd=2,LShift=3,Sub=2,Mult=3,Add=4)
    c['wide']+=2*big(x)+big(H)+wide_mul(a,a)+wide_mul(a,b)+wide_mul(b,b)
    c['wide']+=big(v)+big(u,v<<262)+big(tmp,lo)+big(tmp+lo)+big(L)
    c['wide']+=big(hi,a*a)+big(hi+a*a,(tmp+lo)//L)+big(L-1)
    return total+x*x
def cmp(c,a,b,positive):
    ah,al=divmod(a,L);bh,bl=divmod(b,L)
    n=1 if (ah<bh if positive else ah>bh)else 2
    c.update(Compare=n,wide=n*big(ah,bh))
    if ah==bh:c.update(Compare=1,wide=big(al,bl))
def check(bill,ev,q,packet,boxes):
    header,box,_=boxes
    if header is not None:return bill.verify(boxes,q,packet,ev)
    w,result=V['vote'](box)
    tr=ev['trace'][0]
    need(ev['outcome']==result and tr['words']==w,'independent corners and words')
    if tr['fraction']!=522:
        # A paid additional check for byte 65 on existing record formats.
        u=deepcopy(ev)
        u['credits']-=1;u['units']['Compare']-=1
        t=u['trace'][0]
        t['cost']-=1
        if u['negative']:u['negative']['cost']-=1
        return bill.verify(boxes,q,packet,u)
    need(box[0]==(1<<655,)*2,'scale')
    center=tuple((x+y)//256 for x,y in box[1:])
    need(tr['centers']==center and tr['mask']==0 and tr['radius']==2 and tr['action']=='split','transport')
    index=bill.INDEX[q]
    page=512*(index//46)
    ordinal=int.from_bytes(packet[page+507:page+509],'little')+packet[page+(index%46)*11+10]-16
    need(packet[page+506]==65 and ev['visits']==[1+index//46,13+ordinal//2]and
         ev['rom_bytes']==2 and not ev['opens']and ev['attempts']==1 and not ev['denied'],'traffic')
    c=Counter(rom=1,Compare=2,min=1,Add=5,Mult=1,LShift=4,FloorDiv=1)
    c['wide']=sum(big(x//1048576)+big(x//1048576*1048576)for x in center)
    c['LShift']+=1
    total=goal=0;terms=[]
    for h,word in zip(center,w,strict=True):
        x=abs(h);quot,res=divmod(x,L);z=word%32768
        terms.append((x,z*L))
        c.update(abs=2,RShift=1,LShift=7,Compare=2+int(2*res<=L)+int(h<0),Sub=2,Add=5+int(z>quot)+int(h<0 and z!=0),
                 BitAnd=int(2*res==L),Mult=3)
        # abs, right shift, remainder subtraction & shift, tie test, sign.
        c['wide']+=big(h)+big(x)+big(x,quot*L)+big(res)+1+int(2*res<=L)+big(h)
        # Three left shifts, three additions and one subtraction. Then abs and padding.
        c['wide']+=3*big(x)+big(64*x,32*x)+big(96*x,2*x)+big(98*x,x)+big(99*x,100*z*L)
        delta=abs(99*x-100*z*L)
        c['wide']+=2*big(delta)
        total=square(c,delta+198,total)
        goal+=100*z*z
    c['LShift']+=1
    cmp(c,total,goal*L*L,True)
    need(tr['norm']==divmod(total,L)and tr['limit']==goal and tr['ok']==(total<=goal*L*L),'norm')
    need(tr['cost']==bill.cost(c),('intermediate',tr['cost'],bill.cost(c),c,ev['units']))
    if not tr['ok']:
        a=b=0;tiny=True
        for x,z in terms:
            sub=abs(x-z);m=max(0,sub-2)
            c.update(abs=1,Sub=2,max=1,Add=2,LShift=3,Compare=1)
            c['wide']+=big(x,z)+2*big(sub)+big(sub-2)+2*big(m)+big(8*m,2*m)+big(x)+1
            tiny&=x+2<=L//2
            a=square(c,10*m,a)
            b=square(c,x+2,b)
        if not tiny:cmp(c,a,b,False)
        need(ev['negative']==tr['negative']==dict(rule='tiny_or_distance',impossible=tiny or a>b,
             cost=bill.cost(c),squares=(divmod(a,L),divmod(b,L))),'distance')
    else:need(ev['negative']is None,'spurious exclusion')
    need(c==Counter(ev['units'])and ev['credits']==bill.cost(c),('bill',c,ev['units']))
    return True
