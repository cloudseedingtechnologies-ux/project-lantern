"""Metered degree-18 polynomial kernel for the Astra v2.5 500-byte format.
Parsed and charged by old/meter.py + old/regulated.py. No calculations in decoding.

Exact closed-form Taylor tail theorem (1 <= |q| <= 16, degree 18, W = 4^18 * 18!):
  - b <= 5 (R <= 32): ceil(5*|q|^19 * 2^38 / (304*W * 2^(19*(7-b)))) == 1  -> allowance = 29.
  - b == 6 (R <= 64): == 1 for |q| <= 15, == 2 for |q| == 16               -> allowance = 29 or 30.
  - b == 7 (R <= 128): computed lazily AT MOST ONCE per query and shared across all b == 7 columns.
"""
def delta_pair(v, dl, dh):
    l, h = v
    if dl >= 0:
        a = l * dl if l >= 0 else l * dh
        b = h * dh if h >= 0 else h * dl
    else:
        a = h * dl if h >= 0 else h * dh
        b = l * dh if l >= 0 else l * dl
    return (a >> 128, -((-b) >> 128))


def poly(rom, cols, q):
    w = 1
    for j in range(1, 19):
        w = w * 4 * j
    base_err = None
    lo, hi = wt(rom, q)
    dl = Q - hi
    dh = Q - lo
    box = []
    for e, a, c, anchor, b in cols:
        if e == 255:
            box.append((0, 0))
        else:
            if b == 7:
                if base_err is None:
                    aq = abs(q)
                    p = aq
                    for j in range(1, 19):
                        p = p * aq
                    base_err = (28 + ceil((5 * p) << 38, 304 * w)) * w
                err = base_err
            else:
                if b == 6:
                    if abs(q) == 16:
                        err = 30 * w
                    else:
                        err = 29 * w
                else:
                    err = 29 * w
            y = c[18]
            d = 1
            for j in range(18, 0, -1):
                d = d * 4 * j
                y = y * q + d * c[j - 1]
            s = 154 + a
            v = rounded(((y - err) << s, (y + err) << s), w)
            for _ in range(e):
                v = delta_pair(v, dl, dh)
            if anchor != 0:
                l, h = wt(rom, q * anchor)
                v = delta_pair(v, l, h)
            box.append(v)
    return box
