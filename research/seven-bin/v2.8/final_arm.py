"""Exploratory fixed verifier. No score tables. One proposal, then identity or 7 tests.
The two shifts replace the original 6*2^34 displacement in the independent proof.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gram import project
from engine import E,A,Simplex,need,packed
def delta(T):
    return (1<<25 if abs(T)<=5<<146 else 1<<32) if T else 0
def evaluate(bank,T,lower):
    w,g,f=project(bank,T,lower)
    c=0
    for a in f:c |= abs(a)
    if c==0:return w,True,'identity',(),0
    V=[sum(x*y for x,y in zip(row,lower)) for row in g]
    M=sum(x*y for x,y in zip(V,lower))
    s=delta(T)
    margins=[M]+[M+s*((V[i]<<1)+s*g[i][i]) for i in range(1,7)]
    peak=max(map(int.bit_length,margins))
    need(peak<=2549 and max(map(int.bit_length,V))<=1574,'reduction width')
    return w,min(margins)>=0,'simplex',tuple(margins),peak
def lower_from_image(T,rom):
    # Load the same 59 coefficients as the original simplex. Only the
    # seven base weights are needed, no coarse vertices are materialized.
    need(type(T)==int and abs(T)<=A and len(rom)==7680,'input')
    def load(i):
        return int.from_bytes(rom[128*(i+1):128*(i+2)],'big')
    v=load(58)
    for i in range(57,-1,-1):
        v=load(i)+(v*abs(T)>>149)
    for _ in range(12):v=v*v>>963
    L=[E,v]
    for _ in range(5):L.append(L[-1]*v>>963)
    need(max(L)+delta(T)<1<<973,'coefficient')
    return tuple(L)
def score(bank,T,rom):
    return evaluate(bank,T,lower_from_image(T,rom))
