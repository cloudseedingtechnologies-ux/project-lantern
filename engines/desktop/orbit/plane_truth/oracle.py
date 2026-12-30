"""Offline two-dimensional scalar-logit referee.

reference(rows, q) accepts 2048 tuples (x,y,v0,v1,v2,v3) and a query tuple
(a,b). Every integer tick is validated before grouping. No projected logit
is rescaled or rounded. See NOTE.md for the public result and proof scope.
"""
from collections.abc import Mapping, Set
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

BACKEND_SHA256 = "f241e44e6ad646aa6822a0669454df0148212101ce11066a2261cedf6416b516"


def _load_referee():
    path = Path(__file__).resolve().parents[1] / "referee" / "truth.py"
    code = path.read_bytes()
    if sha256(code).hexdigest() != BACKEND_SHA256:
        raise ImportError("scalar referee source differs from the reviewed version")
    scope = {"__name__": "_pinned_plane_backend", "__file__": str(path)}
    exec(compile(code, str(path), "exec"), scope)
    return scope["Truth"], scope["_weight"]


_Truth, _weight = _load_referee()


def _project(rows, q):
    if type(q) is not tuple or len(q) != 2 or any(type(x) is not int for x in q):
        raise ValueError("query must be an integer pair (a,b)")
    a,b = q
    if not 1 <= abs(a) + abs(b) <= 16:
        raise ValueError("query requires 1 <= |a|+|b| <= 16")
    if isinstance(rows, (Mapping, Set, bytes, bytearray, memoryview, str)):
        raise ValueError("expected an ordered iterable of row tuples")
    try:
        source = iter(rows)
    except TypeError as exc:
        raise ValueError("expected an ordered iterable of row tuples") from exc
    totals = {}
    count = 0
    for row in source:
        count += 1
        if count > 2048:
            raise ValueError("expected exactly 2048 rows")
        if type(row) is not tuple or len(row) != 6:
            raise ValueError("expected six integer ticks per row tuple")
        for tick in row:
            if type(tick) is not int or not -128 <= tick <= 128:
                raise ValueError("row ticks must be integers in [-128,128]")
        x,y,v0,v1,v2,v3 = row
        h = a*x + b*y
        acc = totals.get(h)
        if acc is None:
            totals[h] = [1,v0,v1,v2,v3]
        else:
            acc[0] += 1
            acc[1] += v0
            acc[2] += v1
            acc[3] += v2
            acc[4] += v3
    if count != 2048:
        raise ValueError("expected exactly 2048 rows")
    return tuple((h, c, (v0,v1,v2,v3))
                 for h,(c,v0,v1,v2,v3) in sorted(totals.items()))


@lru_cache(maxsize=8)
def _prepared(groups):
    # The scalar backend forms exp(code*multiplier/512). The supplied
    # code is the entire dot product, so the multiplier must be one.
    return _Truth(groups, 1)


def reference(rows, q):
    """Return a reusable exact-enclosure audit with closest/check/contains
    and POSSIBLE / IMPOSSIBLE / UNDECIDED BF16 feasibility.
    """
    return _prepared(_project(rows, q))
