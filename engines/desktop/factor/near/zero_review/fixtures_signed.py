"""Additional reproducible signed-underflow controls, independent of any producer."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'side_review'))
from controls import draw,shifted,poly

def new_cases():
    r=shifted()
    p=poly(36)
    b=[5*x-6*y for x,y in zip([0]*48+p,p+[0]*48)]
    b+= [0]*(256-len(b))
    a=poly(17)
    d=128-len(a)//2
    a=[0]*d+a+[0]*(256-len(a)-d)
    yield 'zero_triple',draw([(-257,-x,-2*x,-3*x)for x in r])
    yield 'combined',draw([(257+x,-x,-2*x,-3*x)for x in r])
    yield 'false_low_sign',draw([(257,x,-x,0)for x in b])
    yield 'marked_three',draw([(8*x,-y,-2*y,-3*y)for x,y in zip(a,r)])
    yield 'marked_cross',draw([(-16*x,y,-y,0)for x,y in zip(a,r)])
