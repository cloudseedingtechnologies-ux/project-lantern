"""Development edge cases. No new challenge input."""
from pathlib import Path
from collections import Counter
import sys,itertools
sys.path.insert(0,str(Path(__file__).resolve().parent))
import tilt,sideways,encode as enc,decode as dec
from encode import r,l,old,need
def main():
    buf=r.make()
    for name,k,rows,q in itertools.chain(tilt.generate(),tilt.minus()):
        band,meta=l.build(rows,buf);prior,h=old.extend(rows,buf,band,meta)
        plus,v=r.build(rows,buf)
        out=[]
        for m,table in [(r.read,plus),(l.read,band),(old.read,prior)]:
            out.append(m(table,buf,q)['outcome'])
        for orth in (False,True,'moments'):
            wire,z=enc.advance(rows,buf,prior,orth=orth)
            vote=dec.read(wire,buf,q)
            out.append(vote['outcome'])
        step=vote['trace'][-1]
        print(name,meta['kind'],meta['classes'],out,z['tally'],vote['credits'],step['action'],step.get('proof',('n/a',))[0],flush=True)
if __name__=='__main__':main()
