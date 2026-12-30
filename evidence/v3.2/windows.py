"""Present the observed read envelope. Smaller waits are allowed."""
from pathlib import Path
import sys,csv,statistics
R=Path(__file__).resolve().parent
def get(p):return list(csv.DictReader((R/(p+'.csv')).read_text().splitlines()))
def need(x):
    if not x:raise ValueError('frontier')
output=csv.writer(sys.stdout,lineterminator='\n')
output.writerow('stage allowance_bytes trace requests allowed_arrivals used_cap policy format width cold_bytes hits misses reserved mean_wait p95 max_wait'.split())
for file,limit,stage in [('firefly/reads',10624,'frozen'),('small',4096,'sensitivity')]:
    d=get(file)
    for name in dict.fromkeys(a['trace'] for a in d):
        for w in sorted({int(a['W']) for a in d}):
            b=min((a for a in d if a['trace']==name and a['policy']!='trim'and int(a['W'])<=w),
                key=lambda a:(int(a['cold_bytes']),int(a['W']),int(a['B']),a['codec']))
            if file!='small':
                j,=[a for a in get('firefly/frontier') if a['trace']==name and int(a['allowed'])==w]
                need(j['cold_bytes']==b['cold_bytes'])
            output.writerow([stage,limit,name,b['requests'],w]+[b[x] for x in 'W policy codec B cold_bytes hits misses reserved mean_wait p95_wait max_wait'.split()])
for a in get('slots'):
    output.writerow(['resident follow-up',10624,a['trace'],a['requests'],0,0,'digest then body','sparse',32,a['cold'],a['hits'],a['misses'],a['reserved'],0,0,0])
