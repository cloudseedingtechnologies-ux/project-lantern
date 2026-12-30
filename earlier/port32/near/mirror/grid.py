"""Complete the 32-address alphabet on the exact drawn streams, without reseeding.
Preserve the four original requests at the front. The other 28 are post-score.
"""
from pathlib import Path
import sys
B=Path(__file__).resolve().parents[1]/'paired'
sys.path.insert(0,str(B))
import export
def rows(p):
    for panel,name,family,m,raw,qs,reuse in export.read(p):
        export.need(panel=='trial'and len(qs)==reuse==4,'expected trial only')
        more=tuple(q for j in range(1,17)for q in (j,-j)if q not in qs)
        yield 'grid',name,family,m,raw,qs+more,32
if __name__=='__main__':
    out=Path(sys.argv[2]);out.mkdir(mode=0o700)
    export.write(out,rows(Path(sys.argv[1])))
