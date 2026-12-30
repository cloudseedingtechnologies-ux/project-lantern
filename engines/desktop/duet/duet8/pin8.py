"""Read-only check by default. Local write-once study commitment with one OS seed."""
import sys,os,json,hashlib
from pathlib import Path
from datetime import datetime,timezone
HOME=Path(__file__).resolve().parent
ROOT=HOME.parent
LOCK=HOME/'frozen.json'
DRAW=HOME/'draw.json'
CHALLENGE='25c5029b224946cdf6dd6692dabf7c2c463dc5b62b42dbcc864b8476e05e4554'
GENERATOR='1f0338730b86441a18679da11bdad08e86dc5eb2f9e78752ae96fd5419fba91c'
PREVIOUS='60b9cf02f01adc271b67c4f7c99d4839248f9fe9ef7df74241b0543a817d982e'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def need(q,t):
    if not q:raise ValueError(t)
def get(f):return json.loads(f.read_bytes())
def files():
    out={}
    def take(f,h=None):
        k=f.relative_to(ROOT).as_posix()
        need(f.is_file()and f.resolve()==f and k not in out,'binding')
        out[k]=sha(f)
        if h:need(out[k]==h,k)
    for fname in ('duet.py','fees.py','PROTOCOL.md','pin8.py','intake.py','grade.py'):
        take(HOME/fname)
    f=ROOT/'source8/Strand.SHA256SUMS'
    take(f,PREVIOUS)
    for s in f.read_text().splitlines():
        h,k=s.split('  ',1)
        if k.startswith(('demand6/','eager6/','demand_ref/','demand_panel/','fold7/','strand7/','fold_panel/','strand_panel/','source/Demand.SHA256SUMS')):
            take(ROOT/k,h)
    s=ROOT/'duet_panel/SHA256SUMS'
    take(s,CHALLENGE)
    for ln in s.read_text().splitlines():
        h,k=ln.split('  ',1)
        take(s.parent/k,h)
    need(out['duet_panel/generate.py']==GENERATOR,'generator')
    return out
def save(f,data):
    buf=(json.dumps(dict(utc=datetime.now(timezone.utc).isoformat(),**data),sort_keys=True,indent=2)+'\n').encode()
    with f.open('xb') as w:w.write(buf);w.flush();os.fsync(w.fileno())
    need(f.read_bytes()==buf,'reopen')
def check():
    need(get(LOCK)['files']==files(),'file change')
    v=get(DRAW)
    need(v['precommit']==sha(LOCK)and len(bytes.fromhex(v['seed']))==32,'draw')
    return v['seed']
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1:]==['commit']:
        need(not LOCK.exists()and not DRAW.exists(),'already frozen')
        save(LOCK,dict(files=files()))
        need(get(LOCK)['files']==files(),'second inventory')
        save(DRAW,dict(precommit=sha(LOCK),seed=os.urandom(32).hex()))
    else:need(sys.argv[1:]==['check'],'usage')
    print(check(),sha(LOCK),sha(DRAW))
