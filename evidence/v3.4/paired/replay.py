import sys,hashlib,json,os
from pathlib import Path
R=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256((R/p).read_bytes()).hexdigest()
def install(f,b):
    with (R/f).open('xb')as w:w.write(b)
if sys.argv[1:]==['--draw']:
    keys={p.relative_to(R).as_posix():sha(p)for p in sorted(R.rglob('*'))if p.is_file()}
    install('freeze.json',json.dumps(keys,indent=2,sort_keys=True).encode()+b'\n')
    install('draw.json',json.dumps(dict(lock=sha('freeze.json'),seed=os.urandom(32).hex())).encode()+b'\n')
def seed():
    info=json.loads((R/'draw.json').read_bytes())
    if sha('freeze.json')!=info['lock']:raise ValueError('freeze')
    for p,h in json.loads((R/'freeze.json').read_bytes()).items():
        if sha(p)!=h:raise ValueError(p)
    return bytes.fromhex(info['seed'])
if __name__=='__main__':
    s=seed()
    sys.path.insert(0,str(R))
    import paired
    for k,b in paired.batch(s).items():
        if sys.argv[1:]==['--draw']:install(k,b)
        if (R/k).read_bytes()!=b:raise ValueError(k)
    print('PASS paired',sha('summary.json'))

