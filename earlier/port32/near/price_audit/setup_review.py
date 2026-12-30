"""Unmetered seal estimates reconstructed independently, plus an executed-branch sensitivity."""

from collections import Counter
import json
from records import FOCUS, QUERIES, check, fee, read_trial
from physical import floor_weight


def predicted(groups, a, n, width, method, high_products):
    """Published estimate by operation, reconstructed from geometry."""
    k = len(groups)
    counts = Counter(Add=10240, Compare=4*k)
    if method == 'Swift':
        return counts
    touches = 32*k if a else 0
    fields = 4 if method == 'Shelf32' else a
    counts.update(Add=5*touches, Mult=6*touches, rom=2*touches, Compare=131,
                  abs=128, max=96, LShift=96+32*fields, FloorDiv=32*fields)
    if method == 'Port32':
        lanes = (32-n)*a
        counts.update(FloorDiv=1, min=2, Sub=4+lanes, Mult=4+lanes, Add=2,
                      abs=lanes, max=lanes, bit_length=lanes, RShift=lanes,
                      Compare=2*lanes, LShift=lanes, BitAnd=lanes)
    if n and width >= 14:
        counts.update(rom=1, Mult=high_products+5*k*n, RShift=high_products,
                      Sub=k*n, abs=k*n+n, Add=5*k*n, wide=2*high_products+n*fields)
    return counts


def high_moments(groups, q):
    order = sorted(groups, key=lambda k:k*q)
    inc = floor_weight(1) >> 160
    step = 1 << 480
    for _ in range(abs(q)):
        step = (step * inc) >> 480
    prev = order[0]
    power = 1 << 480
    moments = [0]*5
    for key in order:
        for _ in range(abs(key-prev)):
            power = (power * step) >> 480
        for i, amt in enumerate(groups[key]):
            check(amt.bit_length() + power.bit_length() <= 511, 'group product width')
            moments[i] += power*amt
        prev = key
    return moments


def analyze(groups, method):
    k = len(groups)
    active, tests = [], 0
    for i in range(1, 5):
        for vals in groups.values():
            tests += 1
            if vals[i]:
                active.append(i)
                break
    a = len(active)
    counters = Counter(Add=10240, Compare=tests)
    details = Counter(mask_visits=tests, unvisited_mask_cells=4*k-tests)
    if method == 'Swift':
        return counters, details, a, 0, 0, 0
    low, marks = {}, []
    for q in QUERIES:
        counters.update(Compare=2, abs=4, max=3, LShift=1)
        sums = [0]*5
        if active:
            counters.update(Mult=6*k, rom=2*k, Add=5*k)
            for key, vals in groups.items():
                wt = floor_weight(key*q) >> 390
                for j, v in enumerate(vals):
                    sums[j] += wt*v
        else:
            sums[0] = 1
        low[q] = sums
        peak = max(map(abs, sums[1:]))
        if sums[0] <= peak << 128:
            counters.update(Compare=1, LShift=2)
            if (peak << 126) < sums[0] << 4:
                marks.append(q)
        else:
            details['tiny_tests_skipped'] += 1
    n = len(marks)
    if method == 'Port32':
        stride = (18*a + 7)//8
        width = min(42, (505-(32-n)*stride)//(a*n)) if n else 0
        counters.update(Mult=1, Add=1, FloorDiv=1)
        if n:
            counters.update(min=1, Sub=2, Mult=2, FloorDiv=1)
        counters.update(min=1, Sub=1, Mult=1, Compare=2+n)
        frac = min(330, 8*width-(6 if width >= 14 else 5))
        for q, sums in low.items():
            if q in marks:
                continue
            for i in active:
                v = abs(sums[i]) << 129
                y, rem = divmod(v, sums[0])
                h = max(0, y.bit_length()-10)
                counters.update(abs=1, LShift=2, FloorDiv=1, max=1, bit_length=1, Sub=1,
                                RShift=1, Compare=2, Mult=1)
                if rem or ((y >> h) << h) != y:
                    counters['BitAnd'] += 1
                else:
                    details['sticky_skipped'] += 1
        counters.update(Add=n*a, LShift=n*a, FloorDiv=n*a)
        columns = active
    else:
        width, frac = 42, 330
        columns = (1, 2, 3, 4)
        counters.update(LShift=128, FloorDiv=128)
    products = 0
    if n and width >= 14:
        products = n*(max(groups)-min(groups)) + sum(map(abs, marks))
        counters.update(rom=1, Mult=products+5*k*n, RShift=products, Sub=k*n, abs=k*n+n,
                        Compare=n, Add=5*k*n, wide=2*products)
        for q in marks:
            sums = high_moments(groups, q)
            for i in columns:
                num = sums[i] << (frac+126)
                check(num.bit_length() <= 966 and sums[0].bit_length() <= 503, 'division width')
                if num.bit_length() > 511:
                    counters['wide'] += 1
                else:
                    details['narrow_high_divisions'] += 1
    return counters, details, a, n, width, products


def report():
    summary = {m:Counter() for m in FOCUS}
    differences = {m:[] for m in FOCUS}
    for stream in read_trial():
        for m in FOCUS:
            stat = summary[m]
            fields = stream.builds[m]['geometry']
            dynamic, facts, a, n, width, products = analyze(stream.groups, m)
            estimate = predicted(stream.groups, a, n, width, m, products)
            check(estimate == Counter(fields['units']), ('setup formula', m, stream.info['name']))
            check((a, n, width) == (fields['active'], fields.get('marks', 0),
                                    fields.get('width', 0)), 'build geometry')
            rom = 0 if m == 'Swift' else 34*32*len(stream.groups)*int(a>0) + 61*int(products>0)
            packet = 512 if m == 'Port32' else (
                5632 if m == 'Shelf32' else 512*((14*len(stream.groups)+514)//512))
            check((rom, packet, 20480) == (fields['rom_bytes'], fields['bytes_used'],
                                           fields['raw_bytes']), (m, 'traffic'))
            diff = fee(estimate)-fee(dynamic)
            differences[m].append(diff)
            stat.update(estimated=fee(estimate), counted_variant=fee(dynamic), streams=1,
                        rom_bytes=rom, payload_reservation_used=packet, difference=diff)
            stat.update(facts)
    for m, d in differences.items():
        summary[m].update(min_difference=min(d), max_difference=max(d),
                          estimate_above_variant=sum(v>0 for v in d),
                          estimate_below_variant=sum(v<0 for v in d))
    return summary


if __name__ == '__main__':
    print(json.dumps(report(), sort_keys=True, indent=2))
