"""Use check or side32 in replay."""
from pathlib import Path
import sys,json,os,datetime,runpy
H=Path(__file__).resolve().parent;N=H.parent;D=N.parent
sys.path.insert(0,str(N/'factor'))
import pin_factor
from export import need,write,digest
PANEL={'generate.py':'5ce6c5371d46ade6136b1d2f1de6986f16093b8de6686d4750bf29209f18612b',
       'data.json':'2c973e80de7463f1f84cac1c85852e1a9754f647062abaddf1e17bbe5e0f4e71'}
def pins():
    need(pin_factor.seal()=='9f2839b83b31cf59a6de841525ed484bf3b7be5df459127d39a1069162612f72','parent')
    need(pin_factor.seed().hex()=='a238e17611a3133813d58888a53d8fdfd0ec3d317c313470a7cd4f2c86f585e2','draw')
    names=[H/x for x in ('pin_side.py','side.py','SPEC.md','PROTOCOL.md','grade_side.py')]
    for k,v in PANEL.items():
        p=N/'side_panel'/k
        need(digest(p.read_bytes())==v and not p.is_symlink(),'panel pin')
        names.append(p)
    names.extend([N/k for k in ('factor/lock.json','factor/draw.json','side_review/side_ref.py')])
    return {**pin_factor.pins(),**{p.relative_to(D).as_posix():digest(p.read_bytes())for p in names}}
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
    source=runpy.run_path(str(N/'side_panel/generate.py'))
    items=list(source['cases'](token))
    need(len(items)==len({s[0]for s in items})==32,'stream count')
    for n,cat,raw,q in items:
        q=tuple(q)
        need(type(n)is str and n.isascii()and type(cat)is str and len(raw)==20480,'raw')
        need(len(q)==len(set(q))==4 and all(type(j)is int and 1<=abs(j)<=16 for j in q),'queries')
        if panel=='side32':q+=tuple(j for j in range(-16,17)if j and j not in q)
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
        need(mode=='side32','mode')
        dst=Path(sys.argv[2]);dst.mkdir(mode=0o700)
        write(dst,cases(mode))
