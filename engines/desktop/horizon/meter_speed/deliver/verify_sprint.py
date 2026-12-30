"""Targeted full-object and budget checks against the ordered scalar programs."""
from collections import Counter
from hashlib import sha256
from math import comb
from pathlib import Path
import json
import lzma
import os
import platform
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_inputs import HERE, digest, inputs, need, rows, sources

PINS = sources()
import sprint as s
from sprint import S, ck, sc, base

counts = Counter()
evidence = sha256()


def same(label, x, y):
    # Equality catches tuple/list swaps. Canonical JSON also distinguishes
    # True from 1, False from 0 and missing zero counters.
    need(x == y, ('mismatch', label))
    if label not in ('build', 'evidence', 'seal', 'received'):
        def canonical(o):
            return json.dumps(o, separators=(',', ':'), sort_keys=True, allow_nan=False).encode()
        text = canonical(x)
        need(text == canonical(y), ('types', label))
        evidence.update(sha256(text).digest())
    counts[label] += 1


def measured(fn, meter, *args):
    try:
        value = fn(meter, *args)
    except S.Stop:
        value = 'spent'
    return value, meter.credits, meter.denied, meter.width, meter.mul_width, dict(meter.units)


def compare_meters(label, optimized, scalar, args, caps):
    for cap in sorted(set(caps)):
        same(label, measured(optimized, s.Meter(cap), *args), measured(scalar, S.Meter(cap), *args))


