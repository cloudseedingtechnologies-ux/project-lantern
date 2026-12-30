"""Carry challenge v1. Python standard library only.

Score all 544 legal planar queries on each stream from generate(seed).
targets(name) identifies the subset selected before testing. The integer
recipes are frozen. No reader, score, file or floating-point fit is consulted.
"""
from functools import lru_cache
from random import Random


_CARRY_H = '64545353435243334242223121112021111011001010001010001'
_PIVOT_H = '54435354434343324142223121212021111010001010001'
_PIVOT_D = '43444243324232223122112121111010010010001'
_HINGE_D = '33333233333332222222222121112111111011001'

_STEPS = {
    'A': (
        (1, '21121121111011001', 0, 48, 321),
        (1, '32222121101010001', 0, 138, 940),
        (-1, '2222212120202010101', 0, 47, 199),
        (1, '22222121212111111010001', 0, 124, 708),
        (-1, '2222212121212111201010101', 0, 210, 350),
        (1, '32222222222121111010011', 0, 97, 949),
        (1, '3222323222212111111100101', 0, 246, 397),
        (1, '3222332221212211212111101', 0, 109, 718),
        (1, '23322222222222212111111011101', 0, 104, 738),
        (1, '2332323122212112212111211110201', 0, 4, 349),
        (-1, '3332323222212121212121212111101', 0, 133, 549),
        (1, '32333232223222222121112111111010001', 29, 231, 0),
        (1, '33333232323232222122111111111010001', 0, 136, 675),
    ),
    'B': (
        (1, '2111112110101010101', 12, 33, 0),
        (1, '31222121111010001', 0, 183, 461),
        (1, '2221212121111011101', 0, 77, 1259),
        (1, '22222121212120111010001', 0, 180, 737),
        (-1, '3232212121212111101', 0, 97, 389),
        (1, '3232322221211111101', 0, 1, 1189),
        (1, '333232322121211110101', 0, 18, 979),
        (1, '33323232222121112110101', 0, 16, 547),
        (1, '333222222221212121212111101', 0, 116, 238),
        (-1, '33323222212121212121212111111', 0, 28, 687),
        (-1, '4332323232323121212110101010101', 0, 215, 144),
        (-1, '3333323232323122212111101111101', 0, 107, 545),
        (1, '32233332223232212231112121101011100010001', 0, 69, 313),
    ),
    'C': (
        (1, '21221121111010001', 0, 55, 1243),
        (1, '3222212120101', 0, 203, 415),
        (-1, '3221212221201000101', 0, 218, 915),
        (1, '222121222121210110101', 0, 16, 196),
        (-1, '3232212121212111101', 0, 4, 878),
        (1, '2222323121212111201110101', 0, 238, 506),
        (1, '3222323221212111201110101', 0, 17, 168),
        (-1, '3222323221312111202110101000101', 0, 15, 334),
        (1, '32322222222222212111111011101', 0, 88, 117),
        (-1, '3332313221322211312111101000101', 0, 4, 603),
        (1, '4332323232323121212110101010101', 0, 60, 647),
        (-1, '43333332323121222121111111111', 0, 248, 687),
        (-1, '3233333232313221213111211110101111001', 61, 245, 0),
    ),
    'F': (
        (1, '21221121111010001', 0, 61, 651),
        (1, '3221212110101000101', 0, 82, 221),
        (-1, '2221212211111101101', 0, 175, 229),
        (1, '222121222121211010101', 0, 225, 392),
        (1, '3222322121202111101', 0, 69, 369),
        (1, '32223231212121111010101', 0, 12, 965),
        (-1, '3222323222212121101100101', 0, 41, 479),
        (1, '33323232223121111010101', 9, 36, 0),
        (-1, '33333232222131112111011001', 0, 87, 822),
        (-1, '3333323222212221212111111', 0, 76, 50),
        (1, '323322312331312221211121111010101', 0, 114, 184),
        (1, '3223332222222211222112211111111111', 0, 48, 0),
    ),
    'G': (
        (1, '32212121101', 0, 0, 702),
        (-1, '22222121111010001', 0, 36, 671),
        (1, '2222212120202010101', 0, 80, 756),
        (-1, '222121222121210110101', 0, 167, 611),
        (1, '3222212221212111101', 0, 14, 1075),
        (1, '2222323121212111201110101', 0, 218, 744),
        (1, '4332323221212111101', 0, 100, 469),
        (-1, '3332322221212111212111101', 0, 254, 634),
        (-1, '3232223222212221211110111010001', 6, 140, 0),
        (-1, '3332322322312211212111101000001', 7, 67, 0),
        (1, '33323242323221222121111010101', 0, 88, 777),
        (1, '333232222222222222212111111111111', 0, 210, 120),
        (1, '333332323232223222211111111010101', 39, 182, 0),
    ),
    'X': (
        (1, '32212121101', 0, 0, 702),
        (-1, '22222121111010001', 0, 36, 671),
        (1, '2222212120202010101', 0, 80, 756),
        (-1, '222121222121210110101', 0, 167, 611),
        (1, '3222212221212111101', 0, 14, 1075),
        (1, '2222323121212111201110101', 0, 218, 744),
        (1, '4332323221212111101', 0, 100, 469),
        (-1, '3332322221212111212111101', 0, 254, 634),
        (-1, '333222222221212121212111101', 0, 67, 425),
        (-1, '3322223232212122212111211010101', 0, 83, 222),
        (1, '3233323222322122212111201111101', 0, 103, 394),
        (1, '33323232322221222121212121111010101', 0, 0, 443),
        (1, '41233332223232212231112121101011100010001', 0, 70, 213),
        (1, '3333323232223222212122212111211010101', 0, 101, 15),
        (-1, '33333232223222212221212121212121111110101', 18, 215, 0),
    ),
    'M': (
        (1, '21221121111010001', 0, 53, 349),
        (1, '3221212110101000101', 0, 29, 490),
        (-1, '3221212211201100101', 0, 181, 617),
        (-1, '33323222111011', 0, 59, 946),
        (-1, '42233222212110011', 0, 239, 421),
        (1, '3233322221212111101', 0, 108, 403),
        (1, '33323141212121112020101', 0, 209, 456),
        (1, '323332322131211120201010001', 58, 172, 0),
        (-1, '333222222221212121212111101', 0, 132, 428),
        (-1, '33322222222221212121212111101', 0, 182, 308),
        (-1, '323322312321322221211121111010101', 0, 191, 80),
        (1, '3332323232232222212111111111101', 0, 12, 406),
        (1, '334332322232222222211111111111101', 0, 207, 135),
        (1, '4233323322323221222111212111101110001', 44, 90, 0),
        (1, '33333232323232222121212121111111111011001', 27, 32, 0),
        (-1, '4333333333323222222122211111101111', 35, 43, 0),
        (-1, '42233332433233222231223111111011111010001', 22, 43, 0),
    ),
    'S': (
        (1, '323221101', 0, 181, 38),
        (1, '3222212111101', 0, 205, 196),
        (-1, '4232312110101', 0, 19, 229),
        (1, '222121312121111110101', 0, 16, 551),
        (1, '3232323121211010101', 0, 147, 726),
        (1, '32222222222121111010011', 0, 37, 455),
        (1, '32223332213121112010011', 0, 220, 518),
        (-1, '3332323231212121201110101', 0, 131, 589),
        (-1, '3333322222212211212111111', 0, 219, 369),
        (-1, '3332322222222222212111111110101', 0, 74, 440),
        (-1, '43333332222121122121121111111', 0, 62, 384),
        (-1, '43333332223121222121222111111', 0, 32, 332),
        (-1, '3233433232322222312121211111101010001', 22, 179, 0),
        (1, '3333323232323222313121202111202110101', 0, 81, 75),
        (1, '3433323232323222222121211111112111101', 8, 20, 0),
        (-1, '3343423322323222222221211111211111101', 8, 19, 0),
        (1, '34333232323232223222212121112121111011', 0, 5, 0),
    ),
}


