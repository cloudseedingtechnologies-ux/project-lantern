"""Independent off-line paid-batch recurrence for the 16 already observed schedules."""
from bisect import bisect_right
import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
PIN = HERE.parent / 'compact'
DATA = HERE.parent / 'targets'
N = 3072
B = 32


def need(b, why):
    if not b:
        raise ValueError(why)


def limits():
    # Age envelope conditional on the server delaying a dispatch beyond trigger.
    age = [138]
    for i in range(1, N):
        age.append(66 if i < B else max(67, age[i-B]+5))
    waiting = max([32]+[min(N-i, 1+a//2) for i, a in enumerate(age)])
    latency = max([128+70]+[a+6+2*min(B, N-i) for i, a in enumerate(age)])
    return max(age), waiting, latency


def run(ts, opening, bind, fixed=5, per=2):
    need(len(ts)==N and ts[0]>=0 and 0<=opening<=139, 'schedule domain')
    need(all(b-a>=2 for a,b in zip(ts,ts[1:])), 'arrival gap')
    ready = [t+1 for t in ts]
    top_age = top_wait = active = latency = batches = i = ontime = 0
    free = opening
    digest = sha256()
    bind()
    while i < N:
        t = max(free, min(ready[min(i+31, N-1)], ready[i]+128))
        waiting = bisect_right(ready,t)-i
        n = min(B, waiting)
        need(n>=1, 'nonempty dispatch')
        bind()
        free = t+fixed+per*n
        top_age = max(top_age, t-ready[i])
        top_wait = max(top_wait, waiting)
        active = max(active, n)
        latency = max(latency, free-ts[i])
        batches += 1
        ontime += sum(free-x<=2048 for x in ts[i:i+n])
        digest.update(pack('>II', t, free)*n)
        i += n
    return digest.hexdigest(), (batches, top_age, top_wait, active, latency, free, ontime)


def main(record):
    pins = json.loads((PIN/'results.json').read_bytes())
    seals = {}
    for name in ['TARGETS.sha256','FRESH.sha256']:
        for line in (DATA/name).read_text().splitlines():
            h, path = line.split()
            seals[path] = h
    outputs = {}
    def table(name, columns):
        outputs[name] = StringIO()
        writer = csv.writer(outputs[name], lineterminator='\n')
        writer.writerow(columns.split())
        return writer.writerow
    digest_row = table('clock.csv','panel trace open digest')
    stat_row = table('stats.csv','panel trace open opening batches max_ready_age max_waiting max_active max_latency end ontime hashes hash_input toll')
    control_row = table('flood.csv','panel fixed per_request opening batches max_ready_age max_waiting max_active max_latency end ontime_unbounded upper_by_last_deadline')
    age, wait, latency = limits()
    _, stress = run(range(0,2*N,2),139,lambda: None)
    need((age, wait, latency)==(stress[1],stress[2],stress[4])==(613,287,683), 'sharpness')
    print('sharp ready_age, waiting, latency', age, wait, latency)
    for p in ['dev','new1','new2','new3']:
        name = 'targets.csv' if p=='dev' else p+'.csv'
        offers = (DATA/name).read_bytes()
        need(sha256(offers).hexdigest()==seals[name],name)
        traces = {t:[] for t in ['regular','fast','flood','hot']}
        for r in csv.DictReader(StringIO(offers.decode('ascii'))):
            seq = traces[r['trace']]
            need(len(seq)==int(r['index']), 'index')
            seq.append(int(r['t']))
        packet = (PIN/(p+'.bin')).read_bytes()
        width = len(packet)
        need(width==pins[p]['wire'], 'wire')
        initial = 3+(width+127)//64
        generation = bytes.fromhex(pins[p]['generation'])
        pin = bytes.fromhex(pins[p]['sha256'])
        def check():
            nonlocal calls
            calls += 1
            need(packet[:8]==b'CR35'+pack('<HH',96,32) and packet[8:40]==generation and
                 sha256(packet).digest()==pin,'binding')
        for trace, ts in traces.items():
            calls = 0
            digest, stats = run(ts, initial, check)
            need(calls==stats[0]+1 and stats[1]<=age and stats[2]<=wait<=384 and
                 stats[3]<=32 and stats[4]<=latency<=2048 and stats[6]==N, 'paid limits')
            digest_row((p,trace,'cold',digest))
            stat_row((p,trace,'cold',initial,*stats,calls,width*calls,4*stats[0]))
            if trace=='flood':
                need(ts==list(range(0,6144,2)), 'flood domain')
                for fixed in (1,5):
                    # Optimistically allow an unbounded FIFO. No credit for these controls.
                    _, cost = run(ts,initial,lambda: None,fixed,3)
                    ceiling = max(k for k in range(N+1) if initial+3*k+fixed*((k+31)//32)<=ts[-1]+2048)
                    need(cost[2]>384 and cost[4]>2048 and cost[6]<=ceiling<N,'control')
                    control_row((p,fixed,3,initial,*cost,ceiling))
    for name, data in outputs.items():
        path = HERE/name
        raw = data.getvalue().encode('ascii')
        if record:
            with path.open('xb') as f:
                f.write(raw)
        need(raw==path.read_bytes(), name)
        print(sha256(raw).hexdigest(), name)


if __name__=='__main__':
    need(sys.argv[1:] in [[],['--record']], 'usage')
    main(bool(sys.argv[1:]))
