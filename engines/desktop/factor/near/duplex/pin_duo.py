"""Offline replay modes check, sealed4 and sealed32 never generate randomness."""
from pathlib import Path
import sys,json,os,hashlib,runpy,datetime
H=Path(__file__).resolve().parent;N=H.parent;D=N.parent
sys.path.insert(0,str(N/'refill'))
import pin
from export import need,write,digest
PANEL={'generate.py':'2b8aabc6a0157a3e27c865093a9985720281dfa055a8c57f98b148589e549615',
       'data.json':'78cd74ef4a30fb36ad48424576b9a4cce148f7e7734cbd6264ce91a6cb6d580a'}
def pins():
    need(pin.seal()=='f5e3cd9af5103a6d54fdde8b5c43afc71f2f591d91740dd1bbc2466e62890aac','parent')
    need(pin.seed().hex()=='656859f04a136ed827a6f1f18ab6f1400b42387525bd1f04c46b5369bab8f473','parent draw')
    names=[H/x for x in ('reader_duo.py','PROTOCOL.md','SPEC.md','pin_duo.py')]
    for k,v in PANEL.items():
        p=N/'duplex_panel'/k
        need(digest(p.read_bytes())==v and not p.is_symlink(),'panel pin')
        names.append(p)
    names.extend([N/k for k in ('refill/lock.json','refill/draw.json','refill/compare.py','refill/qualify.py',
        'refill_price/bounds.py','duplex_review/duplex_ref.py','peak_review/peak_ref.py','price_audit/recount.py',
        'paired/port.py','paired/legacy.py','paired/joint.py','trim/grade.py','trim_s/slim.py')])
    return {**pin.pins(),**{p.relative_to(D).as_posix():digest(p.read_bytes())for p in names}}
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
    source=runpy.run_path(str(N/'duplex_panel/generate.py'))
    items=list(source['cases'](token))
    need(len(items)==len({s[0]for s in items})==48,'stream count')
    for n,cat,raw,q in items:
        q=tuple(q)
        need(type(n)is str and n.isascii()and type(cat)is str and len(raw)==20480,'raw')
        need(len(q)==len(set(q))==4 and all(type(j)is int and 1<=abs(j)<=16 for j in q),'queries')
        if panel=='sealed32':q+=tuple(j for j in range(-16,17)if j and j not in q)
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
        need(mode in ('sealed4','sealed32'),'mode')
        dst=Path(sys.argv[2]);dst.mkdir(mode=0o700)
        write(dst,cases(mode))
