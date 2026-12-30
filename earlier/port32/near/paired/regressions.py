"""Historical counterexamples and positive controls. Keep separate from new draw."""
from pathlib import Path
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import roster
sys.path.insert(0,str(HERE.parent/'port_audit'))
import nearest_pair
from export import write,need
def rows():
    yield from roster.testcases()
    for i in range(2):yield 'midpoint'+str(i),nearest_pair.stream(i)
    yield 'limit',[(0,128,-128,1,-1)]*2048
    yield 'tie',[(0,32,-32,32,-32),(0,32,-32,32,-32),(0,32,-32,32,-32),(0,33,-33,35,-35)]*512
    yield 'smallest',[(0,1,0,0,0)]+[(0,0,0,0,0)]*2047
    yield 'mixed',[(-128,1,0,0,0),(-128,-1,1,0,0),(-128,0,-1,0,0),(128,1,1,1,1),(128,-1,-1,-1,-1)]+[(0,0,0,0,0)]*2043
    yield 'splitzero',[(k%257-128,1,-1,-1,1)for k in range(1024)]+[(k%257-128,-1,1,1,-1)for k in range(1024)]
def controls():
    for label,r in rows():
        need(len(r)==2048,'scope')
        yield 'controls',label,label.rstrip('01'),7,roster.test.raw(r),roster.finite.TICKS,32
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(mode=0o700)
    write(out,controls())
