"""Equivalent direct-address version of paired.pairs(), with identical arithmetic."""
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
spec=spec_from_file_location('_indexed_core',Path(__file__).resolve().with_name('compact.py'))
compact=module_from_spec(spec)
spec.loader.exec_module(compact)


def pairs(constants=None):
    """Yield one positive magnitude and its ordered 128 signed sum/difference pairs."""
    cs=compact.steps() if constants is None else constants
    if len(cs)!=16:raise ValueError('expected sixteen verified steps')
    last=compact._last()
    # Logical layout can combine a slot and expiry in each 16-bit address entry.
    live=[None]*2049
    for m,step in enumerate(cs,1):
        a,b=compact._bases(step)
        x,y=a,b
        out=[]
        for t in range(m,m*129,m):
            hit=live[t]
            if hit is None:
                if t!=m:
                    x=x*a>>274
                    y=y*b>>274
                u=x>>24
                v=y>>24
                duo=(u+v,u-v)
                if last[t]!=m:live[t]=(x,y,duo)
            else:
                x,y,duo=hit
                if last[t]==m:live[t]=None
            out.append(duo)
        yield m,tuple(out)
