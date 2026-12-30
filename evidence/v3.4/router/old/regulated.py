"""Accounting-only correction. Charge an arity-three extremum as two comparisons."""
import sys
from pathlib import Path
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
import run,score,meter
old=meter.Meter.op
def arity(self,s,*xs):
    if s in ('min','max'):
        for _ in range(len(xs)-2):self.tick(s)
    return old(self,s,*xs)
meter.Meter.op=arity
if __name__=='__main__':
    lock=score.json.loads((B/'draw.json').read_text())
    score.need(score.snapshot()==score.json.loads((B/'freeze.json').read_text()) and lock['freeze']==score.digest((B/'freeze.json').read_bytes()),'original sources')
    score.run(lock['seed'],Path(sys.argv[1]))
