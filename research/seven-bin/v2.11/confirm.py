"""Prospective input panel. Standard library, Python 3.12 and adjacent cases211.py."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

# Separate module namespace so importing this file cannot change the earlier panel.
_spec = spec_from_file_location('_lantern_confirmation_base',Path(__file__).with_name('cases211.py'))
_b = module_from_spec(_spec)
_spec.loader.exec_module(_b)
A = _b.A
PLAN = _b.PLAN
_b.DEEP = ((133,3),(132,5),(132,7),(131,5),(131,7),(130,3),(130,7),(129,5))
_b.HIGH = ((129,7),(128,5),(128,7),(127,3),(126,3),(126,7),(125,5),(124,3),
           (123,5),(122,1),(121,3),(120,1),(119,3),(118,5),(116,1),(115,3))
_b.LOW = ((114,3),(111,5),(106,3),(101,7),(96,5),(94,3),(91,3),(90,1))
_b.SMALL = (1,3,4,6,8,9,10,12,14,19,20,21,22,24,26,28,30,34,35,48,
            61,67,129,251,259,319,323,1009,(1<<17)-1,(1<<34)-3,(1<<34)+3,(1<<60)-3)
_b.BROAD = (2,11,37,259,(1<<34)+3,(1<<60)-3,(1<<60)+3,1<<105,1<<124,1<<146,
            A//11,A//5,3*A//5,A-3,A)
_original_matched = _b._matched
_original_sphere = _b._sphere
_original_chart = _b._chart_fields


def _matched(rng,h):
    _,base,s,_,mass = _original_matched(rng,h)
    spec = ((126,3),(125,5),(125,7),(124,3),(123,5),(122,1),(120,1),(116,1))
    t = _b._tick(spec[h%8])
    v = _b._direction(base,(0,1),(1,-1))
    # Normal projection one. Its dot product with v is -1 or 2.
    w = (_b._direction(base,(1,1),(2,1),(4,-1)) if h%2 else
         _b._direction(base,(0,1),(1,-1),(3,1)))
    fields = [([x<<70 for x in _b._field(10,t,True)],v),
              ([323*x for x in _b._field(20,t,True)],w)]
    return t,base,s,fields,mass


def _chart(rng,name,h):
    t,base,s,fields = _original_chart(rng,name,h)
    # A new tangent with squared norm 4 and zero coordinate sum.
    w = _b._direction(base,(0,1),(1,-1),(2,-1),(4,1))
    fields[1] = fields[1][0],w
    return t,base,s,fields


def _sphere(rng,h):
    _,rows = _original_sphere(rng,h)
    ts = (2,5,11,19,29,37,129,259,(1<<34)+3,(1<<60)-3,1<<105,1<<124,
          1<<141,1<<146,A//9,A//5)
    return ts[h%16],rows


_b._matched = _matched
_b._chart_fields = _chart
_b._sphere = _sphere


def cases(seed:bytes):
    if type(seed) is not bytes or len(seed)!=32:
        raise ValueError('expected 32 bytes')
    sub = sha256(b'Lantern 211 separate confirmation inputs v1\0'+seed).digest()
    for family,tag,tick,rows in _b.cases(sub):
        yield family,'confirm-'+tag,tick,rows


def validate():
    """One distinct development seed, with the original input-only checks."""
    seed = sha256(b'Lantern 211 confirmation isolated test seed v1').digest()
    # Feed the actual transformed stream through the earlier structural audit.
    gen = _b._cases
    def stream(unused,audit):
        sub = sha256(b'Lantern 211 separate confirmation inputs v1\0'+seed).digest()
        for family,tag,tick,rows in gen(sub,audit):
            yield family,'confirm-'+tag,tick,rows
    _b._cases = stream
    try:
        _b.validate()
    finally:
        _b._cases = gen
