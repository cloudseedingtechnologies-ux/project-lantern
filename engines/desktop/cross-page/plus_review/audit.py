"""Arithmetic-only audit for selected Quartz high precision tails."""
from functools import lru_cache
from pathlib import Path
from runpy import run_path
from collections import Counter
from struct import unpack_from

ROOT=Path(__file__).resolve().parent.parent
Q=run_path(str(ROOT/'quartz_review/audit.py'))
T,G,S,need=Q['T'],Q['G'],Q['S'],Q['need']

@lru_cache(maxsize=1)
def _tables():
    base,axis=Q['_canonical']()
    rom=bytearray(base)
    factors=[]
    for i,t in enumerate((-2048,*(1<<k for k in range(12)))):
        lo,hi=T['_weight'](t,448)
        need(lo>>104==hi>>104,'uncertain Q344 power')
        factors.append(lo>>104)
        pos=68850+44*i
        rom[pos:pos+44]=factors[-1].to_bytes(44,'little')
    # Strip the highest set bit. The recursively built prefix has already
    # multiplied all the smaller powers with a floor after each one.
    pos,neg=[S],[factors[0]]
    for n in range(1,2049):
        k=n.bit_length()-1
        j=n-(1<<k)
        pos.append(pos[j]*factors[k+1]//S)
        if n<2048:neg.append(neg[j]*factors[k+1]//S)
    return bytes(rom),axis,tuple(neg+pos)

def _header(rows,q,axis,mask,tag):
    a,b=q
    d=c0=c1=c2=c3=0
    for x,y,i,j,k,l in rows:
        t=axis[2048+a*x]*axis[2048+b*y]
        d+=t
        c0+=i*t
        c1+=j*t
        c2+=k*t
        c3+=l*t
    d>>=124
    v=tuple(z>>124 for z in (c0,c1,c2,c3))
    den=d.bit_length()-40
    drop=max(0,max(map(abs,v)).bit_length()-39)
    need(310<=den<=321 and drop<=329,'base field bounds')
    code=(d>>den)+((drop+(tag<<9)+(22<<11))<<200)+(mask<<216)+((den-310)<<220)
    code+=sum(((z>>drop)%(1<<40))<<(40*i) for i,z in enumerate(v,1))
    return code.to_bytes(28,'little')

def _tail(rows,q,weights,raw):
    d0=int.from_bytes(raw[:46],'little')
    c=tuple(int.from_bytes(raw[i:i+32],'little',signed=True) for i in range(46,174,32))
    a,b,x0,y0=unpack_from('<4h',raw,174)
    need((a,b) in Q['INDEX'] and (x0,y0)==rows[0][:2],'base query or first key')
    need(raw[182:]==bytes(2),'tail padding')
    r,s=q[0]-a,q[1]-b
    delta=r*x0+s*y0
    d=c0=c1=c2=c3=0
    for x,y,i,j,k,l in rows:
        need(r*x+s*y==delta,'nonconstant shift')
        w=weights[2048+a*x+b*y]
        d+=w
        c0+=i*w
        c1+=j*w
        c2+=k*w
        c3+=l*w
    fields=(d,c0,c1,c2,c3)
    need(fields==(d0,*c),'stored Q344 sums')
    if delta:
        h=delta//2
        factor=weights[2048+h]*weights[2048+delta-h]//S
        fields=tuple(z*factor//S for z in fields)
    return fields,1<<(36 if delta else 22)

def _verify(rows,q,tree,buf,event):
    need(type(rows)in (list,tuple) and len(rows)==2048 and len(tree)==15872,'wire lengths')
    canonical,axis,weights=_tables()
    need(buf==canonical,'extended ROM')
    groups=T['_project'](rows,q)
    truth=T['_prepared'](groups)
    mask=sum(1<<j for j in range(4) if all(not v[j]for _,_,v in groups))
    page,col=divmod(Q['INDEX'][q],18)
    at=512*page+28*col
    tag=(tree[at+26]>>1)&3
    need(tag in (1,2),'requires a selected entry')
    need(tree[at:at+28]==_header(rows,q,axis,mask,tag),'base entry or pointer')
    pos=30*512+112+184*(tag-1)
    (d,*v),radius=_tail(rows,q,weights,tree[pos:pos+184])
    box=[(d-radius,d+radius)]
    box.extend((0,0)if (mask>>j)&1 else (z-128*radius,z+128*radius) for j,z in enumerate(v))
    lo,hi=zip(*box[1:])
    need(truth.contains(*box[0],lo,hi,S),'tail containment')
    visits=[page+1] if page==30 else [page+1,31]
    need(event['visits']==visits and not event['opens'],'physical records')
    need(event['attempts']==1 and event['denied'] is None and len(event['trace'])==1,'full-cap vote')
    vote=event['trace'][0]
    need(vote['box']==box and vote['scale']==S,'decoded box')
    words,ok,_=G['gate'](box)
    need(vote['words']==words and vote['ok'] is ok,'nearest and gate')
    if ok:
        need(event['outcome']==event['status']=='YES' and event['words']==words,'delivery')
        need(event['negative'] is None and vote.get('negative') is None,'unexpected exclusion')
        need(truth.check(words)[0]=='PASS' and truth.feasibility=='POSSIBLE','unsafe delivery')
    else:
        bad=Q['_exclude'](box,words,mask,Counter())
        need(event['outcome']==('IMPOSSIBLE' if bad else 'HOLD') and event['status']=='HOLD'
             and event['words']==(),'nondelivery')
        for cert in (event['negative'],vote['negative']):
            need(cert['rule']=='relative_denominator_or_subnormal' and
                 cert['nonzero'] is (mask!=15) and cert['impossible'] is bad,'negative proof')
        if bad:need(truth.feasibility=='IMPOSSIBLE','unsafe exclusion')
    return True

def verify_tail(rows,q,tree,buf,event):
    """Selected full-cap native event only. Pricing and selection policy are external."""
    try:
        return _verify(rows,q,tree,buf,event)
    except (KeyError,IndexError,TypeError,OverflowError,AttributeError) as exc:
        raise ValueError('malformed tail event') from exc
