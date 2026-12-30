"""Paired, rotated metered host calls, with validation outside the clocks."""
from pathlib import Path
from time import perf_counter_ns as wall, process_time_ns as cpu
from statistics import median
from hashlib import sha256
import gc
import json
import os
import platform
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_inputs import HERE, digest, inputs, rows, need, sources

PINS = sources()
import sprint
import clocks13 as previous
from clocks13 import turbo, f, x, fmt, tag, sha, dumps

METHODS = {
    'turbo.Shore': (0, turbo.Shore.make, turbo.Shore.ask),
    'sprint.Shore': (0, sprint.Shore.make, sprint.Shore.ask),
    'turbo.Ripple': (3, turbo.Ripple.make, turbo.Ripple.ask),
    'sprint.Ripple': (3, sprint.Ripple.make, sprint.Ripple.ask),
    'MirrorLive': (1, lambda raw, n: x.hy.live.prepare_wire(raw, sp=f), f.ask),
}
NAMES = tuple(METHODS)
K = len(NAMES)


def inventory():
    return dict(inputs=PINS, sprint=digest(HERE/'sprint.py'), clocks=digest(HERE/'bench.py'),
                helper=digest(HERE/'check_inputs.py'), panels=digest(HERE/'panels.json'))


def order(n, rounds):
    need(type(rounds) is int and rounds > 0 and not rounds % K, 'use a positive multiple of five rounds')
    for r in range(rounds):
        for i in (range(n) if r % 2 == 0 else reversed(range(n))):
            for pos in range(K):
                yield r, i, pos, NAMES[(r + i + pos) % K]


def run(panel, rounds):
    paths = inputs(panel)
    batches = previous.load(*paths)
    streams = list(zip(rows(paths[2]), rows(paths[3]), rows(paths[0]), strict=True))
    need(len(batches) == len(streams) > 0, 'paired streams')
    warm = previous.warm()

    def timed(i, method):
        uid, raw, route, qs, expected, codes = batches[i]
        j, make, ask = METHODS[method]
        host, elapsed, answers = [], [], []
        gc.collect()
        t, c = wall(), cpu()
        plan = make(raw, len(qs))
        host.append(cpu() - c)
        elapsed.append(wall() - t)
        for q in qs:
            t, c = wall(), cpu()
            answer = ask(plan, *q)
            host.append(cpu() - c)
            elapsed.append(wall() - t)
            answers.append(answer)
        # Check packets and bindings after timing. The historical Split ledger
        # stores six query fields only. Hash all returns for repeat checks too.
        need(uid == streams[i][0]['id'] == streams[i][1]['id'] == streams[i][2]['id'], 'stream')
        if j == 1:
            meta = x.hy.live.describe(plan, sp=f)
            ref = streams[i][2]['setup']['Mirror']
            need(plan.rom == f.initialize() and sha(plan.packet) == codes[j] == ref['packet']
                 and meta['setup'] == ref['prepare'] and meta['raw_reads'] + meta['public_reads'] == ref['reads'],
                 ('mirror setup', uid))
        else:
            ref = streams[i][int(j == 3)]
            backend = turbo.Shore if j == 0 else turbo.Ripple
            need((plan.setup, plan.reads, plan.route, backend.receipt(plan)) ==
                 (ref['setup'], ref['reads'], ref['route'], ref['binding'])
                 and sha(plan.state.packet) == codes[j], ('setup', uid, method))
        trace = sha256()
        for q, record, z in zip(qs, expected, answers, strict=True):
            target = record[j]
            h = tag(z)
            if j == 1:
                need((z['a'], z['b']) == q, 'mirror address')
            else:
                need(h == target['trace'], ('trace', uid, method, q))
            need((z['decision'], fmt(z['words']), z['credits'], z['visits'], 512*z['visits'] + z['public_reads'], z['attempts']) ==
                 tuple(target[k] for k in ('y', 'w', 'v', 'visits', 'b', 'attempts')), ('call', uid, method, q))
            trace.update(bytes.fromhex(h))
        return dict(id=uid, method=method, route=route, trace=trace.hexdigest(), cpu_ns=host, wall_ns=elapsed)

    for i in sorted({0, len(batches)-1}):
        for method in NAMES:
            timed(i, method)
    if rounds == 0:
        print(dumps(dict(smoke=panel, methods=NAMES, streams=[batches[i][0] for i in sorted({0, len(batches)-1})])))
        return
    for r, i, pos, method in order(len(batches), rounds):
        print(dumps(dict(round=r, position=pos, **timed(i, method))), flush=True)
    print(dumps(dict(panel=panel, rounds=rounds, pins=inventory(), initialized_ns=warm,
                     affinity=sorted(os.sched_getaffinity(0)), nice=os.getpriority(os.PRIO_PROCESS, 0),
                     python=platform.python_version(), platform=platform.platform(), processor=platform.processor(),
                     gc=gc.isenabled(), omp=os.getenv('OMP_NUM_THREADS'), cuda=os.getenv('CUDA_VISIBLE_DEVICES'))))


