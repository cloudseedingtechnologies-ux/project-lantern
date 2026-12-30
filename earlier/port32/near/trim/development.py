"""All queries of the two known pairs. Never part of the fresh draw."""
from pathlib import Path
import sys
N=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(N/'marked_probe'),str(N/'paired')]
import export,row,form
def inputs():
    for k,v in [('mass',row.pair()),('value',form.streams())]:
        for j,x in enumerate(v):yield ('witness',k+str(j),k,7,x,tuple(q for q in range(-16,17)if q),32)
if __name__=='__main__':
    p=Path(sys.argv[1]);p.mkdir(mode=0o700)
    export.write(p,inputs())
