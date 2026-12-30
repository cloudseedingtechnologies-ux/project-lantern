"""Verify all pins and compare two deterministic receipts in fresh subprocesses."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,sys,subprocess

HERE=Path(__file__).resolve().parent

def hashes(name,base):
    files=set()
    for line in (HERE/name).read_text().splitlines():
        h,k=line.split('  ',1)
        f=base/k
        if k in files or f.is_symlink() or not f.resolve().is_relative_to(base) or sha256(f.read_bytes()).hexdigest()!=h:
            raise ValueError(k)
        files.add(k)
    if name=='SHA256SUMS' and files|{name}!={f.name for f in HERE.iterdir()}:raise ValueError('local coverage')
    return len(files)

def run():
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode):
        raise ValueError('use -IBS')
    n=hashes('SHA256SUMS',HERE)+hashes('inputs.sha256',HERE.parents[1])
    matched={}
    for script,receipt in [('exercise.py','physical.json'),('edges.py','edges.json')]:
        b=subprocess.check_output([sys.executable,'-IBS',str(HERE/script)],cwd=HERE)
        if b!=(HERE/receipt).read_bytes() or json.loads(b)['status']!='PASS':raise ValueError(receipt)
        matched[receipt]=sha256(b).hexdigest()
    sys.path.insert(0,str(HERE))
    import exercise as e
    zero=Counter()
    for name,raw in e.cases():
        g=e.groups(raw)
        for q,(box,_) in zip(e.s.QUERIES,e.s._forecast(raw),strict=True):
            verdict=e.vote.analyze(box)
            t=e.truth(g,q)
            count=sum(1 for u,d,rho,w in t if u+rho<0 and not w)
            if count:zero[verdict['result']]+=count
    assert zero==Counter(YES=28,IMPOSSIBLE=474)
    ctl=json.loads((HERE/'physical.json').read_bytes())
    wrong=sum(x['counts']['new_nonnearest'] for x in ctl['records'])
    assert wrong==0 and ctl['totals']['canonical_zero_for_negative_lane']==sum(zero.values())
    return dict(status='PASS',hashes=n,receipts=matched,new_nonnearest=wrong,negative_to_canonical_zero=zero)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
