"""Synthetic near-threshold pairs on the planar BF16 query grid, revision 1."""
from functools import lru_cache
from random import Random


# Frozen sums of centered Euler products. See calibrate.py for synthesis.
_STEPS = {
    2: (
        (8,1,7,8), (9,9,13,35), (-9,1,1,9), (-10,6,13,22),
        (-11,11,18,38), (11,1,1,17), (12,1,22,31), (-13,3,15,41),
        (-14,2,13,23), (15,2,15,38), (-16,6,30,33), (-16,1,1,11),
        (-17,6,10,11),
    ),
    4: (
        (8,2,3,19), (-9,10,16,31), (-9,1,1,3), (-10,10,17,30),
        (10,1,1,25), (-11,3,13,37), (-12,14,23,47), (-12,2,7,41),
        (13,9,13,43), (-13,1,3,5), (14,3,4,43), (-15,11,11,47),
        (-16,18,20,33), (-16,1,1,47), (17,3,12,26),
    ),
    9: (
        (8,4,8,8), (-9,11,17,35), (-9,9,11,13), (9,1,1,1),
        (10,11,19,37), (-11,12,20,25), (-11,1,3,7), (-12,6,19,45),
        (-13,15,23,51), (-13,3,6,14), (14,1,9,16), (-15,3,24,52),
        (-16,12,16,43), (16,1,1,19), (17,1,14,22),
    ),
    11: (
        (8,3,8,13), (-9,10,14,27), (10,12,19,38), (10,12,19,38),
        (10,2,5,32), (11,1,20,36), (12,9,11,36), (13,5,25,31),
        (-14,9,21,46), (-15,12,27,58), (-16,14,27,34), (-16,2,2,11),
        (-17,3,12,22),
    ),
    16: (
        (8,1,15,30), (8,1,1,4), (-9,11,17,35), (-9,4,6,23),
        (-9,1,1,3), (10,6,11,38), (-10,1,1,3), (-11,2,18,21),
        (-12,13,14,41), (-12,1,1,24), (-13,5,13,37), (-14,6,22,24),
        (15,3,26,28), (-16,6,18,43), (-16,1,3,3), (17,3,11,19),
    ),
    18: (
        (8,5,6,17), (-9,9,11,27), (9,1,1,7), (10,11,13,21),
        (10,1,1,11), (-11,7,11,41), (-11,1,2,2), (-12,7,15,18),
        (13,8,17,38), (-14,13,23,28), (-15,16,25,28), (-16,3,28,44),
        (-17,7,11,15),
    ),
    20: (
        (8,5,6,19), (-8,1,1,4), (9,3,13,35), (-9,1,1,3),
        (10,11,15,29), (-10,1,1,7), (11,1,21,31), (-12,8,17,45),
        (-13,13,25,45), (-13,1,7,13), (-14,1,11,32), (-15,9,21,51),
        (16,18,23,28), (16,1,1,9), (17,6,16,19),
    ),
    22: (
        (8,3,13,16), (-9,11,17,35), (-9,4,13,22), (9,1,1,9),
        (-10,11,13,39), (-10,1,4,4), (-11,3,11,17), (-12,13,23,26),
        (13,4,16,39), (14,16,27,53), (14,1,8,37), (15,8,9,28),
        (-16,17,27,29), (-16,2,4,7), (-17,1,10,18),
    ),
    24: (
        (8,5,8,17), (-9,11,13,25), (10,12,19,38), (10,1,5,25),
        (11,13,18,26), (-11,1,2,4), (12,2,8,24), (13,3,6,18),
        (-14,6,14,50), (-15,16,29,50), (-15,1,1,19), (16,6,17,20),
        (-16,1,1,5), (-17,7,11,13),
    ),
    'echo': (
        (8,4,8,8), (-9,11,17,35), (-9,9,11,13), (9,1,1,1),
        (10,11,19,37), (-11,12,20,25), (-11,1,3,7), (-12,6,19,45),
        (-13,15,23,51), (-13,3,6,14), (14,1,9,16), (-15,3,24,52),
        (-16,16,17,30),
    ),
    'twin': (
        (8,10,14,18), (-8,1,1,2), (-9,7,16,30), (9,1,3,7),
        (10,7,9,23), (10,1,1,3), (11,8,9,14), (-12,12,19,39),
        (12,2,3,5), (-13,7,13,33), (-14,3,6,37), (-15,15,15,19),
        (16,10,25,62), (17,17,31,63), (-17,3,5,7), (18,6,11,31),
        (-19,3,21,67), (20,11,28,28), (-21,2,22,63), (22,1,3,83),
        (-23,4,16,23), (-24,1,22,25),
    ),
    'tangent': (
        (8,9,13,26), (-8,1,2,5), (9,11,17,17), (9,1,2,4),
        (-10,5,9,19), (-11,8,13,30), (-11,1,1,7), (-12,2,22,44),
        (13,5,15,31), (14,9,23,52), (15,9,13,51), (16,11,13,23),
        (-17,6,12,41), (18,13,22,33), (-19,13,16,62), (-20,11,19,63),
        (21,5,23,37),
    ),
    'slant': (
        (8,8,11,17), (-8,1,2,3), (-9,11,16,34), (-9,1,1,9),
        (10,7,16,22), (11,13,21,41), (11,2,8,15), (-12,12,21,45),
        (12,1,2,7), (-13,4,8,47), (14,11,14,19), (-14,1,1,6),
        (-15,8,14,19),
    ),
}


