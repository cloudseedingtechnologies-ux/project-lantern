"""History only. Use ordinary counts, not both ordinary cost and retry division column."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run26 as r
def history_lookup():
    d=r.Counter()
    for folder in ('scalar','confirm'):
        primary=folder=='scalar'
        for z in r.csv.DictReader((r.S/folder/'observed/paired.csv').open()):
            if z['method' if primary else 'mode']!='weighted':continue
            d[z['raw'],z['tree'],int(z['q']),int(z['credits' if primary else 'orig_cost']),
               int(z['div' if primary else 'orig_div']),z['words' if primary else 'orig_words']]+=1
    r.need({v[0]for v in d}=={v[0]for v in r.oldmap()},'same raw comparison bank')
    return d
uncorrected=r.oldmap
def lookup():
    r.oldmap=uncorrected
    return history_lookup()
r.oldmap=lookup
if __name__=='__main__':r.main(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),'history')
