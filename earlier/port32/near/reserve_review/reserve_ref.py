"""Independent offline verification of the two optional Trim32S extensions."""
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

_path=Path(__file__).resolve().parents[1]/"trim_s_review"/"slim_ref.py"
_spec=spec_from_file_location("_reserve_slim",_path)
_s=module_from_spec(_spec)
_spec.loader.exec_module(_s)
_check=_s._check
_limited=_s._lens._limited
_mul=_s._lens._mul
_scalar=_s._scalar
vote=_s.vote
__all__=("layout","original","verify_rom","vote","parent_rom","constants")
SCALE=1<<560
HALF=1<<280


def _kind(kind):
    _check(kind in ("Extra338","Reserve"),"unknown extension")


def _small(x,j):
    """0 <= j <= 16. Use only shifts and additions on the wide argument."""
    return _limited(sum(x<<i for i in range(5) if j>>i&1))


@lru_cache(maxsize=1)
def constants():
    """Q560 directed proof of every public step floor."""
    A=1<<580
    steps=[]
    # The omitted Taylor tail through degree 96 is below one Q580 unit,
    # since exp(1/32)<2 and 97! > 2^(580+1-5*97).
    _check(sum(j.bit_length()-1 for j in range(1,98))>580+1-5*97,"series bound")
    for q in range(1,17):
        lo=hi=A
        for i in range(96,0,-1):
            d=i<<9
            lo=A+_small(lo,q)//d
            hi=A-(-_small(hi,q)//d)
        value=lo>>20
        _check(value==(hi+1)>>20,"unresolved Q560 floor")
        steps.append(value)
    return tuple(steps)


@lru_cache(maxsize=3)
def _rom(data,kind):
    _kind(kind)
    base=data
    if kind=="Reserve":
        for i,expected in enumerate(constants()):
            off=65280+71*i
            _check(int.from_bytes(data[off:off+71],"little")==expected,"incorrect Reserve constant")
        base=data[:65280]+bytes(16*71)+data[66416:]
    _check(not any(base[65280:69410]),"expected paired ROM and zero padding")
    _s.unpaired(base)
    return base


def parent_rom(rom,kind):
    """Verify every byte, and return the paired ROM without the additional table."""
    return _rom(_scalar._block(rom,69649,'ROM'),kind)


def verify_rom(rom,kind):
    parent_rom(rom,kind)
    return True


def _one(x,y):
    """Floor(x*y/2^560) via exact half products."""
    a,b=divmod(x,HALF)
    c,d=divmod(y,HALF)
    cross=_limited(_mul(a,d)+_mul(b,c)+(_mul(b,d)>>280))
    return _limited(_mul(a,c)+(cross>>280))


def _times(x,y):
    """A large weight times a signed group total."""
    hi,lo=divmod(x,HALF)
    return _limited((_mul(hi,y)<<280)+_mul(lo,y))


def _moments(q,groups):
    step=constants()[abs(q)-1]
    x=SCALE
    vector=[0]*5
    lo,hi=min(groups),max(groups)
    keys=range(lo,hi+1) if q>0 else range(hi,lo-1,-1)
    for j,k in enumerate(keys):
        if j:x=_one(x,step)
        _limited(x,572)
        if k in groups:
            for i,tick in enumerate(groups[k]):
                vector[i]=_limited(vector[i]+_times(x,tick),590 if i else 583)
    return vector[0],vector[1:]


def _peel(data,kind):
    _kind(kind)
    m,w,t=data[:3]
    n=m&63
    d,mask=divmod(t,16)
    a=4-mask.bit_count()
    count=a*n
    stride,expected=_s._trim._port._geometry(a,n)
    flags=int.from_bytes(data[3:7],"little")
    _check(flags.bit_count()==n and expected==w,"base geometry")
    marked=tuple(q for i,q in enumerate(_s._Q) if flags>>i&1)
    if m&128:
        _,start=_s._ordinary(data,True,32-n,a,stride)
    else:
        start=7+(32-n)*stride
    stop=(start+count*(1+d)+sum(data[start:start+count]) if d
          else start+count*w)
    _check(stop<=512,"payload")
    r=0
    if count and 14<=w and w+d==42:
        slack=(512-stop)//count
        if kind=="Extra338":
            if slack and max(map(abs,marked))<=2:
                r=1
        else:
            r=min(10,slack)
    end=stop+r*count
    _check(bool(m&64)==bool(r),"extension flag")
    _check(end<=512 and not any(data[end:]),"total size or trailing bytes")
    prior=bytes((m&191,))+data[1:stop]+bytes(15872-stop)
    # Check canonical ordinary encoding and the required growth.
    _s.original(prior)
    return prior,r,marked,data[stop:end]


def original(packet,kind):
    """Recover the full preceding Trim32S packet. Use layout for the content check."""
    return _peel(_scalar._block(packet,15872,"packet"),kind)[0]


def layout(raw,packet,rom,kind):
    """All sequential boxes in increasing precision, irrespective of early exits."""
    data=_scalar._block(raw,20480,"raw")
    base=parent_rom(rom,kind)
    prior,r,marked,tail=_peel(_scalar._block(packet,15872,'packet'),kind)
    boxes=_s.layout(data,prior,base)
    if not r:
        return boxes
    groups=_scalar._group(data)
    pitch=8*r if kind=="Extra338" else 8*r-2
    frac=330+pitch
    pos=0
    for q in marked:
        c,old_f,rad,mask=boxes[q][-1]
        _check(old_f==330 and rad==2 and frac<=408,"parent scale")
        if kind=="Extra338":
            inc=int.from_bytes(base[69410:69471],"little")
            mass,values=_s._lens._high_moments(q,groups,inc)
        else:
            mass,values=_moments(q,groups)
        new=[]
        for i,v in enumerate(values):
            # Sum completely before scaling. Large terms can cancel here.
            top=_limited(v<<(126+frac))
            target=top//mass
            x=0
            if not mask>>i&1:
                adj=int.from_bytes(tail[pos:pos+r],"little",signed=kind=="Reserve")
                pos+=r
                x=_limited((c[i]<<pitch)+adj,511)
            if target!=x:
                raise ValueError(f"incorrect appended digits at q={q}, lane {i}")
            new.append(x)
        boxes[q].append((tuple(new),frac,2,mask))
    _check(pos==len(tail),"consumed tail")
    return boxes
