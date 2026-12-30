"""Optional direct pair generation for the existing symmetry-based seal."""
if not __package__:
    from importlib.util import module_from_spec,spec_from_file_location
    from pathlib import Path
    spec=spec_from_file_location('_slim_core',Path(__file__).resolve().with_name('compact.py'))
    compact=module_from_spec(spec)
    spec.loader.exec_module(compact)
else:
    from . import compact


def pairs(constants=None):
    """Yield (m, ((plus_sum, plus_difference), ...)) at k=1..128.

    Each item contains W(m*k)+W(-m*k), W(m*k)-W(-m*k) at Q250.
    The k=0 weight is exactly 1<<250. Pass only validated constants.
    """
    cs=compact.steps() if constants is None else constants
    if len(cs)!=16:raise ValueError('expected sixteen verified steps')
    last=compact._last()
    keep={}
    for m,step in enumerate(cs,1):
        a,b=compact._bases(step)
        x,y=a,b
        out=[]
        for k in range(1,129):
            t=m*k
            hit=keep.get(t)
            if hit is None:
                if k!=1:
                    x=x*a>>274
                    y=y*b>>274
                p=x>>24
                n=y>>24
                duo=(p+n,p-n)
                if last[t]!=m:keep[t]=(x,y,duo)
            else:
                x,y,duo=hit
                if last[t]==m:del keep[t]
            out.append(duo)
        yield m,tuple(out)
