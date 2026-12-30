"""Optional original-412 CPU capture into an absent directory. Never edits or patches the router."""
import json,os,platform,struct,sys,subprocess,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from sources import inventory,CARBON
import reference as R
from reference import need,sha
import crosscheck

def pinned(name):
    for row in (ROOT/'frozen'/name).read_text('ascii').splitlines():
        h,k=row.split('  ',1)
        need(sha((ROOT/k).read_bytes())==h,'frozen input '+k)
def preflight():
    pinned('REFERENCE.sha256')
    pinned('CHECKER.sha256')
    expected=json.loads((ROOT/'input-verification.json').read_bytes())[CARBON]
    need(inventory(ROOT/'evidence'/CARBON)==expected,'412 identity')
    need(R.freeze()==(ROOT/'frozen/reference.jsonl').read_bytes(),'fixture file')
    need(crosscheck.run()==json.loads((ROOT/'frozen/independent.json').read_bytes()),'second reference')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def start(work):
    os.umask(0o077)
    preflight()
    work.mkdir(mode=0o700,parents=False,exist_ok=False)
    at=utc()
    src=work/'carbon'
    meta=inventory(ROOT/'evidence'/CARBON,src)
    srcbytes=(ROOT/'probe.cpp').read_bytes()
    (src/'probe.cpp').write_bytes(srcbytes)
    specs=list(R.specs())
    with (work/'inputs.dat').open('xb') as f:
        f.write(struct.pack('<I',len(specs)))
        for s in specs:f.write(R.tensor(s))
    flags=['g++','-std=c++23','-O3','-ffp-contract=off','-fno-fast-math','probe.cpp','-o','probe']
    info=dict(started=at,python=platform.python_version(),machine=platform.machine(),
        compiler=subprocess.check_output(['g++','--version'],text=True).splitlines()[0],
        compile=flags,command='./probe < ../inputs.dat > ../raw.txt',working_directory='carbon',
        environment='single process, CPU only, no timing scope',seed=None,archive=meta['sha256'],
        header_sha256={k:h for k,h in meta['members_sha256'].items() if k.endswith('.hpp')},
        observer_sha256=sha(srcbytes),fixtures=len(specs),calls=len(specs)*6,
        tau_binary64_hex=(0.1).hex(),referee_tau='1/10',input_stream_sha256=sha((work/'inputs.dat').read_bytes()),
        checker_pin=sha((ROOT/'frozen/CHECKER.sha256').read_bytes()),
        reference_pin=sha((ROOT/'frozen/REFERENCE.sha256').read_bytes()))
    (work/'start.json').write_bytes(R.line(info))
    env={**os.environ,'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1',
         'TMPDIR':str(work.resolve())}
    with (work/'build.log').open('xb') as f:
        subprocess.run(flags,check=True,cwd=src,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=300)
    for name,h in info['header_sha256'].items():need(sha((src/name).read_bytes())==h,name)
    need((src/'probe.cpp').read_bytes()==srcbytes,'probe disagreement')
    info['executable_sha256']=sha((src/'probe').read_bytes())
    info['run_utc']=utc()
    with (work/'inputs.dat').open('rb') as fin,(work/'raw.txt').open('xb') as fout,(work/'run.log').open('xb') as err:
        subprocess.run(['./probe'],cwd=src,env=env,check=True,stdin=fin,stdout=fout,stderr=err,timeout=1800)
    info.update(finished=utc(),raw_sha256=sha((work/'raw.txt').read_bytes()),exit_code=0,process_count=1)
    (work/'capture.json').write_bytes(R.line(info))
    print('raw.txt',info['raw_sha256'],flush=True)
    if (ROOT/'evidence/raw.txt').exists():
        need(info['raw_sha256']==sha((ROOT/'evidence/raw.txt').read_bytes()),'raw observations differ, retain both')
        print('All captured bytes agree with the sealed run.')
if __name__=='__main__':
    need(len(sys.argv)==2,'usage: python3 -IBS capture.py NEW_DIRECTORY')
    start(Path(sys.argv[1]).resolve())
