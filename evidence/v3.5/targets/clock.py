"""Offline v3.5 resident timing oracle. Does not import the online implementation."""
import bisect
import csv
import hashlib
import io
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parent
WIRE = ROOT.parent / 'compact'
PANELS = ('dev', 'new1', 'new2', 'new3')
TRACES = ('regular', 'fast', 'flood', 'hot')
N = 3072
B = 32


def require(value, reason):
    if not value:
        raise ValueError(reason)


def predict(times, opening):
    require(len(times) == N and times[0] >= 0 and 0 <= opening <= 139, 'domain')
    require(all(b-a >= 2 for a, b in zip(times, times[1:])), 'minimum gap')
    ready = [t+1 for t in times]
    h = hashlib.sha256()
    server = opening
    i = age = waiting = active = latency = batches = 0
    base = max(128, opening-1)
    while i < N:
        full_or_end = ready[min(i+B-1, N-1)]
        s = max(server, min(full_or_end, ready[i]+128))
        through = bisect.bisect_right(ready, s)
        n = min(B, through-i)
        require(0 < n <= 32 and s >= ready[i], 'dispatch')
        server = s + 1 + 2*n
        age = max(age, s-ready[i])
        waiting = max(waiting, through-i)
        active = max(active, n)
        latency = max(latency, server-times[i])
        limit = base + i//B
        require(s-ready[i] <= limit, 'age bound')
        require(through-i <= 1 + limit//2 <= 160, 'FIFO bound')
        require(server-times[i] <= limit + 66 <= 2048, 'deadline')
        h.update(struct.pack('>II', s, server) * n)
        i += n
        batches += 1
    return h.hexdigest(), (opening, batches, age, waiting, active, latency, server)


def run():
    pins = {}
    for name in ('TARGETS.sha256', 'FRESH.sha256'):
        for line in (ROOT / name).read_text().splitlines():
            digest, filename = line.split()
            pins[filename] = digest
    lengths = json.loads((WIRE / 'results.json').read_bytes())
    checks = io.StringIO()
    stats = io.StringIO()
    cw = csv.writer(checks, lineterminator='\n')
    sw = csv.writer(stats, lineterminator='\n')
    cw.writerow(('panel', 'trace', 'open', 'digest'))
    sw.writerow(('panel','trace','open','opening','batches','max_ready_age',
                 'max_waiting','max_active','max_latency','end'))
    for panel in PANELS:
        name = 'targets.csv' if panel == 'dev' else panel + '.csv'
        data = (ROOT / name).read_bytes()
        require(hashlib.sha256(data).hexdigest() == pins[name], name)
        rows = {trace: [] for trace in TRACES}
        for r in csv.DictReader(io.StringIO(data.decode('ascii'))):
            times = rows[r['trace']]
            require(int(r['index']) == len(times), 'sequence')
            times.append(int(r['t']))
        wire = (WIRE / (panel+'.bin')).stat().st_size
        require(wire == lengths[panel]['wire'], 'wire')
        for trace in TRACES:
            for mode, delay in [('cold', 3+(wire+64+63)//64), ('warm',0)]:
                digest, costs = predict(rows[trace], delay)
                cw.writerow((panel, trace, mode, digest))
                sw.writerow((panel, trace, mode, *costs))
    # Tight age and latency case. Additional controls test timeout flushes and ties.
    _, costs = predict(range(0, 2*N, 2), 139)
    require(costs[1:3] == (96,233) and costs[5] == 299, 'saturation')
    _, costs = predict(range(0, 129*N, 129), 0)
    require(costs[1:6] == (3072,128,1,1,132), 'timeout')
    _, costs = predict(range(0, 128*N, 128), 0)
    require(costs[1:6] == (1536,128,2,2,134), 'equality')
    for name, stream in [('clock.csv',checks), ('clockstats.csv',stats)]:
        path = ROOT / name
        size = stream.getvalue().encode('ascii')
        if sys.argv[1:] == ['--record']:
            with path.open('xb') as fp:
                fp.write(size)
        require(path.read_bytes() == size, name)
        print(hashlib.sha256(size).hexdigest(), name)


if __name__ == '__main__':
    require(sys.argv[1:] in ([], ['--record']), 'usage')
    run()
