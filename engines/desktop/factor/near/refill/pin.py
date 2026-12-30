"""Read-only replay uses check, newfour or all32 and cannot request a new draw."""
from pathlib import Path
import sys,json,os,hashlib,runpy,datetime
H=Path(__file__).resolve().parent;N=H.parent;D=N.parent
sys.path[:0]=[str(N/'reserve'),str(N/'paired')]
import stress
from export import need,write,digest
PANEL={'generate.py':'6469caea816cf4d8389a4f50ce63ba0e54bcda9807631943b04a4faa54d69521',
       'data.json':'7edcfc199618c8a748e36b49b10d25b938e381d08ffde9e811aaf46e8ba126ce'}
def pins():
    need(stress.checked()=='650711e86382a0bccce6d39f5424def2e2f69c9206632c4ab26153d4bd3d2d2d','earlier')
    names=[H/x for x in ('refill.py','peak.py','PROTOCOL.md','SPEC.md','PEAK.md','pin.py')]
    for k,v in PANEL.items():
        p=N/'refill_panel'/k
        need(digest(p.read_bytes())==v and not p.is_symlink(),'panel pin')
        names.append(p)
    names.extend([N/k for k in ('reserve/lock.json','reserve/grade_last.py','trim_s_review/slim_ref.py',
        'refill_review/refill_ref.py','reserve_review/reserve_ref.py','price_audit/physical.py')])
    names.extend([D/k for k in ('referee/truth.py','study/sources.py','study/device.py','halo/arithmetic.py','freeze.json')])
    return {p.relative_to(D).as_posix():digest(p.read_bytes())for p in names}
def record(k,x):
    x['utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (H/k).open('x')as f:
        json.dump(x,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
def seal():
    b=(H/'lock.json').read_bytes()
    need(json.loads(b)['files']==pins(),'lock')
    return digest(b)
def seed():
    x=json.loads((H/'draw.json').read_bytes())
    need(x['lock']==seal()and len(bytes.fromhex(x['seed']))==32,'draw')
    return bytes.fromhex(x['seed'])
def cases(panel):
    token=seed()
    source=runpy.run_path(str(N/'refill_panel/generate.py'))
    items=list(source['cases'](token))
    need(len(items)==len({s[0]for s in items})==80,'stream count')
    for n,cat,raw,q in items:
        q=tuple(q)
        need(type(n)is str and n.isascii()and type(cat)is str and len(raw)==20480,'raw')
        need(len(q)==len(set(q))==4 and all(type(j)is int and 1<=abs(j)<=16 for j in q),'queries')
        if panel=='all32':q+=tuple(j for j in range(-16,17)if j and j not in q)
        yield panel,n,cat,7,raw,q,len(q)
if __name__=='__main__':
    os.umask(0o077)
    mode=sys.argv[1]
    if mode=='lock':
        record('lock.json',dict(files=pins()))
        print(seal())
    elif mode=='draw':
        lock=seal()
        need(not (H/'draw.json').exists(),'no redraw')
        record('draw.json',dict(lock=lock,seed=os.urandom(32).hex()))
        print(seal(),seed().hex())
    elif mode=='check':print(seal(),seed().hex())
    else:
        need(mode in ('newfour','all32'),'mode')
        dst=Path(sys.argv[2]);dst.mkdir(mode=0o700)
        write(dst,cases(mode))
