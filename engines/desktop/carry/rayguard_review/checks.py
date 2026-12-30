"""Synthetic RayGuard controls, isolated from any fallback call policy."""
from math import comb
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent
V = run_path(str(HERE / 'verify.py'))
C = run_path(str(HERE.parent / 'prism_review/checks.py'))
P, need, check = V['P'], V['need'], V['check']
D, K = (1, 2, 2, 4), (1, 3, 3, 5)
UNIT = 1 << 326


def item(mu):
    tail = [(UNIT << 133,)*2] + [(128*(x-2), 128*(x+2)) for x in mu]
    return None, tail, 0


def arithmetic(multiplier, direction, nearest, excluded, weights):
    # Split the finite difference into legal ticks without changing its sum.
    rows = []
    cap = 128 // max(map(abs, direction))
    for x in range(14):
        z = multiplier * (-1)**(13-x) * comb(13, x)
        while z:
            v = max(-cap, min(cap, z))
            rows.append((x, 0, *(v*t for t in direction)))
            z -= v
    need(len(rows) <= 2048, 'row budget')
    rows.extend([(0,0,0,0,0,0)] * (2048-len(rows)))
    need(V['_direction'](rows) == direction, 'group direction')
    q = (1,0)
    truth = P['T']['reference'](rows, q)
    words = tuple(abs(x) + (32768 if x < 0 else 0) for x in nearest)
    need(truth.closest == words, 'nearest words')
    need(truth.feasibility == ('IMPOSSIBLE' if excluded else 'POSSIBLE'), 'feasibility')
    mass = sum(weights[x] for x, *_ in rows)
    mu = [(sum(r[j]*weights[r[0]] for r in rows) << 452) // mass for j in range(2, 6)]
    boxes = item(mu)
    P['H']['_physical'](truth, boxes[1])
    need(check(boxes, direction) is excluded, 'exclusion control')
    if direction == K:
        # An unverified stale d would falsely exclude this deliverable stream.
        need(check(boxes, D) and truth.check(words)[0] == 'PASS', 'stale direction counterexample')
    return dict(multiplier=multiplier, direction=direction, nearest=nearest, truth=truth.feasibility,
                excluded=excluded)


def packets(rom, axis, weights):
    altered = 0
    for case, mode, n in C['CASES'][:2]:
        rows, quartz, packet = C['fixture'](case, mode, n, axis, weights)
        data = bytearray(packet)
        if n:
            # Neither individual row is on the line. Their contributions cancel at the shared key.
            need(rows[-2:] == ((0,0,0,0,0,0),)*2, 'fixture pad')
            rows = rows[:-2] + ((0,0,0,1,1,0), (0,0,0,-1,-1,0))
            for k in range(510, 6144, 512):
                data[k:k+2] = bytes([241,0])
        need(V['_direction'](rows) == (1,-1,0,0), 'group-only collinearity')
        verify = lambda p: V['layout'](rows, quartz, p, rom)
        boxes, direction = verify(data)
        need(len(boxes) == 544 and direction == ((1,-1,0,0) if n else None), 'page code')
        for at in range(510, 6144, 512):
            for pos in (at, at+1):
                altered += C['C']['reject'](bytes(data), pos, verify)
        if n:
            for pos in (0, 506, 6144):
                altered += C['C']['reject'](bytes(data), pos, verify)
            try:
                verify(packet)  # all copies replaced by the same incorrect zero
            except ValueError:
                altered += 1
            else:
                raise AssertionError('missing direction accepted')
    return altered


def main():
    rom, axis, weights = C['C']['tables']()
    controls = [arithmetic(*args, weights) for args in (
        (1, D, (0,1,1,1), True), (5, D, K, True), (-5, D, tuple(-x for x in K), True),
        (4, D, D, False), (4, K, K, False))]
    direction = V['_direction']
    need(direction([(0,0,0,-14,2,0), (1,1,0,7,-1,0)]) == (0,7,-1,0), 'orientation')
    for rows in ([(0,0,1,-8,0,0)], [(1,1,1,0,0,0), (1,2,0,1,0,0)],
                 [(1,2,1,1,0,0), (1,2,-1,-1,0,0)]):
        need(direction(rows) is None, 'no code')
    mu = [UNIT*x for x in K]
    need(not check(item(mu), None) and not check((None,None,0), D), 'absent metadata')
    need(not check(item([0]*4), D), 'zero nearest')
    mu[0] += UNIT//2-2
    need(check(item(mu), D), 'closed cell endpoint')
    mu[0] += 1
    need(not check(item(mu), D), 'crossed cell')
    return dict(arithmetic=controls, stale_direction_false_exclusion=True,
                mutations_rejected=packets(rom, axis, weights))


if __name__ == '__main__':
    print(json.dumps(main(), indent=2, sort_keys=True))
