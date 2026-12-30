"""Replay the frozen score, with the plain-mode accounting adapter installed.

The initial structural-only diagnostic runner left all its zero counters absent,
so the invoice check on the first request raised KeyError('Add'). The metered
reader and scored rules are unchanged. Preserve the original driver in score.py.
"""
from pathlib import Path
import sys
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B))
import score
class PlainCounters(score.Plain):
    def __init__(self,cap,table):
        super().__init__(cap,table)
        self.t={key:0 for key in score.PRICE}
score.Plain=PlainCounters
if __name__=='__main__':
    lock=score.json.loads((B/'draw.json').read_text())
    score.need(score.snapshot()==score.json.loads((B/'freeze.json').read_text()) and lock['freeze']==score.digest((B/'freeze.json').read_bytes()),'freeze')
    score.run(lock['seed'],Path(sys.argv[1]))
