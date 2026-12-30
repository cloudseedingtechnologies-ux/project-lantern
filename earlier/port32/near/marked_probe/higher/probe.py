"""Independent control-series check against the frozen nine readers."""
import sys,json,hashlib
from pathlib import Path
HOME=Path(__file__).resolve().parent
sys.path[:0]=[str(HOME),str(HOME.parent),str(HOME.parents[1]/'paired')]
from family import cases
from evidence import oracle
import roster as z
def run():
 for i,raw in enumerate(cases()):
  ref=z.truth.reference(raw,1)
  x=oracle(raw)
  print(i,hashlib.sha256(raw).hexdigest(),ref.feasibility,x['outcome'],flush=True)
  for t in z.NEW:
   r=z.rom(t);b=z.build(t,raw,r)
   cert=z.validate(t,raw,b,r)
   ev=z.read(t,b,r,1)
   z.core.check(ev,ref,cert(1))
   print(t,ev['outcome'],ev['reason'],ev['credits'],ev['trace'][0]['fraction'])
if __name__=='__main__':run()
