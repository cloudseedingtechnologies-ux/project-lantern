"""Streaming digest of all independent Taylor boxes. Small receipts bind each original address."""
from pathlib import Path
import subprocess,sys,hashlib,csv,json
from collections import Counter
def main():
    cmd=[sys.executable,'-IBS',str(Path(__file__).with_name('independent.py')),*sys.argv[1:]]
    h=hashlib.sha256()
    def lines(f):
        for row in f:
            h.update(row)
            yield row.decode('ascii')
    stats=Counter()
    width=0;worst={};closest={}
    with subprocess.Popen(cmd,stdout=subprocess.PIPE)as p:
        for v in csv.DictReader(lines(p.stdout)):
            stats['calls']+=1
            stats[v['truth']]+=1
            stats['ties']+=bool(int(v['ties']))
            stats['negative_zero']+=bool(int(v['negative_zero']))
            stats['gate_equal']+=int(v['gate_equality'])
            stats['exact_zero']+=not v['lo_minus_tenth']
            stats['distinct_word_checks']+=int(v['checks'])
            loc=[v['id'],int(v['a']),int(v['b'])]
            if v['lo_minus_tenth']:
                lo=int(v['lo_minus_tenth']);hi=int(v['hi_minus_tenth'])
                width=max(width,hi-lo)
                if not int(v['gate_equality']):
                    k=v['truth']
                    if k not in closest or abs(closest[k][0])>min(abs(lo),abs(hi)):
                        closest[k]=[hi if k=='POSSIBLE'else lo,loc]
            for k in ('actual_upper','dense_upper'):
                if v[k]and (k not in worst or int(v[k])>worst[k][0]):worst[k]=[int(v[k]),loc]
        if p.wait():raise ArithmeticError('unverified')
    if not stats['calls']:raise ArithmeticError('empty')
    print(json.dumps(dict(counts=stats,sha256=h.hexdigest(),scale='1e-210',widest=width,
        nearest_to_boundary=closest,highest_upper=worst),sort_keys=True,indent=2))
if __name__=='__main__':main()
