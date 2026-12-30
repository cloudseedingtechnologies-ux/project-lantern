"""Additional sweep uses exactly the same checker and ledger as the primary study."""
import sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import experiment,panel
def transfer_cases():
    from ref.transfer import cases
    seen={row[-1] for row in old()}
    labels=set()
    for fam,key,t,rows in cases():
        s=hashlib.sha256(panel.canonical(t,rows)).hexdigest()
        if s in seen or (fam,key) in labels or not fam.startswith('transfer_'):raise ArithmeticError('transfer identities')
        labels.add((fam,key));seen.add(s)
        yield fam,key,t,rows,s
if __name__=='__main__':
    old=panel.cases
    kind=sys.argv[3]
    if kind=='transfer':panel.cases=transfer_cases
    experiment.job(int(sys.argv[1]),Path(sys.argv[2]),kind)
