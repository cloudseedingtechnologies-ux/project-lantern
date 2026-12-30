"""One shared test interface. Independent seals, box recovery and budget checks."""
from pathlib import Path
from collections import Counter
import sys,json,hashlib,struct
DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR))
import control as core
import finite,fold,lens,beam,swift,direct_ref,port
sys.path[:0]=[str(DIR.parent/s)for s in ('finite_audit','lens_audit','beam_audit')]
import lens_ref,beam_ref,edge_witness,lens_edge
from sources import truth,need,meter,summary,words
from control import test
sha=lambda s:hashlib.sha256(s).hexdigest()
BEAM=('Beam32','Round32','Shelf32')
NEW=(*core.LABELS,'Lens32',*BEAM,'Swift','Port32')
def rom(t):
    if t in core.LABELS:return finite.make()
    return swift.make()if t=='Swift'else lens.make()
def build(t,raw,r):
    if t=='Port32':return port.build(raw,r)
    if t in core.LABELS:return core.build(raw,r,t)
    if t in BEAM:return beam.build(raw,r,t)
    return (swift if t=='Swift'else lens).build(raw,r)
def meta(t,raw,p):
    if t=='Port32':return port.account(raw,p)
    if t in core.LABELS:return core.account(raw,p,t)
    if t in BEAM:return beam.account(raw,p,t)
    return (swift if t=='Swift'else lens).account(raw,p)
def validate(t,raw,p,r):
    if t=='Swift':return direct_ref.layout(raw,p,r)
    if t=='Port32':
        sys.path.insert(0,str(DIR.parent/'port_audit'))
        import port_ref
        b=port_ref.layout(raw,p,r)
    elif t in core.LABELS:b=core.load(raw,p,r,t)
    elif t in BEAM:b=beam_ref.layout(raw,p,r,t)
    else:b=lens_ref.layout(raw,p,r)
    need(len(b)==32,'all queries')
    return b.__getitem__
def read(t,p,r,q,cap=24576):
    if t=='Port32':return port.read(p,r,q,cap)
    if t in core.LABELS:return core.vote(p,r,q,t,cap)
    if t in BEAM:return beam.read(p,r,q,t,cap)
    return (swift if t=='Swift'else lens).read(p,r,q,cap)
def testcases():
    zero=[(0,0,0,0,0)]*2048
    maxs=[(-128,128,128,-128,-128)]*2048
    yield 'zero',zero
    yield 'maximum',maxs
    yield 'extreme',[(-128,128,128,-128,-128)]*1024+[(128,127,-126,-125,124)]*1024
    yield 'random',test.random_rows()
    yield 'diff15',test.difference(15)
    yield 'rise0',test.difference(13,4,252)
    yield 'rise1',test.difference(13,4,253)
    for label,src in (('collision',edge_witness),('multi',lens_edge)):
        for i in (0,1):yield label+str(i),src.witness(i)
    co=[1]
    for d in lens_edge.FACTORS[:30]:
        co=[x-y for x,y in zip([0]*d+co,co+[0]*d)]
    v=[0]*42+co+[0]*(256-42-len(co))
    yield 'four',[(k-128,r,-r,r,-r)for k,m in enumerate(v)for i in range(8)
                  for r in (m//8+int(i<m%8),)]
def safety():
    stats=Counter();at={};out={}
    for name,rows in testcases():
        raw=test.raw(rows)
        need(len(raw)==20480,name)
        refs={q:truth.reference(raw,q)for q in finite.TICKS}
        at[name]={}
        for t in NEW:
            r=rom(t);p=build(t,raw,r);box=validate(t,raw,p,r)
            m=meta(t,raw,p)
            focus=None;count=Counter()
            for q,ref in refs.items():
                z=read(t,p,r,q)
                core.check(z,ref,box(q))
                cost=z['credits'];result=z['outcome']
                need(z['credits']==sum(z['units'][k]*v for k,v in meter.PRICE.items())<=24576,'credits')
                need(read(t,p,r,q,cost)==z,'full cost')
                d=read(t,p,r,q,cost-1)
                need(not d['words'] and d['denied']and d['outcome']=='HOLD','one short')
                stats['physical']+=1;stats['budget_controls']+=2
                count[result]+=1
                if q==1:focus=(result,words(z['words']),cost,box(1)[1])
                if ref.feasibility=='POSSIBLE'and result=='YES'and ref.closest!=tuple(z['words']):stats['changed_'+t]+=1
            for idx in (0,3,21,499,15871):
                try:validate(t,raw,bytes(test.mutate(p,idx)),r)
                except (ValueError,ArithmeticError):stats['rejections']+=1
                else:raise ValueError('bad byte accepted')
            at[name][t]=dict(packet=sha(p),at_one=focus,counts=count,marks=m.get('marks'),width=m.get('width'))
        out[name]=dict(raw=sha(raw),feasibility=refs[1].feasibility,nearest=words(refs[1].closest))
        print(name,[(k,v['at_one'][:2])for k,v in at[name].items()],file=sys.stderr)
    for label,orig in (('collision',('Root32','Fold32')),('multi',('Lens32',))):
        l=at[label+'0'];r=at[label+'1']
        for t in orig:need(l[t]['packet']==r[t]['packet']and l[t]['at_one'][0]==r[t]['at_one'][0]=='HOLD','prior')
        for t in (*BEAM,'Swift','Port32'):
            need(l[t]['packet']!=r[t]['packet']and l[t]['at_one'][0]=='IMPOSSIBLE'and r[t]['at_one'][0]=='YES','new')
    return dict(checks=stats,cases=at,targets=out,rom={t:sha(rom(t))for t in NEW})
if __name__=='__main__':print(json.dumps(safety(),sort_keys=True,indent=2))
