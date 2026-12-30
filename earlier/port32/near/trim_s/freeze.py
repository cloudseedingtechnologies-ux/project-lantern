"""Keep all extra stressors and the second transfer draw independently pinned."""
import sys,os,runpy,json
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent
N=H.parent
sys.path.insert(0,str(N/'trim'))
import transfer
from transfer import need,sha,export
HIGH='f9a3cac5b31834bb967b6593ca79b469198bf9f46eb5bffab06f590628366a01'
def inputs():
    prior=transfer.read()
    pins={k:sha(N/k)for k in ('trim_s/slim.py','trim_s/freeze.py','trim_s/PROTOCOL.md','trim_s/SPEC.md','marked_probe/higher/family.py','trim/lock.json','trim/draw.json')}
    need(pins['marked_probe/higher/family.py']==HIGH,'case')
    return pins
def store(k,d):
    d['utc']=datetime.now(timezone.utc).isoformat()
    with(H/k).open('x')as f:
        json.dump(d,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
    print(sha(H/k))
def lock():
    x=H/'lock.json'
    need(json.loads(x.read_bytes())['pins']==inputs(),'pins')
    return sha(x)
def seed():
    d=json.loads((H/'draw.json').read_bytes())
    need(d['lock']==lock()and len(bytes.fromhex(d['seed']))==32,'binding')
    return bytes.fromhex(d['seed'])
def streams():
    f=runpy.run_path(str(N/'marked_probe/higher/family.py'))['cases']
    cases=list(f())
    need(len(set(cases))==len(cases)==2,'pair')
    for i,r in enumerate(cases):yield ('higher','higher'+str(i),'higher',7,r,tuple(q for q in range(-16,17)if q),32)
if __name__=='__main__':
    os.umask(0o077)
    op=sys.argv[1]
    if op=='lock':store('lock.json',dict(pins=inputs()))
    elif op=='draw':
        need(not(H/'draw.json').exists(),'one seed')
        k=lock()
        store('draw.json',dict(seed=os.urandom(32).hex(),lock=k))
    elif op=='check':print(lock(),seed().hex())
    else:
        k=seed()
        need(op in ('Higher','Again'),'mode')
        p=Path(sys.argv[2]);p.mkdir(mode=0o700)
        export.write(p,streams()if op=='Higher'else transfer.generate(k))
