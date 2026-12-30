"""Directed alias, tilt and binding controls. Excludes the fresh challenge."""
from pathlib import Path
import itertools,sys,json
from collections import Counter
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import encode,decode,check,tilt,sideways,wide,runpy
from encode import need,l,r,old
def controls():
    yield from sideways.generate()
    yield from tilt.generate()
    yield from tilt.minus()
    yield from wide.generate()
def validate():
    buf=r.make();stat=Counter();checker=runpy.run_path(str(here.parent/'direction_audit/wedge.py'))
    for j,(name,fam,rows,q)in enumerate(controls()):
        b,m=l.build(rows,buf);prior,x=old.extend(rows,buf,b,m)
        prev=old.read(prior,buf,q)
        hist=[]
        for style in (False,True,'moments','wedge'):
            packet,info=encode.advance(rows,buf,prior,orth=style)
            known=checker['layout'](rows,prior,packet)
            ev=decode.read(packet,buf,q)
            check.verify(rows,q,known,prev,ev,checker)
            ref=check.A['T']['reference'](rows,q)
            if ev['outcome']=='YES':need(ref.check(ev['words'])[0]=='PASS','delivery')
            if ev['outcome']=='IMPOSSIBLE':need(ref.feasibility=='IMPOSSIBLE','exclusion')
            hist.append(ev['outcome'])
            stat[('unit'if not style else'second'if style is True else style)+'_'+ev['outcome']]+=1
        print(name,q,ref.feasibility,hist,flush=True)
    print(json.dumps(stat,sort_keys=True))
if __name__=='__main__':validate()
