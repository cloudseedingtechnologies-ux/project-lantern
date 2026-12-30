"""Use check, relay4 or relay32 in offline replay. No repeat draws."""
from pathlib import Path
import sys,json,os,runpy,datetime
H=Path(__file__).resolve().parent;N=H.parent;D=N.parent
sys.path.insert(0,str(N/'duplex'))
import pin_duo
from export import need,write,digest
PANEL={'generate.py':'5b2c504cd02f3d1d361c8c2de691a3a7ce9f350732c7782addfc76de7bd66881',
       'data.json':'c23ed7dc520abe347dc1bb5ed1fbf96242e1bffd5a76958a96afac61fecc1902'}
def pins():
    need(pin_duo.seal()=='079d4be5ba1a2b8324b4354d00739367bccbb3ea1a832d19bc31cca5f20478ff','parent')
    need(pin_duo.seed().hex()=='2e017e197bc8fc9b77af819a143e9d054ed67655c45d6d87cc461a53e4833bed','draw')
    names=[H/x for x in ('factor.py','kernels.py','relay.py','evaluate.py','matched.py','PROTOCOL.md','SPEC.md','pin_factor.py')]
    for k,v in PANEL.items():
        p=N/'relay_panel'/k
        need(digest(p.read_bytes())==v and not p.is_symlink(),'panel pin')
        names.append(p)
    names.extend([N/k for k in ('duplex/lock.json','duplex/draw.json','duplex/grade_duo.py','duplex/timing.py',
        'factor_review/factor_ref.py','slim_constants/compact.py','paired/beam.py','paired/finite.py','mirror/mirror.py')])
    return {**pin_duo.pins(),**{p.relative_to(D).as_posix():digest(p.read_bytes())for p in names}}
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
    source=runpy.run_path(str(N/'relay_panel/generate.py'))
    items=list(source['cases'](token))
    need(len(items)==len({s[0]for s in items})==48,'stream count')
    for n,cat,raw,q in items:
        q=tuple(q)
        need(type(n)is str and n.isascii()and type(cat)is str and len(raw)==20480,'raw')
        need(len(q)==len(set(q))==4 and all(type(j)is int and 1<=abs(j)<=16 for j in q),'queries')
        if panel=='relay32':q+=tuple(j for j in range(-16,17)if j and j not in q)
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
        need(mode in ('relay4','relay32'),'mode')
        dst=Path(sys.argv[2]);dst.mkdir(mode=0o700)
        write(dst,cases(mode))
