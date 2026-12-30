"""Join predictions against the separately generated online receipts by panel and trace."""
from pathlib import Path
import csv
ROOT = Path(__file__).resolve().parent


def rows(path):
    with path.open(newline='') as f:
        data = list(csv.DictReader(f))
    out = {(r['panel'],r['trace']):r for r in data}
    if len(data)!=16 or len(out)!=16:
        raise ValueError(path)
    return out


clocks = rows(ROOT/'clock.csv')
prices = rows(ROOT/'stats.csv')
online = rows(ROOT.parent/'results'/'paid.csv')
for k, t in clocks.items():
    p = prices[k]
    o = online[k]
    checks = {'clock':t['digest'],'startup':p['opening'],'batches':p['batches'],
              'hashes':p['hashes'],'hash_input':p['hash_input'],'max_latency':p['max_latency'],
              'qpeak':p['max_waiting'],'capacity':'0','late':'0','all_lost':'0','all_lost_no':'0',
              'service':str(2*3072+int(p['batches'])+int(p['toll']))}
    for f,want in checks.items():
        if o[f]!=want:
            raise ValueError((k,f,want,o[f]))
    if int(o['YES'])+int(o['NO'])!=int(p['ontime']):
        raise ValueError(k)
print('Matched all 16 clock digests, charges, peak queues, outcomes and latencies')
