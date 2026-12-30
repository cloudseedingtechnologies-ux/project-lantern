"""Independent synthetic twin inputs for the Lantern limits check."""
from math import comb


def twins(k, amplitude, pad=0, layout="split"):
    """13,16 select aligned targets. -1,+1 select opposite targets.
    Padding 0=none, 1=zero keys, 2=spare tags. Layout 'unit' expands masses.
    The caller enforces the 512 physical row and 1024 total mass caps.
    """
    if k < 2 or amplitude not in (13, 16, -1, 1) or pad not in (0, 1, 2):
        raise ValueError("family")
    if layout not in ("split", "unit", "whole"):
        raise ValueError("layout")
    rows = []
    for j in range(k + 1):
        chi, m = (-1)**(k-j), comb(k, j)
        for s in (-1, 1):
            if abs(amplitude) == 1:
                t, y = 2*s*chi, (29*s + 3*amplitude*chi)//2
            else:
                t, y = 0, amplitude*chi
            v = (16*s, 16*s, t, y) + (0,)*60
            w = [m]
            if layout == "split" and s < 0 and j == 1:
                w = [1, m-1]
            if layout == "unit":
                w = [1]*m
            rows.extend(((j-k//2, 0, 0), (0,)*61, v, h) for h in w)
    if pad:
        for s in (-1, 1):
            for d in (-1, 1):
                b = (d if pad == 2 else 0,) + (0,)*60
                v = (16*s, 16*s, s, 14*d) + (0,)*60
                rows.append(((0,)*3, b, v, 1))
    return rows
