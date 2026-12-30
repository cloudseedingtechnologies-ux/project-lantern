"""Public exponential constants for the fixed 32 × 257 scalar grid.

No stored exponential table. Use steps() once and pass its result to rows().
Use checked() to authenticate a supplied sixteen-word byte string before reuse.
Numerical certificates, maxima and tariff counts are in the independent audit.
"""
__all__=("steps","step_bytes","checked","row","rows")
_H=1<<668
_MASK=(1<<334)-1
_INVERSE=1<<548
_ONE=1<<250


def _seed():
    z=_H
    for i in range(50,0,-1):
        z=_H+z//(i<<9)
    return z


def _ladder():
    y=_seed()
    c,d=y>>334,y&_MASK
    yield y
    for _ in range(15):
        a,b=y>>334,y&_MASK
        y=a*c+((a*d+b*c+((b*d)>>334))>>334)
        yield y


def steps():
    """Return the sixteen Q656 public integer floors, starting at +1."""
    return tuple(v>>12 for v in _ladder())


def step_bytes():
    """Pack the legacy 1,328-byte Q656 subset, using 83 bytes per entry."""
    return b''.join(a.to_bytes(83,'little')for a in steps())


def checked(blob):
    """Verify an optional complete sixteen-step blob. Return trusted integers."""
    data=memoryview(blob).tobytes()
    if len(data)!=1328:raise ValueError('wrong length')
    a=steps()
    if any(data[83*i:83*i+83]!=v.to_bytes(83,'little') for i,v in enumerate(a)):
        raise ValueError('invalid Q656 step')
    return a


def _bases(step):
    if type(step)is not int or step.bit_length()!=657:
        raise ValueError('expected verified Q656 step')
    a=step>>382
    return a,_INVERSE//(a+1)


def _direct(step):
    a,b=_bases(step)
    x,y=a,b
    v=[_ONE]*257
    v[129]=a>>24
    v[127]=b>>24
    for k in range(2,129):
        x=x*a>>274
        y=y*b>>274
        v[128+k]=x>>24
        v[128-k]=y>>24
    return tuple(v)


def row(m,step=None):
    """Tuple of Q250 weights at k=-128..128. An explicit step must be steps()[m-1]."""
    if type(m)is not int or not 1<=m<=16:raise ValueError('magnitude')
    return _direct(steps()[m-1] if step is None else step)


def _last():
    # Structural last use, also valid for a compact array implementation.
    a=bytearray(2049)
    for m in range(1,17):
        a[m:129*m:m]=bytes([m])*128
    return a


def _shared(cs):
    last=_last()
    live={}
    for m,step in enumerate(cs,1):
        a,b=_bases(step)
        x,y=a,b
        v=[_ONE]*257
        for k in range(1,129):
            t=m*k
            hit=live.get(t)
            if hit is None:
                if k!=1:
                    x=x*a>>274
                    y=y*b>>274
                u=x>>24
                z=y>>24
                if last[t]!=m:live[t]=(x,y,u,z)
            else:
                x,y,u,z=hit
                if last[t]==m:del live[t]
            v[128+k]=u
            v[128-k]=z
        yield m,tuple(v)


def rows(constants=None,*,shared=True):
    """Stream (m, signed_row) in ascending m. Use steps() or checked() for constants.

    Index signed_row[128+k] for +m, signed_row[128-k] for -m.
    The optional shared schedule caches prior common products across rows.
    """
    cs=steps() if constants is None else constants
    if len(cs)!=16:raise ValueError('expected sixteen verified steps')
    if shared:
        yield from _shared(cs)
    else:
        for m,step in enumerate(cs,1):
            yield m,_direct(step)