def _term(width, run, u=0, v=0, mirror=0):
    """Center a difference product or two translates of it, mirror ticks apart."""
    pitches = [j for j, n in enumerate(run, 1) for _ in range(int(n))]
    pitches.extend(k for k in (u, v) if k)
    p = (1,)
    for j in pitches:
        pad = (0,)*j
        p = tuple(a-b for a, b in zip(pad+p, p+pad))
    if mirror:
        pad = (0,)*mirror
        p = tuple(a+b for a, b in zip(pad+p, p+pad))
    gap = width-len(p)
    if gap < 0 or gap % 2:
        raise ArithmeticError("bad profile extent")
    pad = (0,)*(gap//2)
    return pad+p+pad


def _profile(width, tag):
    p = [0]*width
    for sign, *spec in _STEPS[tag]:
        for j, value in enumerate(_term(width, *spec)):
            p[j] += sign*value
    return tuple(p)


def _copies(width, margin, *fields):
    half = width//2
    counts = [max(1, (max(abs(p[i]) for p in fields)+margin+127)//128)
              for i in range(half)]
    extra = 1024-sum(counts)
    if not 0 <= extra <= half:
        raise ArithmeticError("row budget")
    if margin:
        for i in range(half-extra, half):
            counts[i] += 1
    else:
        for _ in range(extra):
            i = min(range(half), key=lambda j: 128*counts[j]-abs(fields[0][j]))
            counts[i] += 1
    return counts+counts[::-1]


def _carry():
    w = 1572
    h = _term(w, _CARRY_H)
    fields = [_profile(w, key) for key in "ABC"]
    for n, a, b, c, t in zip(_copies(w, 0, h), *fields, h):
        yield n, (a, b-a, c, b+c), (a+t, b-a, c, b+c)


def _pivot():
    w = 1426
    h, d = _term(w, _PIVOT_H), _term(w, _PIVOT_D)
    fields = [_profile(w, key) for key in "FGX"]
    for n, f, g, x, t, z in zip(_copies(w, 34, h, d), *fields, h, d):
        yield n, (2*f, f+t, g-z, x), (2*f, f+t, g+z, x)


def _hinge():
    w = 1162
    d = _term(w, _HINGE_D)
    m, s = _profile(w, "M"), _profile(w, "S")
    for n, a, b, t in zip(_copies(w, 60, d), m, s, d):
        yield n, (a-t, a-t, a-t, b), (a+t, a+t, a+t, b)


@lru_cache(None)
def _groups(family):
    return tuple({"carry": _carry, "pivot": _pivot, "hinge": _hinge}[family]())


def _keys(rng, family, groups):
    if family == "carry":
        # Use one x+y per residue of 11x-2y modulo thirteen.
        diagonal = [rng.choice([k for k in range(-60, 61) if (j+2*k) % 13 == 0])
                    for j in range(13)]
        x0, y0 = rng.randint(-48, 48), rng.randint(-14, 14)
    elif family == "hinge":
        # Use one y per residue of 9x-2y modulo nine.
        height = [rng.choice([k for k in range(-121, 122) if (j+2*k) % 9 == 0])
                  for j in range(9)]
        x0, y0 = rng.randint(-31, 31), rng.randint(-7, 7)
    for t, (n, _, _) in enumerate(groups, -(len(groups)//2)):
        if family == "carry":
            s = diagonal[t % 13]
            x = (t+2*s)//13
            yield ((x+x0, s-x+y0),)*n
        elif family == "hinge":
            y = height[t % 9]
            yield (((t+2*y)//9+x0, y+y0),)*n
        else:
            # A distinct site for every row on -7x+9y=t.
            line = [(x, (t+7*x)//9) for x in range(-128, 129)
                    if (t+7*x) % 9 == 0 and abs(t+7*x) <= 9*128]
            yield tuple(rng.sample(line, n))


def _split(rng, count, total):
    if abs(total) > 128*count:
        raise ArithmeticError("row capacity")
    values = []
    for remaining in range(count-1, 0, -1):
        room = 128*remaining
        part = rng.randint(max(-128, total-room), min(128, total+room))
        values.append(part)
        total -= part
    return tuple(values)+(total,)


_FAMILIES = (("carry", (11, -2)), ("pivot", (-7, 9)), ("hinge", (9, -2)))
_TARGETS = {f"c{2*j+i:02d}_{tag}": ((a, b), (-a, -b))
            for j, (tag, (a, b)) in enumerate(_FAMILIES) for i in (0, 1)}


def targets(name: str) -> tuple[tuple[int, int], ...]:
    """Return the preselected queries. Test all 544 legal queries per stream."""
    return _TARGETS[name]


def generate(seed: bytes):
    """Yield six (name, family, rows) triples, adjacent in pairs."""
    for j, (family, _) in enumerate(_FAMILIES):
        rng = Random(b"carry-challenge-v1/"+family.encode("ascii")+b"/"+seed)
        groups = _groups(family)
        lanes = [(i, rng.choice((-1, 1))) for i in rng.sample(range(4), 4)]
        pairs = []
        for keys, (count, left, right) in zip(_keys(rng, family, groups), groups):
            u, v = [], []
            for i, sign in lanes:
                u.append(_split(rng, count, sign*left[i]))
                v.append(u[-1] if left[i] == right[i] else _split(rng, count, sign*right[i]))
            for key, x, y in zip(keys, zip(*u), zip(*v)):
                pairs.append((key+x, key+y))
        if len(pairs) != 2048:
            raise ArithmeticError("incorrect stream length")
        rng.shuffle(pairs)
        side = rng.randrange(2)
        for i in (0, 1):
            rows = tuple(pair[i ^ side] for pair in pairs)
            yield f"c{2*j+i:02d}_{family}", family, rows
