"""Bind the independent generator and both academic codebases before drawing."""
from datetime import datetime,timezone
from pathlib import Path
import json,os,sys,hashlib,runpy
D=Path(__file__).resolve().parent
ROOT=D.parents[1]
PIN1='461a982f37ee4c821972da7ec9c04231eddc91950d486f30d5dec02c3ad8e5db'
PIN2='2f1c5262b0259aef69ef6af105234341b86d1ee4cbd54b3d6ab2e823a5eb2186'
ZIP='449943d29f5855ff11699305eab4d4b78a0ad7d7393eb531cf2fc34d09181946'
def need(v,why):
    if not v:raise ValueError(why)
def digest(p):
    need(p.is_file()and not p.is_symlink()and p.resolve().is_relative_to(ROOT),'file')
    return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat()
def inputs():
    runpy.run_path(str(ROOT/'study/freeze.py'))['check']()
    files=['freeze.json','seed.json','study/intake.py','halo/arithmetic.py']
    files+=['near/'+x for x in (
        'source/Lantern_v2_4_Near_Keys.zip','source/Lantern_v2_4_Near_Keys.zip.sha256','upstream/SHA256SUMS',
        'scalar_trial/generator.py','scalar_trial/SHA256SUMS','parent/MANIFEST.rc1','parent/prospective.csv.xz',
        'parent/development.csv.xz','finite_audit/verify.py','finite_audit/adaptive.py','finite_audit/test_verify.py',
        'finite_audit/edge_witness.py','finite_audit/test_adaptive.py','lens_audit/fixture.py','lens_audit/lens_ref.py','lens_audit/lens_edge.py','beam_audit/beam_ref.py',
        'port_audit/port_ref.py','port_audit/nearest_pair.py')]
    files+=['near/paired/'+f+'.py'for f in
           'agreement bench export control direct_ref finite fold lens beam port swift legacy joint roster regressions'.split()]
    files+=['near/paired/'+f+'.md'for f in ('PROTOCOL','LENS','BEAM','ROUND','PORT')]
    refs={f:digest(ROOT/f)for f in sorted(files)}
    need(refs['near/scalar_trial/generator.py']==PIN1 and refs['near/scalar_trial/SHA256SUMS']==PIN2,'challenger')
    need(refs['near/source/Lantern_v2_4_Near_Keys.zip']==ZIP and refs['near/upstream/SHA256SUMS']==
       'eafe60bc95d418e8328de659eb4004fb4ef6b5ec294cafce30a5cb309141eebc','near pin')
    for line in (ROOT/'near/upstream/SHA256SUMS').read_text().splitlines():
        need(digest(ROOT/'near/upstream'/line[66:])==line[:64],'near input')
    need(refs['freeze.json']=='8422558afaa6449051e788547411c50b027baed91b70d12a0a1178135bd58680','previous')
    return dict(files=refs,primary='Port32',comparison=['Astra13','Local13','MixU'],streams=64,queries=256)
def put(name,v):
    with (D/name).open('x')as f:
        json.dump(v,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
def bound():
    lock=D/'lock.json'
    need(json.loads(lock.read_bytes())['inputs']==inputs(),'changed')
    return digest(lock)
def seed():
    d=json.loads((D/'draw.json').read_bytes())
    need(d['lock']==bound()and len(bytes.fromhex(d['seed']))==32 and len(d['seed'])==64,'bad draw')
    return bytes.fromhex(d['seed'])
if __name__=='__main__':
    os.umask(0o077)
    need(__debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode,'-IBS')
    arg=sys.argv[1]
    if arg=='freeze':put('lock.json',dict(utc=now(),inputs=inputs()))
    elif arg=='draw':
        need(not(D/'draw.json').exists(),'already drawn')
        pin=bound()
        put('draw.json',dict(utc=now(),lock=pin,seed=os.urandom(32).hex()))
    elif arg!='check':raise ValueError('mode')
    print(bound())
    if arg!='freeze':print(seed().hex())
