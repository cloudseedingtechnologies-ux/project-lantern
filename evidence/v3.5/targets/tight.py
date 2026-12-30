"""Finite envelope for all dispatch indices, with extremal witnesses."""
from runpy import run_path
from pathlib import Path

predict = run_path(str(Path(__file__).resolve().with_name('clock.py')))['predict']


def bounds(opening):
    # B[i] bounds the ready age conditional on a blocked dispatch at i.
    # An impossible index may receive a vacuous bound. See CLOCK.md.
    B = [max(0,opening-1)]
    for i in range(1,3072):
        B.append(62 if i < 32 else max(63, B[i-32]+1))
    occupancy = max([32]+[min(3072-i,1+b//2) for i,b in enumerate(B)])
    latency = max([128+66]+[b+2+2*min(32,3072-i) for i,b in enumerate(B)])
    return max(128,max(B)), occupancy, latency


for opening in (0,139):
    limit = bounds(opening)
    _, result = predict(range(0,6144,2),opening)
    attained = result[2], result[3], result[5]
    if limit != attained:
        raise ValueError((opening, limit, attained))
    print('open',opening,'tight ready age, waiting, latency',*limit)
