"""Reproduce the raw matched fixtures without importing a candidate reader."""
from pathlib import Path
import sys,os,lzma
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paired import TICKS,shape40,shape38,route,specialize,skeleton,js,need
def fixtures():
    p,q=shape40(),shape38()
    for t in TICKS:
        a,k=route(t)
        w,r=specialize(p,a,k),specialize(q,a,k)
        for i in (0,1):
            rows,D,N=skeleton([x+i*y for x,y in zip(w,r)])
            yield js([t,i,rows])+b'\n'
if __name__=='__main__':
    os.umask(0o077)
    with lzma.open(sys.argv[1],'xb',preset=3) as out:
        for line in fixtures():out.write(line)
