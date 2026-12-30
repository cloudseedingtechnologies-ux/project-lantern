"""Bind the two final candidate options prior to opening the independently designed stress pair."""
import sys,json,datetime,hashlib,runpy,os
from pathlib import Path
H=Path(__file__).resolve().parent
N=H.parent
sys.path.insert(0,str(N/'trim_s'))
import freeze
from freeze import export,need,sha
APEX='14c173d1e2f36d1abc2a79059a0c4ed4cca4d9d355369de009eb3ef1f4a637ee'
def pins():
    freeze.seed()
    x={k:sha(N/k)for k in ('trim_s/draw.json','trim_s/lock.json','reserve/stress.py','reserve/reader.py','reserve/SPEC.md',
        'marked_probe/apex/family.py','marked_probe/candidate.json','marked_probe/SHA256SUMS')}
    need(x['marked_probe/apex/family.py']==APEX and x['marked_probe/SHA256SUMS']=='a2f28942d9d339a3f6b765f4d0ea1257cd708113bbd3b8b55be10bbcb913356e','trial')
    return x
def checked():
    p=H/'lock.json'
    need(json.loads(p.read_bytes())['pins']==pins(),'inputs')
    return sha(p)
def cases():
    values=list(runpy.run_path(str(N/'marked_probe/apex/family.py'))['cases']())
    need(len(set(values))==len(values)==2,'pair')
    for j,x in enumerate(values):yield 'apex','apex'+str(j),'apex',7,x,tuple(q for q in range(-16,17) if q),32
if __name__=='__main__':
    os.umask(0o077)
    op=sys.argv[1]
    if op=='lock':
        note=dict(pins=pins(),criterion='All 64 requests, 18 originals and Trim32, both S schedules, Extra338 and Reserve. Record lost answers, exclusions, impossible cases, unverified votes and cost. No score filtering. New independent verification code after freeze. No reroll.',
            utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        with (H/'lock.json').open('x')as f:json.dump(note,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
    print(checked())
    if op not in ('check','lock'):
        p=Path(op);p.mkdir(mode=0o700)
        export.write(p,cases())
