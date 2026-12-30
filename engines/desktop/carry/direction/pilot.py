"""Constructed regression only. Does not read the fresh generator."""
import sys,os
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import encode as enc,decode as dec
from encode import old,l,r,atlas,need
import pair
def demo():
    buf=r.make()
    for name,fam,rows in pair.generate():
        if name[-1]!='5':continue
        base,info=l.build(rows,buf)
        pri,meta=old.extend(rows,buf,base,info)
        orig=old.read(pri,buf,(1,0))
        need(orig['outcome']=='HOLD','fifth')
        new,data=enc.advance(rows,buf,pri)
        print(name,data,flush=True)
        episode=dec.read(new,buf,(1,0))
        print(episode['outcome'],episode['words'],episode['credits'],episode['units'],len(episode['trace']),episode['visits'])
        assert episode['outcome']==('YES'if fam=='lower'else'IMPOSSIBLE')
        for q in atlas['ALL']:
            ev=dec.read(new,buf,q);p=old.read(pri,buf,q)
            assert all(j['box']==k['box']and j['words']==k['words']for j,k in zip(p['trace'],ev['trace'][:len(p['trace'])],strict=True))
            if p['outcome']!='HOLD':
                assert ev['outcome']==p['outcome'] and ev['words']==p['words']
        print('all first votes and secondary boxes preserved',flush=True)
if __name__=='__main__':demo()
