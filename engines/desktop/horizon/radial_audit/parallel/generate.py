"""Post-design parallel-line controls, kept apart from the original six-stream stress."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(D/'deliver'))
import stress
from audit import require
from controls import expand

def build(path,shift,cancel=False):
    z,_=stress.residuals(Path(path))
    sites=stress.midpoint(z,shift)
    support=sorted(set(z)|{671})
    second=[{k-1:v for k,v in stress.diagonal(*params).items()}for params in
            [(12,8,2,1),(15,5,1,7),(14,4,1,6)]]
    for lane in second:require(set(lane)<=set(support),'second diagonal')
    for k,(_,_,c,v)in zip(support,sites,strict=True):
        for j,lane in enumerate(second):v[j]+=lane.get(k,0)
        if cancel:
            # Negative translated copy on x-y=2. The degree-30 tensor cancels.
            v[0]=second[0].get(k-1,0)-second[0].get(k,0)
    if cancel:require({a+1 for a in second[0]}<=set(support),'paired projection')
    return expand(sites)
def cases(path):
    """Two translations, four calls, no additional guard addresses."""
    for shift in (-374,-365):
        yield 'parallel'+str(-shift),build(path,shift),[(1,2),(-1,-2)]
def guard(path):
    return 'coupled',build(path,-374,True),[(1,2),(-1,-2),(1,1),(1,-1)]