def _runs(*lengths):
    return tuple(i for n in lengths for i in range(1, n+1))


def _centered(width, steps, double=False):
    p = (1,)
    for h in steps:
        pad = (0,)*h
        p = tuple(u-v for u, v in zip(pad+p, p+pad))
    if double:
        p = tuple(u+v for u, v in zip((0,)+p, p+(0,)))
    gap = width-len(p)
    if gap < 0 or gap % 2:
        raise ArithmeticError("off grid")
    pad = (0,)*(gap//2)
    return pad+p+pad


@lru_cache(None)
def _profile(width, label):
    y = [0]*width
    for signed, u, v, h in _STEPS[label]:
        m = abs(signed)
        j = (618*m+500)//1000
        steps = _runs(m-1, j-1, m-j-1)+(u, v, h)
        p = _centered(width, steps)
        sign = 1 if signed > 0 else -1
        for i, a in enumerate(p):
            y[i] += sign*a
    return tuple(y)


def _arc(r):
    k, l = (1, 0, 1, 1), (1, 1, 0, -1)
    move = _centered(256, _runs(16, 10, 6), double=True)
    spacing = r.randint(38, 61)
    x0, y0 = r.choice((-128, -127)), r.randint(-4, 4)
    for j, (count, a, b) in enumerate(((1, 11, 0), (2, 22, 2), (2, 20, 4),
                                      (2, 18, 2), (1, 9, 0))):
        lanes = [_profile(256, a*u+b*v) if a*u+b*v else (0,)*256
                 for u, v in zip(k, l)]
        for i, w in enumerate(zip(*lanes)):
            key = x0+i, y0+(j-2)*spacing
            step = move[i] if j == 2 else 0
            yield (key,)*count, w, tuple(step*c for c in l)


def _echo(r):
    f = _profile(256, "echo")
    move = _centered(256, _runs(15, 9, 7))
    x0, y0 = r.randint(-12, 12), r.choice((-128, -127))
    for j, scale in enumerate((1, 0, -1, -1, -1, -1, 0, 1)):
        for i, (u, v) in enumerate(zip(f, move)):
            key = x0+32*j-112, y0+i
            yield (key,), (u,)*4, (scale*v,)*4


def _representative(t, multiplier):
    # Odd representative in [-5,5], paired across reflection about zero.
    v = (multiplier*t+5) % 10 - 5
    # Choose the odd member of this residue modulo five.
    if v % 2 == 0:
        v += 5 if v <= 0 else -5
    return -5 if v == 5 and t < 0 else v


def _twin(r):
    f = _profile(512, "twin")
    move = _centered(512, _runs(24, 15, 9))
    x0, y0 = r.randint(-16, 16), r.randint(-16, 16)
    for i, (a, b) in enumerate(zip(f, move)):
        t = 2*i-511
        for arm in (1, -1):
            u, v = t, _representative(t, 2*arm)
            if arm < 0:
                u, v = v, u
            p, q = (u+1)//2, (v-3)//2
            key = x0+(2*p-q)//5, y0+(p+2*q)//5
            lane = (1, arm, -arm, -1)
            yield (key,)*2, tuple(a*w for w in lane), tuple(arm*b*w for w in lane)


def _tilted(r):
    f = _profile(204, "slant")
    move = _centered(204, _runs(14, 9, 5))
    pitch = r.randint(16, 25)
    x0, y0 = r.randint(-1, 1), r.randint(-1, 1)
    for i, (a, b) in enumerate(zip(f, move)):
        t = i-102
        for sign in (1, -1):
            key = x0+t+sign*pitch, y0-t+sign*pitch
            yield (key,)*(5+(-2 <= t < 2)), (a, 2*a, 2*a, 4*a), (0, sign*b, 0, 0)


def _tangent(r):
    f = _profile(400, "tangent")
    move = _centered(400, _runs(22, 14, 8), double=True)
    for i, (a, b) in enumerate(zip(f, move)):
        t = i-200
        choices = [(x, (3*x-t)//2) for x in range(-128+t%2, 129, 2)
                   if abs(3*x-t) <= 256]
        keys = tuple(r.sample(choices, 5+(-24 <= t < 24)))
        # Side -1 has no displacement and stays on the tangent line.
        yield keys, (a, 2*a+b, 2*a, 4*a), (0, b, 0, 0)


_BUILDERS = (("arc", _arc), ("echo", _echo), ("twin", _twin),
             ("slant", _tilted), ("tangent", _tangent))


def targets(name):
    """Return the designated queries for the supplied generated stream name."""
    family = name.split("_", 1)[1]
    if family == "arc":
        return tuple((s, j) for s in (-1, 1) for j in range(-15, 16))
    if family == "echo":
        return tuple((j, s) for s in (-1, 1) for j in range(-15, 16))
    if family == "twin":
        return ((2, 1), (-2, -1), (-1, 2), (1, -2))
    if family == "slant":
        return tuple((b+s, b) for s in (-1, 1) for b in range(-8, 9)
                     if abs(b+s)+abs(b) <= 16)
    if family == "tangent":
        return ((3, -2), (-3, 2))
    raise KeyError(name)


def generate(seed: bytes):
    """Yield ten (name, family, rows) triples in five consecutive pairs."""
    for j, (family, build) in enumerate(_BUILDERS):
        r = Random(b"direction-controls-v1/"+family.encode("ascii")+b"/"+seed)
        sites = tuple(build(r))
        lane = [(i, r.choice((-1, 1))) for i in r.sample(range(4), 4)]
        sides = [-1, 1]
        r.shuffle(sides)
        for side_index, side in enumerate(sides):
            rows = []
            for keys, base, bump in sites:
                sums = [sign*(base[i]+side*bump[i]) for i, sign in lane]
                if max(map(abs, sums)) > len(keys)*128:
                    raise ArithmeticError("physical row capacity")
                for key, left in zip(keys, reversed(range(len(keys)))):
                    part = tuple(r.randint(max(-128, t-128*left), min(128, t+128*left))
                                 for t in sums) if left else tuple(sums)
                    rows.append(key+part)
                    sums = [u-v for u, v in zip(sums, part)]
            r.shuffle(rows)
            yield f"d{2*j+side_index:02d}_{family}", family, tuple(rows)
