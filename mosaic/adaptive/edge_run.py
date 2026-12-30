"""Supplement chosen after observing an all-YES primary. Two new draws, unchanged readers and judges."""
import sys,hashlib,csv,types
from pathlib import Path
K=Path(__file__).resolve().parent
sys.path.insert(0,str(K))
import run as R, fresh as G
def extra(seed):
    for j in range(2):
        d=hashlib.sha256(b'Mosaic-11-separated-'+bytes([j])+bytes.fromhex(seed)).digest()
        for n in range(12,48):
            s,f,w,Q=G.make(d,n)
            yield str(j)+'-'+s,f,w,Q
def main():
    R.freeze()
    for l in (K/'extra.sha256').read_text().splitlines():
        h,n=l.split('  ',1);R.need(R.h((K/n).read_bytes())==h)
    R.I=types.SimpleNamespace(cases=extra)
    lock=R.h((K/'extra.sha256').read_bytes())
    dest=Path(sys.argv[1])
    R.fresh(dest,(K/'extra-seed.txt').read_text().strip(),int(sys.argv[2]),lock)
    def wires(folder):
        return {t['wire'] for t in csv.DictReader((folder/'preparation.csv').open())}
    R.need(not wires(dest).intersection(wires(K/'evidence/new')))
if __name__=='__main__':main()
