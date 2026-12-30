"""Nested covers. The incumbent is local to the same sign subproblem."""
from pathlib import Path
from collections import Counter
import runpy
A=runpy.run_path(str(Path(__file__).with_name('bands.py')))
def selective(p,D,B,trace=None,depth=2):
    summary=Counter()
    def tree(p,D,d,prior=None):
        bound,m=A['evaluate'](p,D,B-2*d)
        for k,x in m.items():
            if k=='peak':summary[k]=max(summary[k],x+2*d)
            elif k not in ('worst_credit','worst_band_lo','worst_band_hi','where','loss','capacity','bitwidth'):summary[k]+=x
        if d==0:
            for key in ('where','loss','worst_credit','worst_band_lo','worst_band_hi'):summary[key]=m[key]
        summary['passes']+=1
        if prior is not None:bound=min(bound,prior)
        if trace is not None:trace.append((d,str(bound),m['where'],m['loss']))
        if bound<=0 or d>=depth or not m['loss'] or len(p['c'])<2:return bound
        # Split at the page introduced when a single merge incurred the
        # largest score increase. This is a heuristic, not an exact influence.
        i=m['where'];c=p['c'];u=p['U']
        child=dict(c=c[:i]+c[i+1:],U=u[:i]+u[i+1:])
        ans=None
        for z in (-1,1):
            child['v']=[a+z*b for a,b in zip(p['v'],u[i])]
            a=tree(child,D+z*c[i],d+1,bound)
            ans=a if ans is None else max(ans,a)
        return min(ans,bound)
    out=tree(p,D,0)
    return out,summary
