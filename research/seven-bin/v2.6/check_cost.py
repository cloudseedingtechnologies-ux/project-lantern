"""Replay a separate-read sensitivity and explicitly bind it to the main results."""
from pathlib import Path
import csv,sys,hashlib,lzma,io,json
from collections import defaultdict,Counter
def check(ok):
    if not ok:raise ArithmeticError('15-slot check')
def load(x):
    return csv.DictReader(io.StringIO(lzma.decompress(Path('evidence/ledger/'+x+'.csv.xz').read_bytes()).decode('ascii')))
def check_cost(p):
    lookup={}
    def projected(r):
        return tuple(r[x] for x in 'family case feasible nearest radix_route radix_lo radix_mid radix_hi radix_words radix_margins_sha radix_pass radix_exact radix_ppq'.split())
    for r in load('r10'):lookup[r['key']]=projected(r)
    for r in load('t10'):lookup[r['key']]=projected(r)
    result=defaultdict(Counter)
    check(len(lookup)==6479)
    with p.open() as f:
        for r in csv.DictReader(f):
            check(projected(r)==lookup.pop(r['key']) and max(int(r['radix_slots']),int(r['single_slots']))<=15)
            fam=r['family']
            pop='historical' if fam=='legacy' else 'transfer' if fam.startswith('transfer') else 'development'
            result[pop][r['single_pass']+r['radix_pass']]+=1
            if r['radix_pass']=='1' and r['single_pass']=='0':result[pop]['gains_'+fam]+=1
    check(not lookup)
    print(json.dumps(dict(extra_cost=5,source_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),counts=result),sort_keys=True,indent=2))
if __name__=='__main__':check_cost(Path(sys.argv[1]))
