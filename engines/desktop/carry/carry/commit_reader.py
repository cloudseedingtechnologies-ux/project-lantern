"""One draw after matching independent design and reader files. Use check on replay."""
from pathlib import Path
from datetime import datetime, timezone
from hashlib import sha256
import json,sys,os,runpy
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PRODUCER='b38e26d33baec47204521acc9de855017baad3f5ca7cb95037ae0fdf47de99ae'
INVENTORY='e8063e4358ff6d4fe2cca0afaceaf40755c0dce50d20b89359b271ed645de61e'
STREAMS=6
def now():return datetime.now(timezone.utc).isoformat()
def need(v,why):
    if not v:raise ValueError(why)
def digest(p):return sha256(p.read_bytes()).hexdigest()
def pins():
    earlier=runpy.run_path(str(ROOT/'halo/binding.py'))
    earlier['seed']()
    files=['halo/lock.json','halo/draw.json','carry_challenge/generator.py','carry_challenge/SHA256SUMS']
    files+=['carry/'+n for n in ('centers672.py','reader_v1.py','trial.py','bill.py','control_run.py','PROTOCOL.md',
                                   'timing.py','commit_reader.py','adjudicate.py','pilot.py')]
    files+=['carry_review/verify.py','carry_review/checks.py','carry_math/check.py','carry_math/REVIEW.md',
           'carry_math/SHA256SUMS','carry_review/SHA256SUMS','halo_review/checks.py']
    h={s:digest(ROOT/s)for s in sorted(files)}
    need(h['halo/lock.json']=='469bb5c59ea90b8fe74ce412c2b6980abc02666ef0f311d80477f7defb3fc692','earlier')
    need(h['carry_challenge/generator.py']==PRODUCER and h['carry_challenge/SHA256SUMS']==INVENTORY,'design pins')
    return dict(files=h,parent=earlier['PARENT'],primary='Carry',base='Prism',streams=STREAMS)
def put(fn,ob):
    with (HERE/fn).open('x')as f:
        json.dump(ob,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
def bound():
    p=HERE/'lock.json'
    need(json.loads(p.read_bytes())['inputs']==pins(),'source mismatch')
    return digest(p)
def seed():
    d=json.loads((HERE/'draw.json').read_bytes())
    need(d['lock']==bound()and len(d['hex'])==64 and len(bytes.fromhex(d['hex']))==32,'seed')
    return bytes.fromhex(d['hex'])
if __name__=='__main__':
    os.umask(0o077)
    need(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,'-IBS')
    arg=sys.argv[1]
    if arg=='freeze':put('lock.json',dict(utc=now(),inputs=pins()))
    elif arg=='draw':
        need(not(HERE/'draw.json').exists(),'already drawn')
        q=bound()
        put('draw.json',dict(utc=now(),lock=q,hex=os.urandom(32).hex()))
    elif arg!='check':raise ValueError('action')
    print(bound())
    if arg!='freeze':print(seed().hex())
