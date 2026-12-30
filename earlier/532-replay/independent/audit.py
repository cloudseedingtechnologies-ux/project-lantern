"""Integer-only reconstruction of the ordered Lantern grid.

Run python3 -IBS audit.py to print the held cases as a CSV on stdout and
diagnostics on stderr. Only the Python standard library is needed.
No import of the previous checker or of the proposed repair.
"""
import csv
from collections import Counter
from itertools import product
import json
import sys

PARAMS = tuple(product((-64,-32,-16,-8,0,8,16,32,64), (0,4,12), (0,1,2)))


def signed_support(page, sign):
    k, j, l = page
    slope = sign*k+j-10
    return max(l*slope, 2*slope)  # support scaled by 2


def residual(page):
    # For one axis, the least symmetric remainder on either side of an
    # anchor has midpoint (p+ - p-)/2 and penalty (p+ + p-)/2 where p+
    # and p- are the true supports in the two signed directions.
    # This equals q*k and the penalty in the optimized q bound.
    p, n = signed_support(page, 1), signed_support(page, -1)
    return p-n, p+n  # both scaled by 4


def optimized(A, first, second, orth):
    x, s = residual(first)
    y, t = residual(second)
    room = 40*A - s - t
    u = x - 4*A
    return room >= 0 and u*u + y*y + (0 if orth else 2*u*y) <= room*room


def corners(A, first, second, orth):
    # On the original 64-vector, the active residual has all entries -A.
    # Removing 99/128 from 99y-100z after clearing the denominator,
    # doubling to use integer masses, 32 coordinates have each sign.
    k, j, l = first
    h, r, b = second
    for m, n in product(sorted({l,2}), sorted({b,2})):
        plus = -2*A + m*k + n*h
        other = plus-2*n*h if orth else plus
        radius = 10*(2*A+m+n)-m*j-n*r
        gap = 64*radius*radius - 32*(plus*plus+other*other)
        if radius < 0:
            yield -1
        else:
            yield gap


def main():
    rows = []
    counts = {}
    hist = {key:Counter() for key in ('active_mass', 'both_lower_twice',
                                     'variable_mass_count', 'swing_count',
                                     'nonzero_k_count', 'tightest_corner')}
    for orth in (False, True):
        stats = Counter(total=0, optimized=0, safe=0, false_pass=0, held=0)
        for A, first, second in product((1,2,4,8,16), PARAMS, PARAMS):
            opt = optimized(A, first, second, orth)
            margin = min(corners(A, first, second, orth))
            safe = margin >= 0
            stats.update(total=1, optimized=opt, safe=safe,
                         false_pass=opt and not safe, held=safe and not opt)
            if safe and not opt:
                if not orth:
                    raise RuntimeError('unexpected collinear miss')
                rows.append((A,*first,*second))
                hist['active_mass'][str(A)] += 1
                hist['both_lower_twice'][f'{first[2]},{second[2]}'] += 1
                hist['variable_mass_count'][str(sum(l<2 for k,j,l in (first,second)))] += 1
                hist['swing_count'][str(sum(l<2 and abs(k)>abs(j-10) for k,j,l in (first,second)))] += 1
                hist['nonzero_k_count'][str(sum(k!=0 for k,j,l in (first,second)))] += 1
                hist['tightest_corner']['equality' if margin == 0 else 'strict'] += 1
        counts['orthogonal' if orth else 'collinear'] = dict(stats)
    print(json.dumps(dict(counts=counts,held_structure=hist), indent=2, sort_keys=True), file=sys.stderr)
    if counts != {
        'collinear':dict(total=32805, optimized=20518, safe=20518, false_pass=0,held=0),
        'orthogonal':dict(total=32805, optimized=19514, safe=20046, false_pass=0,held=532)
    } or len(set(rows)) != len(rows):
        raise RuntimeError('grid regression')
    out = csv.writer(sys.stdout, lineterminator='\n')
    out.writerow(('A','k1','j1','twice_L1','k2','j2','twice_L2'))
    out.writerows(sorted(rows))


if __name__ == '__main__':
    main()
