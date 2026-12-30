"""Physical marked endpoints for key-sum serialization."""
from pathlib import Path
import sys,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from forward import split,maximum,poly,hold


def escapes(mirror=False):
    # Coefficients of 2(X-1)^13. Six outer terms use eight rows in total.
    # The eight heavy groups all use the smallest legal escape.
    bins=[[0]*5 for _ in range(257)]
    for t in range(14):
        n=255 if 3<=t<=10 else 2 if t in (2,11) else 1
        v=2*(-1)**t*math.comb(13,t)
        j=t+117
        bins[256-j if mirror else j]=[n,v,-v,0,v]
    return split(bins)


def count(c):
    # Centered support with empty extrema. Two spare addresses control mass only.
    bins=[[0]*5 for _ in range(257)]
    for j,x in enumerate(poly(18)):
        v=103*x
        bins[74+j]=[(abs(v)+127)//128,v,-v,v,-v]
    bins[39][0]=c
    remaining=2048-sum(v[0] for v in bins)
    hold(remaining>=0,'count')
    bins[220][0]=remaining
    return split(bins)


def special():
    yield 'maximum',maximum()
    yield 'eight',escapes()
    yield 'mirror',escapes(True)
    for c in (1,2,3,63,64,127,128,254,255,256,511,512,1023,1024,1400):
        yield f'count{c}',count(c)
