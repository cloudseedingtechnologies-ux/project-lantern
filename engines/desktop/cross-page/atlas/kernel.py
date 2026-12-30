"""Numerical query arithmetic. Every function is instrumented by the frozen AST meter."""
MASS_ERR = 3328001
VALUE_ERR = 425984001
UNIT_SHIFT = 126


def unpack_box(mass, fields, drop, shift_code, mask):
    shift = 310 + shift_code
    low = (mass << shift) - MASS_ERR
    high = ((mass + 1) << shift) - 1 + MASS_ERR
    box = [(low,high)]
    for j,t in enumerate(fields):
        if mask & (1 << j):
            box.append((0,0))
        else:
            a = (t << drop) - VALUE_ERR
            b = ((t+1) << drop) - 1 + VALUE_ERR
            box.append((a,b))
    return box


def exclude_relative(box, words, mask):
    if mask == 15:
        return False
    dl,dh = box[0]
    d = dl+dh
    t = dh-dl
    small = True
    need2 = 0
    size = 0
    for (lo,hi),word in zip(box[1:],words,strict=True):
        u = max(abs(lo),abs(hi)) << 127
        if u > dl:
            small = False
        size = size + u*u
        center = (lo+hi) << UNIT_SHIFT
        p = abs(center-d*lift(word))
        width = (hi-lo) << UNIT_SHIFT
        penalty = ceil((p+abs(center))*t,d)
        left = 10*max(0,p-width-penalty)
        need2 = need2 + left*left
    return small or need2 > size
