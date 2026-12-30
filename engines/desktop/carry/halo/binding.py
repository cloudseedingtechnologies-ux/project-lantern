"""Single-draw protocol. For replay use check. Never replace earlier evidence."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime,timezone
import sys,os,json,runpy
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
PRODUCER='48e13144b050422f2903aabbcb4cb451163e7f6d88e894bf8b99adaa22f1e90f'
INVENTORY='5b058301df1470c2e3363d20d008f053e3ee9d75278c4e8fa1f76757efc354e0'
PARENT='ad75767c859eb8a64d2a9b66ca409ebd64f8ce7882ba62c815b03c2978bbe601'
def now():return datetime.now(timezone.utc).isoformat()
def need(b,s):
    if not b:raise ValueError(s)
def digest(p):return sha256(p.read_bytes()).hexdigest()
def pins():
    reader=runpy.run_path(str(ROOT/'direction/campaign.py'))
    reader['seed']()
    items=['halo/'+n for n in ('arithmetic.py','binding.py','collision.py','controls.py','guard.py',
        'guard_suite.py','line_kernel.py','panel.py','pilot.py','prices.py','prism.py','recheck_direction.py',
        'store.py','visit.py','witness.py','PROTOCOL.md')]
    items+=['halo_challenge/generator.py','halo_challenge/SHA256SUMS','direction/lock.json','direction/draw.json',
            'direction_challenge/verify.py','direction_challenge/calibrate.py']
    items+=[d+'/verify.py' for d in ('halo_review','prism_review','rayguard_review')]
    items+=[d+'/SHA256SUMS'for d in ('halo_review','prism_review','rayguard_review','halo_math')]
    h={k:digest(ROOT/k)for k in sorted(items)}
    need(h['halo_challenge/generator.py']==PRODUCER and h['halo_challenge/SHA256SUMS']==INVENTORY,'design integrity')
    need(h['direction/lock.json']=='e66629c8b2eaf7dc5638a1fab366edba290a56b9ef23acbf18b0dbafe3d92ee4','direction')
    return dict(files=h,parent=PARENT,primary='Prism',secondary='RayGuard')
def put(name,data):
    with (HERE/name).open('x')as f:
        json.dump(data,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
def bound():
    p=HERE/'lock.json'
    need(json.loads(p.read_text())['inputs']==pins(),'source mismatch')
    return digest(p)
def seed():
    data=json.loads((HERE/'draw.json').read_text())
    need(data['lock']==bound() and len(data['hex'])==64,'binding')
    return bytes.fromhex(data['hex'])
if __name__=='__main__':
    os.umask(0o077)
    need(sys.flags.isolated and sys.flags.no_site and __debug__,'-IBS')
    arg=sys.argv[1]
    if arg=='freeze':put('lock.json',dict(utc=now(),inputs=pins()))
    elif arg=='draw':
        need(not(HERE/'draw.json').exists(),'already recorded')
        p=bound()
        put('draw.json',dict(utc=now(),lock=p,hex=os.urandom(32).hex()))
    elif arg!='check':raise ValueError('action')
    print(bound())
    if arg!='freeze':print(seed().hex())
