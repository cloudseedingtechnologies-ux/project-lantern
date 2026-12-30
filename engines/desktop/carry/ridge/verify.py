"""Receiver check. Compute the actual affine term from physical rows not a subtraction."""
from pathlib import Path
from collections import Counter
from runpy import run_path
import copy,struct
ROOT=Path(__file__).resolve().parents[1]
Q=run_path(str(ROOT/'quartz_review/audit.py'))
T,G,need=Q['T'],Q['G'],Q['need']
A=run_path(str(ROOT/'plus_review/audit.py'))
S=1<<344
def rec(q):
    i=Q['INDEX'][q]
    return 512*(i//18)+28*(i%18)
def unpack(b):
    n=int.from_bytes(b,'little')
    need(n<1<<54,'padding')
    return tuple(n//(512**i)%512-128 for i in range(6))
def dot(q,row):return q[0]*row[0]+q[1]*row[1]
def plain(b):
    z=bytearray(b)
    z[15472:]=bytes(400)
    for start in range(0,15360,512):z[start+504:start+512]=bytes(8)
    for q in Q['QUERIES']:z[rec(q)+26]&=1
    return bytes(z)
def layout(rows,base,tree,switched):
    need(len(tree)==15872 and plain(tree)==base,'first-stage fields')
    if not switched:return None
    n=tree[-32]
    need(1<=n<=4 and not any(tree[-31:-28])and not any(tree[15844+n*7:]),'exception count')
    bad=[unpack(tree[k:k+7])for k in range(15844,15844+n*7,7)]
    remain=Counter(rows)
    for row in bad:
        need(remain[row]>0,'not a physical row')
        remain[row]-=1
    good=[t for t in remain.elements()]
    need(len(good)+n==2048,'support')
    reps={}
    for q in Q['QUERIES']:
        k=rec(q);code=tree[k+26]>>1
        shift=int.from_bytes(base[k+25:k+27],'little')
        meta=tree[k+27]
        need(code in (0,99,100)and bool(code)==(meta%16!=15 and 183<=shift-meta//16<=190),'route')
        if not code:continue
        idx=code-99
        if idx not in reps:
            p=15472+184*idx;raw=tree[p:p+184]
            vals=[int.from_bytes(raw[:46],'little')]+[int.from_bytes(raw[j:j+32],'little',signed=True)for j in range(46,174,32)]
            x,y,u,v=struct.unpack('<4h',raw[174:182])
            need((x,y)in Q['INDEX'] and tree[rec((x,y))+26]>>1==code and raw[-2:]==bytes(2),'representative')
            need(any(r[:2]==(u,v)for r in good),'anchor')
            need(vals==total(rows,(x,y)),'high-precision centers')
            reps[idx]=((x,y),(u,v))
        q0,anchor=reps[idx];delta=dot(q,anchor)-dot(q0,anchor)
        need(all(dot(q,row)-dot(q0,row)==delta for row in good),'common shift')
    need(set(reps) in ({0},{0,1}),'label set')
    if len(reps)==1:need(not any(tree[15656:15840]),'unused record')
    return good,bad,reps
def total(rows,q):
    wt=A['_tables']()[2];z=[0]*5
    for row in rows:
        w=wt[2048+dot(q,row)]
        for i,v in enumerate((1,)+row[2:]):z[i]+=w*v
    return z
def verify(rows,q,base,tree,known,initial,prior,event):
    need(initial['trace'][0]==event['trace'][0]and not event['opens'] and event['denied'] is None,'initial or caps')
    if initial['outcome']!='HOLD':
        need(event==initial,'preservation')
        return 0
    code=tree[rec(q)+26]>>1
    if code<=98:
        need(known is None or not code,'layout')
        expected=copy.deepcopy(prior)
        if code:
            expected['units']['Compare']+=1;expected['credits']+=1
            expected['trace'][1]['cost']+=1
            if expected['negative'] is not None:expected['negative']['cost']+=1
        need(expected==event,'delegated vote')
        return 0
    good,bad,reps=known
    q0,anchor=reps[code-99]
    delta=dot(q,anchor)-dot(q0,anchor)
    C=Counter(initial['units'])
    C.update(Compare=3,Add=1,Mult=2,Sub=2)
    def power(t):
        k=(t+2048 if t<0 else t).bit_count()
        C.update(Compare=13,BitAnd=12,LShift=12,rom=k+int(t<0),Add=int(t<0),Mult=k,RShift=k,wide=2*k)
        return A['_tables']()[2][2048+t]
    for row in bad:
        power(dot(q0,row));power(dot(q,row))
        C.update(Mult=14,Sub=5,Add=7)
    v=total(good,q0)
    if delta:
        h=delta//2
        H=power(h)*power(delta-h)//S
        C.update(Sub=1,Mult=6,RShift=7,wide=2)
        for x in v:C['wide']+=int(x.bit_length()+H.bit_length()>511)+int((x*H).bit_length()>511)
        v=[x*H//S for x in v]
    z=[x+y for x,y in zip(v,total(bad,q),strict=True)]
    lo=1<<(36 if delta else 22)
    mask=base[rec(q)+27]&15
    box=[(z[0]-lo,z[0]+lo)]+[(0,0)if mask>>j&1 else (x-128*lo,x+128*lo)for j,x in enumerate(z[1:])]
    C.update(BitAnd=4,LShift=4,Add=5-mask.bit_count(),Sub=5-mask.bit_count())
    truth=T['reference'](rows,q)
    need(truth.contains(*box[0],*zip(*box[1:]),S),'containment')
    words,ok,U=G['gate'](box)
    C.update(U)
    def price():return sum(C[k]*p for k,p in Q['PRICE'].items())
    step=dict(action='exceptions',scale=S,box=box,words=words,ok=ok,cost=price())
    neg=None
    if ok:
        out,reason='YES','exceptions'
        need(truth.check(words)[0]=='PASS','delivery')
    else:
        badvote=Q['_exclude'](box,words,mask,C)
        out,reason=('IMPOSSIBLE','impossible')if badvote else('HOLD','box')
        neg=dict(rule='relative_denominator_or_subnormal',nonzero=mask!=15,impossible=badvote,cost=price())
        step['negative']=neg
        if badvote:need(truth.feasibility=='IMPOSSIBLE','wrong exclusion')
    visits=list(dict.fromkeys([rec(q)//512+1,31]))
    expected=dict(status='YES'if ok else'HOLD',outcome=out,words=words if ok else(),reason=reason,visits=visits,
                  opens=[],attempts=2,credits=price(),units=dict(C),trace=[initial['trace'][0],step],
                  rom_bytes=2+44*(C['rom']-1),denied=None,negative=neg)
    need(expected==event,'extra proof or bill')
    return delta
