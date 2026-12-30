"""Permutation, affine and threshold pressure. Six original and three translated controls.
The separate oblique-transform sweep is a metamorphic test of the search, without BF claims.
"""
import sys,json,runpy,math,hashlib,lzma
from pathlib import Path
from collections import Counter,defaultdict
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'meridian12'))
import measure as g,affine
sys.path.insert(0,str(R/'radial_audit/deliver'))
import audit,controls,stress,reader11 as z
import reader12 as x
from assay import need,sha,fmt,numeric,dumps
from spectrum import old
from types import ModuleType,FunctionType

def alternate():
    def load(file,name,mod=None):
        p=R/'delivery10/negative12'/file
        a=ModuleType(name);a.__file__=str(R/'meridian12'/file)
        exec(compile(p.read_text(),str(p),'exec'),vars(a))
        if mod is not None:a.witness=mod
        return a
    return load('before_arc.py','before',load('before_shear.py','shape'))
def checks(path):
    glob=runpy.run_path(str(R/'radial_audit/parallel/generate.py'))
    alt=alternate()
    def cases():
        yield from stress.cases(path)
        yield from glob['cases'](path)
        yield glob['guard'](path)
        poly=controls.mixed([(1,1,-1)]*2+[(70,-3,2),(35,-3,2),(20,-3,2)])
        yield 'axis3',poly,[(k,0)for k in range(-16,17)if k]
        for mid in (False,True):
            yield ('mid' if mid else 'full'),controls.four(mid),[(1,0),(0,1),(1,1),(1,-1),(1,2)]
        yield 'spill',controls.mixed([(15,1,-1)]*14,wide=True),[(15,1),(-15,-1)]
        yield 'constant',controls.constant(),[(1,0),(-1,0),(1,1)]
    data=[];c=defaultdict(Counter)
    for name,raw,calls in cases():
        s=x.ck.make(raw)
        src=old.unpack(raw)
        ref=g.taylor.Original(g.independent.pack(raw))
        key='column'if name.startswith(('tie','sign'))else'parallel' if name.startswith(('parallel','coupled'))else'other'
        record=dict(name=name,group=key,raw=sha(raw),J=s.n,attempts={})
        for tag,engine in [('Meridian',z),('Lines',alt),('Affine',x.arc)]:
            ev,notes=engine.witness.prepare(s)
            audits=audit.verify_claims(raw,ev.proofs)
            if tag=='Affine':
                proof,check=g.direction(raw,s)
                need(proof==ev.seal,'new wire')
            stats=c[tag+'_'+key]
            detail=dict(fee=ev.fee,mode=ev.status,notes=notes,claims=ev.proofs,used=ev.seal.used,calls=[])
            stats.update(setup=ev.fee,streams=1,spent=int(ev.status=='spent'))
            for q in calls:
                r=ref.check(*q,None);k=tuple(r['nearest'])
                f=lambda cap:engine.compact_call(ev.seal,*q,cap)
                y=f(24576)
                d=g.assess(y,dict(id=name,q=q),r,k)
                d.update(near=fmt(k),q=q,cuts=g.probe(y,f))
                if tag=='Affine':need(x.ask(x.make(raw,len(calls)),*q)==y,'actual path')
                stats.update(queries=1,delivered=int(d['y']=='YES'),miss=d['miss'],sign=d['sign'],
                   unproved=bool(d['risk']),cert=d['cert'],credits=d['v'])
                detail['calls'].append(d)
            record['attempts'][tag]=detail
        data.append(record)
    return dict(counts=c,details=data)

def homogeneous():
    m=Counter()
    def check(ss):
        meter=x.arc.Meter(100000000)
        roots,kind=affine.candidates(meter,ss)
        for d in range(1,33):
            h=[math.comb(d,i)*sum(x**(d-i)*y**i*r for x,y,r in ss)for i in range(d+1)]
            if any(h):break
        want=[(a,b)for a,b in affine.moment.RAYS if sum(z*a**(d-i)*b**i for i,z in enumerate(h))==0]if any(h) else []
        need(set(roots)==set(want) and len(roots)==len(want),('moments',kind,d,roots,want))
        m[kind]+=1;m['mult']=max(m['mult'],meter.mul_width);m['bits']=max(m['bits'],meter.width)
    for a,b in [(1,1),(-1,1),(1,2),(-1,2),(2,1),(-2,1)]:
        for d in (1,2,7,8,15,30,31,32):
            for t in (0,1,2):
                points=[]
                for i in range(d+1):
                    v=(-1)**i*math.comb(d,i)
                    points.append(((i-12)*b,-(i-12)*a,v))
                    if t:points.append(((i-12)*b+1,-(i-12)*a,-v if t==2 else v))
                if t==2 and d==32:continue
                check(points)
    return m
if __name__=='__main__':
    print(json.dumps(dict(moments=homogeneous(),**checks(Path(sys.argv[1]))),sort_keys=True,indent=2))
