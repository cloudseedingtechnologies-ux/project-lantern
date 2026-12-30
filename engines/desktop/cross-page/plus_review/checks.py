"""Synthetic mock using Taylor floors, explicit set bits and Atlas vote kernels."""
from runpy import run_path
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
from struct import pack
from collections import Counter
from math import comb
import json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
A=run_path(str(HERE/'audit.py'))
C=run_path(str(ROOT/'quartz_review/checks.py'))
B=C['B']
need=A['need']
verify=A['verify_tail']

def rom():
    raw,axis=C['mock_rom']()
    data=bytearray(raw)
    for i,h in enumerate([-2048]+[2**k for k in range(12)]):
        pos=68850+44*i
        data[pos:pos+44]=B['_floor'](h).to_bytes(44,'little')
    return bytes(data),axis

def W(h,buf):
    def grab(i):
        p=68850+i*44
        return int.from_bytes(buf[p:p+44],'little')
    if h<0:
        z=grab(0)
        h+=2048
    else:z=1<<344
    for bit in range(12):
        if h & (1<<bit):z=(z*grab(bit+1))>>344
    return z

def fixture(rows,q,base,tag,buf,axis):
    raw,at=C['one'](rows,q,axis)
    tree=bytearray(raw)
    tree[at+26]|=(tag<<1)|(22<<3)
    mask=tree[at+27]&15
    counts={}
    for x,y,*z in rows:
        group=counts.setdefault(base[0]*x+base[1]*y,[0]*5)
        for i,n in enumerate((1,*z)):group[i]+=n
    sums=[sum(W(t,buf)*group[i]for t,group in counts.items()) for i in range(5)]
    body=sums[0].to_bytes(46,'little')+b''.join(v.to_bytes(32,'little',signed=True)for v in sums[1:])
    body+=pack('<4hxx',*base,*rows[0][:2])
    start=15472+184*(tag-1)
    tree[start:start+184]=body
    delta=sum((u-v)*p for u,v,p in zip(q,base,rows[0][:2],strict=True))
    if delta:
        factor=(W(delta>>1,buf)*W(delta-(delta>>1),buf))>>344
        sums=[(z*factor)>>344 for z in sums]
    box=[]
    for i,val in enumerate(sums):
        radius=1<<((36 if delta else 22)+(7 if i else 0))
        box.append((0,0) if i and mask&(1<<(i-1)) else (val-radius,val+radius))
    meter=B['_METER'].Meter(24576,buf)
    f=meter.fn
    exec(B['_FAST'],f.__dict__)
    exec(B['_KERNEL'],f.__dict__)
    words,ok=f.rectangle_wide(box)
    neg=None
    stage=dict(box=box,scale=1<<344,words=words,ok=ok)
    outcome='YES'
    if not ok:
        bad=f.exclude_relative(box,words,mask)
        outcome='IMPOSSIBLE' if bad else 'HOLD'
        neg=dict(rule='relative_denominator_or_subnormal',nonzero=mask!=15,impossible=bad,cost=meter.cost)
        stage['negative']=dict(neg)
    page=buf[2*((q[0]+16)*33+q[1]+16)]
    event=dict(visits=list(dict.fromkeys((page,31))),trace=[stage],attempts=1,
               denied=None,opens=[],status='YES' if ok else 'HOLD',outcome=outcome,
               negative=neg,words=words if ok else ())
    return bytes(tree),event,at,start,delta

def rows(n,k,y):
    data=[(x,y,v,-v,0,v) for x,_,v,*rest in C['diff'](n,k)]
    return tuple(data)+((0,y,0,0,0,0),)*(2048-len(data))

def reject(*args):
    try:verify(*args)
    except ValueError:return 1
    raise ValueError('alteration accepted')

def run():
    buf,axis=rom()
    expected,_,table=A['_tables']()
    need(expected==buf and all(table[t+2048]==W(t,buf) for t in range(-2048,2049)),'all ticks')
    zero=((128,-128,128,-128,1,0),(128,-128,-128,128,-1,0))*1024
    cases=[('small',rows(14,1,0),(1,0),(1,0),1),
           ('strict',rows(13,3,127),(1,15),(1,0),2),
           ('negative_odd',rows(13,4,127),(1,-15),(1,0),1),
           ('positive_odd',rows(13,4,127),(-1,14),(-1,-15),2),
           ('same_dot',rows(13,4,0),(1,0),(1,-15),1),
           ('slot31',zero,(16,0),(-16,0),2),
           ('slot1',zero,(-16,0),(16,0),1)]
    result={}
    rejected=0
    flip=C['corrupt']
    for label,data,q,b,tag in cases:
        tree,event,at,start,shift=fixture(data,q,b,tag,buf,axis)
        need(verify(data,q,tree,buf,event),'mock')
        result[label]=[tag,shift,event['outcome'],event['visits']]
        if label in ('strict','negative_odd'):
            for off in (at,at+25,at+26,at+27,start,start+46,start+78,start+110,start+142,
                        start+174,start+176,start+178,start+180,start+182,start+183):
                rejected+=reject(data,q,flip(tree,off),buf,event)
            for pos in (0,11460,68850,69421,69422,69648):
                rejected+=reject(data,q,tree,flip(buf,pos),event)
            for name in ('visits','words','outcome','box','ok','scale','negative'):
                bad=deepcopy(event)
                target=bad['trace'][0] if name in ('box','ok','scale') else bad
                target[name]='modified'
                rejected+=reject(data,q,tree,buf,bad)
        if label=='same_dot':
            # Alter a zero-value row. Its actual q dot product is unchanged.
            rejected+=reject(data[:-1]+((0,1,0,0,0,0),),q,tree,buf,event)
    return dict(cases=result,rejected=rejected,signed_ticks=4097,rom_sha256=sha256(buf).hexdigest(),
                inputs={p:sha256((ROOT/p).read_bytes()).hexdigest()for p in
                        ('quartz_review/audit.py','quartz_review/checks.py','atlas/bench.py',
                         'atlas/kernel.py','plane_math/audit.py','plane_truth/oracle.py','referee/truth.py')})

if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