def summarize(path):
    data = [json.loads(line) for line in path.read_text().splitlines()]
    meta = data.pop()
    need(meta['pins'] == inventory(), 'different sources')
    q = rows(inputs(meta['panel'])[2])
    rounds, n = meta['rounds'], len(q)
    need(len({m['id'] for m in q}) == n, 'duplicate id')
    fields = ('cpu', 'setup', 'query', 'wall')
    totals = {m: {k: [0]*rounds for k in fields} for m in NAMES}
    streams = {m: [[] for _ in q] for m in NAMES}
    hashes = {}
    for item, (r, i, pos, method) in zip(data, order(n, rounds), strict=True):
        expected = q[i]
        need((item['round'], item['position'], item['method'], item['id'], item['route']) ==
             (r, pos, method, expected['id'], expected['route']), 'rotation')
        a, b = item['cpu_ns'], item['wall_ns']
        need(len(a) == len(b) == 1 + expected['binding']['length']
             and all(type(t) is int and t > 0 for t in a + b), 'clock vector')
        key = i, method.split('.')[-1]
        value = item['trace']
        need(len(bytes.fromhex(value)) == 32 and hashes.setdefault(key, value) == value, 'changed returns')
        streams[method][i].append(sum(a))
        for field, cost in zip(fields, (sum(a), a[0], sum(a[1:]), sum(b)), strict=True):
            totals[method][field][r] += cost
    medians = {m: {k: median(v) for k, v in t.items()} for m, t in totals.items()}
    comparisons = []
    for name in ('Shore', 'Ripple'):
        candidate = 'sprint.' + name
        for baseline in ('turbo.' + name, 'MirrorLive'):
            pairs = list(zip(totals[baseline]['cpu'], totals[candidate]['cpu'], strict=True))
            losses = [q[i]['id'] for i in range(n)
                      if median(streams[baseline][i]) < median(streams[candidate][i])]
            ties = sum(median(a) == median(b) for a, b in zip(streams[baseline], streams[candidate], strict=True))
            comparisons.append(dict(candidate=candidate, baseline=baseline, median_round_cpu_ratio=median(a/b for a,b in pairs),
                                    faster_rounds=sum(b < a for a,b in pairs), slower_streams=losses,
                                    tied_streams=ties, faster_streams=n-len(losses)-ties))
    print(json.dumps(dict(log=digest(path), meta=meta, medians_ns=medians, rounds_ns=totals,
                          comparisons=comparisons), sort_keys=True, indent=2))


if __name__ == '__main__':
    need(len(sys.argv) == 3, 'bench.py PANEL ROUNDS | bench.py summarize LOG')
    if sys.argv[1] == 'summarize':
        summarize(Path(sys.argv[2]))
    else:
        count = int(sys.argv[2])
        need(count >= 0 and count % K == 0, 'rounds must be a nonnegative multiple of five')
        run(sys.argv[1], count)
