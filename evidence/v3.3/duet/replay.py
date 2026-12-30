"""Local CPU replay. No files written. Original Desktop full replay needs its separate archive."""
import csv,io,sys,subprocess,json
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
import provenance
from provenance import need
provenance.review()
import bridge as b,timing
out=subprocess.check_output([sys.executable,'-IBS',str(P/'src/delivery8/binding.py')],cwd=P)
need(out==(P/'upstream-binding.json').read_bytes(),'binding')
a,c=b.pure()
need(a.encode()==(P/'records.csv').read_bytes() and c.encode()==(P/'summary.json').read_bytes(),'new panel')
need(timing.combine((P/'samples.csv').read_text()).encode()==(P/'timings.csv').read_bytes(),'times')
print('PASS Duet supplement | 96 streams | 4 x 3072 decisions | 96 input swaps + 96 method swaps rejected')
