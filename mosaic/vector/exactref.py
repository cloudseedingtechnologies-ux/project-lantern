"""Independent replay of the frozen Lantern card experiment, CPython 3.11+.

Run: python3 -IBS exactref.py PATH_TO_ORIGINAL_CHECK_PY FRESH_OUTPUT_DIR

Captures test()'s actual argument objects and original decision at each call
to endpoints(). The original source and RNG draw order stay unchanged.
The independent check does not call any arithmetic from the frozen program.
See records() for the exact key convention. Outputs contain no raw inputs.
"""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

SOURCE = 'c4f2599cb3b26ab85c10934b12a55f882adc069a663534e6b709d13234407bb9'
RECEIPT = 'f2ff0acc90f325b95514e75d437576a5bebeb07a73ee0745f6c67e0378c99378'
FIELDS = 'k sha256 d n baseline safe min_time min_slack time_mask slack_mask'.split()


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def gray(C, pages):
    """Independent exact corner oracle for integer fixtures.

    Returns two separate minima over all corners with witnessing masks.
    Bit j selects the upper endpoint of page j. For ties keep the smallest
    unsigned mask. A negative scalar component always fails, even if its
    square dominates the vector norm squared.
    """
    y, scalar = C
    y = list(y)
    increments = [([w * x for x in g], w * t) for (g, t), w in pages]
    require(all(len(v) == len(y) for v, _ in increments), 'dimension')
    tm = (scalar, 0)
    sm = (scalar * scalar - sum(a * a for a in y), 0)
    mask = 0
    for step in range(1, 1 << len(increments)):
        bit = step & -step
        mask ^= bit
        v, tau = increments[bit.bit_length() - 1]
        sign = 1 if mask & bit else -1
        scalar += sign * tau
        for i in range(len(v)):
            y[i] += sign * v[i]
        tm = min(tm, (scalar, mask))
        sm = min(sm, (scalar * scalar - sum(a * a for a in y), mask))
    require(tm[0] == C[1] + sum(min(0, b) for _, b in increments), 'time minimum')
    return int(tm[0] >= 0 and sm[0] >= 0), tm[0], sm[0], tm[1], sm[1]


def records(source):
    """Keys use zero-based ordinal within cohort and SHA256 of compact
    JSON [C,pages] including all unscaled values, zero widths and page order.
    A payload digest alone cannot distinguish duplicate occurrences.
    """
    source = Path(source)
    require(sha256(source.read_bytes()).hexdigest() == SOURCE, 'original check.py digest')
    test = runpy.run_path(str(source))['test']
    env = test.__globals__
    old_endpoints, old_scalar = env['endpoints'], env['scalar_support']
    out = {'single': [], 'multi': [], 'scalar': []}
    pending = []

    def on_scalar(C, pages):
        verdict = old_scalar(C, pages)
        pending.append((C, pages, verdict))
        return verdict

    def on_endpoints(C, pages):
        caller = sys._getframe(1)
        observed = old_endpoints(C, pages)
        if caller.f_code is not test.__code__:  # the separate example() checks
            return observed
        loc = caller.f_locals
        if pending:
            cohort = 'scalar'
            cc, pp, baseline = pending.pop()
            require(cc is C and pp is pages, 'scalar binding')
            k = loc['_']
        elif len(pages) == 1:
            cohort = 'single'
            baseline = loc['p'] <= 2**20
            k = loc['k']
        else:
            cohort = 'multi'
            baseline = loc['ok']
            k = loc['k']
        require(k == len(out[cohort]), (cohort, k, 'ordinal'))
        ident = sha256(json.dumps([C, pages], separators=(',', ':')).encode()).hexdigest()
        result = gray(C, pages)
        require(result[0] == observed, (cohort, k, ident, 'referee disagreement'))
        require(not baseline or result[0], (cohort, k, ident, 'baseline failed'))
        out[cohort].append((k, ident, len(C[0]), len(pages), int(baseline), *result))
        return observed

    env.update(endpoints=on_endpoints, scalar_support=on_scalar)
    try:
        original = test()
    finally:
        env.update(endpoints=old_endpoints, scalar_support=old_scalar)
    require(not pending, 'unconsumed scalar verdict')
    report = (json.dumps(original, indent=2) + '\n').encode()
    require(sha256(report).hexdigest() == RECEIPT, 'original check.json did not reproduce')
    require([len(out[x]) for x in ('single', 'multi', 'scalar')] == [12000, 12000, 5000], 'counts')
    return out


def summarize(rows):
    keys = [x[1] for x in rows]
    rescued = [x for x in rows if x[5] and not x[4]]
    return dict(
        calls=len(rows), distinct_input_digests=len(set(keys)),
        ordered_inputs_sha256=sha256(b''.join(bytes.fromhex(k) for k in keys)).hexdigest(),
        complete_corner_count=sum(1 << r[3] for r in rows),
        prior_pass=sum(r[4] for r in rows), safe=sum(r[5] for r in rows),
        safe_held=len(rescued), held_unsafe=sum(1-r[5] for r in rows),
        safe_held_by_dimension=dict(sorted(Counter(r[2] for r in rescued).items())),
        safe_held_by_pages=dict(sorted(Counter(r[3] for r in rescued).items())),
        safe_touch=sum(r[5] and r[7] == 0 for r in rows),
        safe_held_touch=sum(r[7] == 0 for r in rescued),
        negative_time_nonnegative_slack=sum(r[6] < 0 <= r[7] for r in rows),
        oracle_disagreements=0)


def main(source, directory):
    cohorts = records(source)
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=False)
    meta = dict(original_check_py=SOURCE, reproduced_check_json=RECEIPT)
    for name, rows in cohorts.items():
        path = out / (name + '.csv')
        with path.open('x', encoding='ascii', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(FIELDS)
            writer.writerows(rows)
        meta[name] = summarize(rows)
        meta[name]['csv_sha256'] = sha256(path.read_bytes()).hexdigest()
    body = json.dumps(meta, indent=2) + '\n'
    (out/'summary.json').write_bytes(body.encode())
    print(body, end='')


if __name__ == '__main__':
    main(*sys.argv[1:])
