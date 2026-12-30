"""Direct checks for the high-precision addendum. See own README for usage."""
from pathlib import Path
from collections import Counter
import sys,json,hashlib,os
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parents[1]/'paired')]
from evidence import oracle,need
import identity,check as direct_check
from family import cases
import roster as z
def save(p,data,init):
    if init:
        with p.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==data,'record')
def check(raw,i,init):
    save(HERE/f'input{i}.raw',raw,init)
    g=identity.rows(raw)
    packet,marked=identity.registry(g)
    direct=direct_check.check(raw)
    quick=oracle(raw)
    need(quick['outcome']==direct['verdict'] and list(map(list,direct['coordinates_q400']))==quick['coordinates_400'],'independent interval')
    coords=quick['coordinates_400']
    # Directed evaluation of the squared margin for K=(1,0,0,0).
    s=1<<400
    norms=[identity.sq(a,b)for a,b in coords]
    low=200*coords[0][0]*s-100*s*s-99*sum(b for a,b in norms)
    high=200*coords[0][1]*s-100*s*s-99*sum(a for a,b in norms)
    need(high<0 or low>0,'gap')
    gap=[low>>440,-((-high)>>440)]
    need((gap[0]>0 and quick['outcome']=='YES')or (gap[1]<0 and quick['outcome']=='IMPOSSIBLE'),'sign')
    refs={q:z.truth.reference(raw,q)for q in z.finite.TICKS}
    need((refs[1].feasibility=='POSSIBLE')==(gap[0]>0) and refs[1].closest==(1,0,0,0),'prior referee')
    methods={}
    for t in z.NEW:
        r=z.rom(t)
        p=z.build(t,raw,r)
        if t=='Port32':need(packet==p,'standalone serializer')
        cert=z.validate(t,raw,p,r)
        data=[]
        for q,ref in refs.items():
            out=z.read(t,p,r,q)
            z.core.check(out,ref,cert(q))
            fee=out['credits']
            need(sum(z.meter.PRICE[k]*v for k,v in out['units'].items())==fee<=24576,'price')
            need(z.read(t,p,r,q,fee)==out,'inclusive')
            short=z.read(t,p,r,q,fee-1)
            need(short['denied']and short['outcome']=='HOLD'and not short['words'],'short')
            if q==1:
                focus=out
                need(focus['outcome']=='HOLD' and focus['reason']=='uncertain','q1')
            data.append([q,ref.feasibility,out['outcome'],out['words'],out['credits']])
        methods[t]=dict(packet=z.sha(p),focus=focus,ledger=data)
    return dict(sha256=z.sha(raw),q1=quick['outcome'],margin_q360=gap,coordinates_q400=coords,methods=methods)
if __name__=='__main__':
    os.umask(0o077)
    need(sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and __debug__,'-IBS')
    need(sys.argv[1:]in ([],['--init']),'arguments')
    data=[check(raw,i,bool(sys.argv[1:]))for i,raw in enumerate(cases())]
    need(len(data)==2 and {x['q1']for x in data}=={'YES','IMPOSSIBLE'},'pair')
    print(json.dumps(data,sort_keys=True,indent=2))
