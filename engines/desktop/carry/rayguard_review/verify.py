"""RayGuard arithmetic review. Quartz certification and call policy are external."""
from fractions import Fraction
from math import gcd
from pathlib import Path
from runpy import run_path

ROOT = Path(__file__).resolve().parents[1]
P = run_path(str(ROOT / 'prism_review/verify.py'))
need = P['need']
verify_truth = P['verify_truth']


def _direction(rows):
    groups = {}
    for x, y, *v in rows:
        z = groups.setdefault((x, y), [0]*4)
        for i, tick in enumerate(v):
            z[i] += tick
    ref = next((v for v in groups.values() if any(v)), None)
    if ref is None:
        return None
    pivot = next(i for i, t in enumerate(ref) if t)
    common = gcd(*ref) * (1 if ref[pivot] > 0 else -1)
    d = tuple(t // common for t in ref)
    if max(map(abs, d)) > 7:
        return None
    for v in groups.values():
        if any(x*d[pivot] != v[pivot]*y for x, y in zip(v, d)):
            return None
    return d


def layout(rows, quartz, packet, rom):
    """Return (Prism mapping, verified direction or None)."""
    need(type(rows) in (list, tuple) and len(rows) == 2048, 'rows')
    P['T']['_project'](rows, (1, 0))
    need(type(packet) in (bytes, bytearray) and len(packet) == 15872, 'packet')
    # The Prism verifier below independently checks every tag against Quartz.
    has_tail = any(packet[512*(i//46)+11*(i%46)+10] >= 16 for i in range(544))
    d = _direction(rows) if has_tail else None
    code = 0 if d is None else sum((x % 16) << (4*i) for i, x in enumerate(d))
    stripped = bytearray(packet)
    for at in range(510, 6144, 512):
        need(int.from_bytes(packet[at:at+2], 'little') == code, 'direction code')
        stripped[at:at+2] = bytes(2)
    boxes = P['layout'](rows, quartz, stripped, rom)
    return boxes, d


def check(boxes_at_q, d):
    """Strict exclusion on a verified tail with its verified direction."""
    _, tail, _ = boxes_at_q
    if d is None or tail is None:
        return False
    need(type(d) is tuple and len(d) == 4 and all(type(t) is int for t in d)
         and max(map(abs, d)) <= 7 and gcd(*d) == 1 and next(t for t in d if t) > 0,
         'primitive direction')
    den, upper = tail[0]
    need(len(tail) == 5 and den == upper and den > 1 << 133 and den.bit_count() == 1,
         'tail denominator')
    scale = den >> 133
    k = []
    for lo, hi in tail[1:]:
        mu = (lo+hi) // 256
        need((lo, hi) == (128*(mu-2), 128*(mu+2)), 'tail radius')
        closest = round(Fraction(mu, scale))
        if 2*(abs(mu-closest*scale)+2) > scale:
            return False
        k.append(closest)
    if not any(k):
        return False
    need(max(map(abs, k)) <= 33, 'screened range')
    # Minimum of 99 ||d||² t² − 200 (k·d)t + 100 ||k||².
    # Equality gives a nonzero rational contact impossible for a legal stream.
    dot = sum(x*y for x, y in zip(k, d))
    return 100*dot**2 <= 99*sum(x*x for x in k)*sum(y*y for y in d)
