"""Constructed physical controls for both sides of known midpoint contacts."""
from pathlib import Path
from struct import pack,iter_unpack
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'duplex_review'))
from fixtures_local import cases as earlier,poly

def shifted():
    p=poly(36)
    a=[0]*256
    for j,v in enumerate(p):
        a[j+24]+=v
        a[j+23]-=v
    return a

def draw(sums):
    assert len(sums)==256
    raw=bytearray()
    for k,row in enumerate(sums,-128):
        t=[divmod(x,8) for x in row]
        for j in range(8):
            v=[a+(j<b)for a,b in t]
            assert len(v)==4 and max(map(abs,v))<=128
            raw+=pack('<5h',k,*v)
    return bytes(raw)

def cases():
    for name,raw in earlier():
        yield name,raw
        if name.startswith('mid_'):
            yield 'negative_'+name,b''.join(pack('<5h',k,-a,-b,-c,-d)
                                              for k,a,b,c,d in iter_unpack('<5h',raw))
    yield 'four_sides',draw([(257+t,257-t,-257-t,-257+t)for t in shifted()])
    yield 'shared_tie',draw([(257+t,257-t,-259,259)for t in shifted()])
    yield 'tiny_sign',draw([(257,t,-t,0)for t in shifted()])
    yield 'true_ties',draw([(257,-257,259,-259)]*256)
