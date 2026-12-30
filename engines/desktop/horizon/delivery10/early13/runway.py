"""Development scan of grouped paths. Every nonnearest response must have a warning."""
from pathlib import Path
import sys,lzma,json
from collections import Counter,defaultdict
D=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(D/'horizon13'),str(D/'meridian12')]
import reader13 as x,measure
from assay import need,sha,dumps,fmt,numeric,listing,get,tag
def scan(a,b):
    need(get(a/'receipt.json')['files']==listing(a)and get(b/'receipt.json')['files']==listing(b),'inventory')
    P=Counter();R=defaultdict(Counter);deltas=[]
    with lzma.open(a/'wires.xz')as w,lzma.open(a/'ledger.jsonl.xz','rt')as f,lzma.open(b/'calls.jsonl.xz','rt')as c:
        for m in map(json.loads,(b/'streams.jsonl').read_text().splitlines()):
            raw=w.read(20480);need(m['raw']==sha(raw),'identity')
            s=x.ck.make(raw)
            if s:
                s=x.arc.witness.prepare(s)[0].seal
                need(s.digest==m['grouped']['packet'],'preparation')
            for i in range(1,m['binding']['length']+1):
                base=json.loads(next(f));prior=json.loads(next(c))
                need(base['id']==prior['id']==m['id']and base['q']==prior['q'],'join')
                if not s:continue
                q=base['q'];near=base['nearest'];old=prior['Arc12']
                z=x.core(s,*q,24576,True)
                need(z['denied']is None,'denied')
                y=z['decision'];w1=fmt(z['words']);r=z['uncertain']
                k=tuple(int(t,16)for t in near.split())
                need(y=='HOLD'or(y=='YES')==(base['truth']=='POSSIBLE'),(m['id'],q,'feasibility',y,base['truth']))
                if y=='YES'and w1!=near:
                    ref=measure.taylor.Original(measure.independent.pack(raw)).check(*q,z['words'])
                    measure.assess(z,base,ref,k)
                eq=y=='YES'and w1==near
                diff=dict(yes=int(y=='YES'),strict=int(y=='IMPOSSIBLE'),hold=int(y=='HOLD'),cert=int(y=='YES' and not r),
                    miss=int(y=='YES'and not eq),gain=int(y=='YES'and old['y']!='YES'),
                    lost=int(y!='YES'and old['y']=='YES'),unproved=int(bool(r)),p_gain=int(y=='YES'and not r and not old['cert']),
                    p_lost=int((bool(r)or y!='YES')and bool(old['cert'])),steps=z['credits'],previous=old['v'])
                a1=R[str(z['plan'])];a1.update(diff)
                a1['peak']=max(a1['peak'],z['credits']);a1['gate']=max(a1['gate'],z.get('gate',0))
                a1['width']=max(a1['width'],z['width']);a1['mult']=max(a1['mult'],z['mult'])
                if m['route']=='Arc12':P.update(diff)
                if r or y=='HOLD'or diff['p_lost']or(y=='YES'and w1!=near):
                    deltas.append([m['id'],q,z['plan'],base['truth'],y,r,w1,near,old['risk']])
        need(not f.read()and not c.read()and not w.read(),'tail')
    return dict(test=a.name,all=R,chosen=P,unresolved=deltas)
if __name__=='__main__':
    it=map(Path,sys.argv[1:])
    for d in it:print(dumps(scan(d,next(it))),flush=True)
