"""Public entrypoint including supplementary cutoff diagnostic."""
import subprocess,sys,tempfile,csv
from pathlib import Path
from collections import Counter
from hashlib import sha256
B=Path(__file__).resolve().parent
def check(ok):
    if not ok:raise ArithmeticError('extra verification')
if __name__=='__main__':
    subprocess.run([sys.executable,'-IBS','replay.py'],cwd=B,check=True)
    for line in (B/'cutoff.lock').read_text().splitlines():
        h,p=line.split('  ',1)
        check(sha256((B/p).read_bytes()).hexdigest()==h)
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'control.csv'
        subprocess.run([sys.executable,'-IBS','cutoff.py',p],cwd=B,check=True)
        check(p.read_bytes()==(B/'cutoff.csv').read_bytes())
        with p.open() as f:r=list(csv.DictReader(f))
        check(len(r)==576 and all(x['yes']=='1' and x['changed']=='0' for x in r))
        counts=Counter()
        for x in r:counts[int(x['keys'])]+=int(x['P_minus_S'])
        check(all((counts[k]>0)==(k<=23) for k in range(1,37)))
        check(counts[23]==64 and counts[24]==-648)
    check((B/'Lantern_v2_3_Recovered_50.csv').read_bytes()==(B/'results/recovery50.csv').read_bytes())
    print("Extra sweep PASS. 12 deterministic artifacts replayed.")