def proofs():
    # Identity, low degree, one-sided Abel, sign change, opposite sign and
    # width termination. These are kernel controls, separate from physical wires.
    series = [(1,-1), (1,-2,1), (1,-4,5,-2), (100,-301,302,-101), (-100,301,-302,101)]
    cases = [([(0, 0, 1), (0, 1, -1)], 1, 0)]
    cases += [([(i, 0, z) for i, z in enumerate(q)], 1, 0) for q in series]
    cases.append(([(-128 + 32*i, 0, (-1)**i * comb(8, i) * (1 << 19)) for i in range(9)], 16, 0))
    for args in cases:
        full, fee, *_ = measured(S.polynomial, S.Meter(1400000), *args)
        counts['reason_' + full[1]] += 1
        candidates = [0, 1, 7*len(args[0]), 7*len(args[0])+4, fee//2, fee-1, fee, fee+1, 1400000]
        if fee < 200:
            candidates.extend(range(fee))
        compare_meters('polynomial', s.polynomial, S.polynomial, args, candidates)
    for length, bits in ((6, 256), (1024, 256), (2048, 128), (4097, 64)):
        for sign in (1, -1):
            a = [sign*((1 << bits)-1)] * length
            args = a, length, 16
            caps = [0, 29, 12*(length-1)+10, 1400000] if length == 6 else [1400000]
            compare_meters('interval', s.side, S.side, args, caps)


def dense():
    # A denied multiply must still contribute to Facet's maximum input width.
    cases = [('Mult', (1 << 510, 3)), ('Add', (1 << 511, -3)), ('BitAnd', (-5, 3)),
             ('USub', (-(1 << 511),)), ('FloorDiv', (17, 3)), ('Is', (None, None)),
             ('max', (1, 12, -15, 4)), ('GtE', (-(1 << 512), 5)), ('Lt', (-8, 2))]
    for key, args in cases:
        for cap in range(10):
            def test(cls):
                m = cls(cap, b'')
                try:
                    answer = m.op(key, *args)
                except base.facet.M.Halt:
                    answer = 'spent'
                return answer, m.cost, m.denied, m.maxwidth, m.maxmul, m.t
            same('dense_meter', test(s.DenseMeter), test(base.facet.Meter))


def folding():
    # Extreme both-sign projections, final partial ROM blocks, repeated
    # residues, sparse classes, delayed activation, and exact zero lanes.
    keys = [-2048, 2048, 0, 1, -1, 63, 64, -64, 255, 256, -256, 511, 512, -512, 127, -127]
    bins = [(x, [128, (-1)**i * 16384, 0 if i < 6 else -128, 0, int(i == 9)])
            for i, x in enumerate(keys)]
    active = [0, 1, 2, 4]
    for reader, shift in ((s.shore, 8), (s.ripple, 6)):
        for f in (105, 348, 816):
            def stage(m, quick):
                if f == 105 or (f == 348 and shift == 6):
                    bank = S.spectrum.Reader(S.spectrum.public(), m)
                    bank.axis(-16)
                    bank.axis(-16)
                else:
                    bank = reader.beam.Factors(reader.beam.public(), m)
                if f == 105:
                    fn = s.light if quick else sc.sums
                    result = fn(m.op, bins, bank, f, [0, 0, 2, 1])
                elif f == 348:
                    args = m.op, bins, bank, active, 4
                    result = s.medium(reader, shift, *args) if quick else reader.medium(*args)
                else:
                    args = m.op, bins, bank, active
                    result = s.grouped(shift, *args) if quick else reader.beam.grouped(*args)
                return result, bank.count, bank.size
            same('fold_' + str(f), measured(stage, s.Meter(ck.CAP), True),
                 measured(stage, S.Meter(ck.CAP), False))


def sign_cutoffs(seal, fee):
    sites = tuple(ck.decode(seal.packet))

    def sign(meter, fn):
        terms, notes = [], []
        def partial(m):
            try:
                fn(m, sites, seal.fixed, terms, notes)
                status = 'ready'
            except S.Stop:
                status = 'spent'
            return status, terms, notes
        return measured(partial, meter)

    for cap in sorted({0, 1, seal.n, seal.n+3, 6*seal.n, 6*seal.n+1, fee//2, max(0, fee-1), fee}):
        same('issue_caps', sign(s.Meter(cap), s.issue), sign(S.Meter(cap), S.issue))


def wires():
    for panel, choices in (('main', (0, 10, 18, 23)), ('controls', (0, 11))):
        fr, _, qr, rr = inputs(panel)
        streams = rows(fr)
        with lzma.open(fr/'wires.xz') as data, lzma.open(qr/'calls.jsonl.xz', 'rt') as left, \
                lzma.open(rr/'calls.jsonl.xz', 'rt') as right:
            for i, meta in enumerate(streams):
                raw = data.read(20480)
                h = meta['planner']['horizon']
                cases = [(json.loads(next(left)), json.loads(next(right))) for _ in range(h)]
                if i not in choices:
                    continue
                need(sha256(raw).hexdigest() == meta['raw'], 'wire')
                sites, light, cost = s.screening(raw)
                same('screen', (sites, light, cost), ck.screening(raw))
                if len(sites) <= ck.MAX:
                    seal = s.finish(raw, sites, light, cost)
                    same('seal', seal, ck.finish(raw, sites, light, cost))
                    ev = s.prepare(seal)
                    same('evidence', ev, S.prepare(seal))
                    if panel == 'main' and i in (0, 10):
                        sign_cutoffs(seal, ev[0].fee)
                for j, (quick, scalar) in enumerate(((s.Shore, s.shore), (s.Ripple, s.ripple))):
                    plan, ref = quick.make(raw, h), scalar.make(raw, h)
                    same('build', plan, ref)
                    counts['route_' + ref.route] += 1
                    if i == 0:
                        pin = scalar.receipt(ref)
                        same('received', quick.receive(raw, h, ref.state.packet, pin), ref)
                    for k in sorted({0, h//2, h-1}):
                        rec = cases[k][j]
                        need(rec['id'] == meta['id'] and rec['i'] == k+1, 'address')
                        q = rec['q']
                        z = scalar.ask(ref, *q)
                        same('ask', quick.ask(plan, *q), z)
                        same('rapid', quick.ask(plan, *q, rapid=True), z)
                        same('response', quick.response(plan, *q), scalar.response(ref, *q))
                        if plan.route != 'Horner':
                            for stage in z['stages']:
                                counts['F' + str(stage[0])] += 1
                        fee = z['credits']
                        for cap in (0, fee-1, fee):
                            cut = scalar.ask(ref, *q, cap)
                            same('ask_caps', quick.ask(plan, *q, cap), cut)
                            need((cut == z if cap == fee else cut['decision'] == 'HOLD'
                                  and cut['denied'] and not cut['words']), 'cut')
                    if i == 0:
                        q = cases[0][j]['q']
                        expected = scalar.response(ref, *q)
                        same('verified', quick.verify(raw, h, ref.state.packet, pin, *q, ck.CAP, expected),
                             expected)


def main():
    proofs()
    dense()
    folding()
    wires()
    print(json.dumps(dict(python=platform.python_version(), affinity=sorted(os.sched_getaffinity(0)),
                          nice=os.getpriority(os.PRIO_PROCESS, 0), platform=platform.platform(),
                          cuda=os.getenv('CUDA_VISIBLE_DEVICES'), omp=os.getenv('OMP_NUM_THREADS'),
                          sources=PINS, sprint=digest(HERE/'sprint.py'), test=digest(HERE/'verify_sprint.py'),
                          counts=counts, traces=evidence.hexdigest()), sort_keys=True))


if __name__ == '__main__':
    main()
