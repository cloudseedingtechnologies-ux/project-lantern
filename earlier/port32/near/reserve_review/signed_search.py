"""Find a physical case where the Q560 and Q480 signed floors cross at F330."""
import sys
from pathlib import Path
from itertools import combinations_with_replacement
sys.path.insert(0,str(Path(__file__).resolve().parent))
from seek_residual import weights, poly, sums


def find(n=34):
    p=poly(n)
    a,b=sums(weights(480),p)
    c,d=sums(weights(560),p)
    # Compare the ordering of fractional parts of two synthetic group means.
    rows=[]
    for i,j,k in combinations_with_replacement(range(len(b)),3):
        whole,f=divmod(b[i]+b[j]+b[k],a)
        fine=d[i]+d[j]+d[k]-whole*c
        rows.append((f,fine,(i+1,j+1,k+1)))
    rows.sort()
    for index,(x,y) in enumerate(zip(rows,rows[1:])):
        if x[0]<y[0] and x[1]>y[1]:
            shifts=(*y[2],*(-s for s in x[2]))
            return dict(n=n,shifts=shifts,rows=len(rows),index=index,
                        positive_margin=[y[0]-x[0],a],negative_margin=[y[1]-x[1],c])
    raise ArithmeticError('no crossing')


if __name__=='__main__':
    import json
    print(json.dumps(find(),sort_keys=True,indent=2))
