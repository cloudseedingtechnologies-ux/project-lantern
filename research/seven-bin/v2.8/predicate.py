"""One proposal. Prove its certificate by positive polynomial prefixes or by
seven Gram evaluations. No refinement, oracle, outcome keys, or codebook.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gram import project
from final_arm import delta,lower_from_image
from engine import need
def prefixes(poly):
    v=list(poly)
    # Synthetic translation of a degree-12 polynomial. Coefficients of P(1+u).
    for i in range(11,-1,-1):
        for j in range(i,12):v[j]+=v[j+1]
    combined=0;total=0
    for j,a in enumerate(v):
        total+=a<<j
        combined|=total
    need(abs(combined)<1<<621,'prefix width')
    return combined
def certify(bank,T,rom):
    L=lower_from_image(T,rom)
    z,g,f=project(bank,T,L)
    a=prefixes(f)
    if a>=0:return z,True,'identity' if a==0 else 'prefix',()
    s=delta(T)
    V=[sum(x*y for x,y in zip(row,L)) for row in g]
    M=sum(x*y for x,y in zip(V,L))
    margins=[M]+[M+s*((V[i]<<1)+s*g[i][i]) for i in range(1,7)]
    need(max(map(int.bit_length,margins))<=2549 and max(map(int.bit_length,V))<=1574,'proof width')
    return z,min(margins)>=0,'simplex',tuple(margins)
