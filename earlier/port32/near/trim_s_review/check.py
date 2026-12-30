"""Offline verification. With --full also replay all 10 regression groups."""
from pathlib import Path
from hashlib import sha256
import subprocess,sys,json
HOME=Path(__file__).resolve().parent
PRIOR=HOME.parent/'trim_safety'

def need(p,m):
    if not p:raise ValueError(m)

def verify(root,name):
    keys=set()
    for s in (root/name).read_text().splitlines():
        h,k=s.split('  ',1)
        p=root/k
        need(p.resolve().is_relative_to(HOME.parent) and not p.is_symlink() and k not in keys,k)
        need(sha256(p.read_bytes()).hexdigest()==h,k)
        keys.add(k)
    if name=='SHA256SUMS':
        need(keys=={p.name for p in root.iterdir() if p.name!=name},'local inventory')
    return len(keys)

def main():
    need(sys.flags.no_site and sys.flags.dont_write_bytecode and sys.flags.isolated and __debug__,'use -IBS')
    need(sys.argv[1:] in ([],['--full']),'mode')
    n=sum(verify(root,k)for root in (HOME,PRIOR)for k in ('SHA256SUMS','inputs.sha256'))
    records={}
    for cmd,ref in [('extra_byte','extra_first.json'),('proofs','physical.json')]:
        b=subprocess.check_output([sys.executable,'-IBS',str(HOME/(cmd+'.py'))],cwd=HOME)
        need(b==(HOME/ref).read_bytes(),ref)
        records[ref]=sha256(b).hexdigest()
    if sys.argv[1:]:
        subprocess.run([sys.executable,'-IBS',str(HOME/'test_slim.py')],cwd=HOME,check=True)
    return dict(status='PASS',hashes=n,full=bool(sys.argv[1:]),compared=records,
                exposures=json.loads((HOME/'physical.json').read_bytes())['counts'])

if __name__=='__main__':print(json.dumps(main(),sort_keys=True))
