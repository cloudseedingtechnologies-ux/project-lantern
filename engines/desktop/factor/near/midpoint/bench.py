"""Paired CPU measurements. Same metered queries for all three setup rules."""
from pathlib import Path
import sys,json
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H))
from grade_side import LABELS,relay,factor,side
import timing
def bind():
    def prepare(t,raw):
        if t=='Factor498':return relay.Receiver(raw).packet
        if t=='Low102':return side.build(raw,'low')[0]
        if t=='Side102':return side.SideReceiver(raw).packet
        raise ValueError(t)
    def apply(t,p,q):
        return factor.read(p,b'',q)
    return prepare,apply
if __name__=='__main__':
    x=timing.measure(Path(sys.argv[1]),[Path(sys.argv[2])],LABELS,bind,5)
    print(json.dumps(x,sort_keys=True,separators=(',',':')))
