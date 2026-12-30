"""Offline fresh replay. Run after checking the ZIP digest and SHA256SUMS."""
from pathlib import Path
import argparse,csv,hashlib,json,os,shutil,subprocess,sys,tempfile
if not __debug__:raise SystemExit('enable assertions')
R=Path(__file__).resolve().parent
def check_manifest():
    lines=(R/'SHA256SUMS').read_text().splitlines()
    entries={line[66:]:line[:64] for line in lines}
    assert all(line[64:66]=='  ' for line in lines) and len(entries)==len(lines)
    assert not any(p.is_symlink() for p in R.rglob('*'))
    actual={p.relative_to(R).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in R.rglob('*') if p.is_file() and p!=R/'SHA256SUMS'}
    assert actual==entries,sorted(set(actual.items())^set(entries.items()))[:3]
    print('Verified exact package inventory',len(actual),flush=True)
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--arithmetic',action='store_true',help='Also replay the C++ cancellation drivers')
ap.add_argument('--ledger',action='store_true',help='Also rebuild the 23 Carbon ledgers, requires NumPy and --arithmetic')
ap.add_argument('--out',type=Path,help='new empty path outside the package, otherwise fresh storage in TMPDIR')
opt=ap.parse_args()
if opt.ledger and not opt.arithmetic:ap.error('--ledger requires --arithmetic')
check_manifest()
if opt.out:
    work=opt.out.resolve()
    assert not work.is_relative_to(R)
    work.mkdir(mode=0o700)
else:work=Path(tempfile.mkdtemp(prefix='lantern-replay-')).resolve()
print('Preserving scratch in',work,'Python',sys.version.split()[0],flush=True)
env=dict(os.environ,HOME=str(work),TMPDIR=str(work),OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PATH=str(Path(sys.executable).parent)+os.pathsep+os.environ.get('PATH',''))
def cmd(*args,at=work,stdout=None,code=0):
    run=subprocess.run(args,cwd=at,env=env,stdout=subprocess.PIPE if stdout else None)
    if stdout:stdout.write_bytes(run.stdout)
    if run.returncode!=code:raise RuntimeError((args,run.returncode,'expected',code))
def py(script,*args,**kwargs):cmd(sys.executable,'-IBS',script,*args,**kwargs)
def eq(a,b):assert a.read_bytes()==b.read_bytes(),(a,b)
def js(p):return json.loads(p.read_bytes())
E=R/'evidence';F=R/'fixtures';A=R/'auditor'
review=work/'review'
py(R/'inspect_input.py',review,stdout=work/'sources.json')
eq(work/'sources.json',E/'sources-verified.json')
py(R/'research/frozen.py',work/'v71')
for f in ('frozen.json','track3.csv'):eq(work/'v71'/f,E/'aggregate'/f)
py(R/'research/dashboard.py',work/'dashboard.html')
eq(work/'dashboard.html',R/'dashboard.html')
rep=review/'replay/Lantern_V71_Independent_Replay'
sup=review/'scoring/payload'
py(rep/'compare.py',stdout=work/'ledger.csv')
eq(work/'ledger.csv',E/'ledger_comparison.csv')
py(sup/'check.py',at=sup,stdout=work/'exact.json')
assert js(work/'exact.json')==js(E/'score-check.json')
for i in (E/'fresh-ledger').glob('*.json'):assert js(i)==js(rep/'ledger'/i.name)
assert len(list((E/'fresh-ledger').glob('*.json')))==23
py(R/'research/check_decisions.py')
py(A/'exercise.py',work/'tests')
def tree(d):return {i.relative_to(d) for i in d.rglob('*') if i.is_file()}
assert tree(F)==tree(work/'tests')
for i in tree(F):
    if i.name=='result.json':assert js(F/i)==js(work/'tests'/i),i
    else:eq(F/i,work/'tests'/i)
print('All fixtures regenerated and decisions reproduced.',flush=True)
# Exercise the standalone adapter, detached plan pin, and the 0,1,2 exit states.
tool=A/'lantern.py'
v=F/'valid'
raw=work/'nested';raw.mkdir()
for name in ('plan.json','witness.jsonl','runs.jsonl'):shutil.copyfile(v/name,raw/name)
with (v/'events.jsonl').open() as src,(raw/'events.jsonl').open('x') as dst:
    for line in src:
        x=json.loads(line)
        x['timing']={k:x.pop(k) for k in ['arrival_ns','start_ns','finish_ns','spans']}
        x['traffic']={'K_bytes':x.pop('K_bytes')}
        x['verification']={'correctness_status':x.pop('correctness_status')}
        print(json.dumps(x),file=dst)
py(tool,'pin',raw,'--plan-sha256',js(v/'observer-pins.json')['plan.json'],'--out',work/'pins.json')
eq(work/'pins.json',v/'observer-pins.json')
py(tool,'export',raw,'--out',work/'export')
eq(work/'export/checksums.json',v/'checksums.json')
py(tool,'audit',work/'export','--pins',work/'pins.json','--out',work/'good.json')
assert js(work/'good.json')==js(v/'result.json')
for case,exit_code in [('too_few',1),('queue_cut',2)]:
    py(tool,'audit',F/case,'--pins',F/case/'observer-pins.json','--out',work/(case+'.json'),code=exit_code)
    assert js(work/(case+'.json'))==js(F/case/'result.json')
with (work/'export/events.jsonl').open('ab') as h:h.write(b' ')
py(tool,'audit',work/'export','--pins',work/'pins.json','--out',work/'broken.json',code=2)
assert js(work/'broken.json')['reason']=='transport/inventory digest'
if opt.arithmetic:
    cmd('bash','replay.sh',at=rep,stdout=work/'arithmetic.log')
    build,=rep.glob('replay.????????')
    for name in ('carbon.csv','cobalt.csv'):eq(build/name,E/name)
    print('All 56 driver rows reproduced, including incorrect results.',flush=True)
    if opt.ledger:
        inputs=sup/'ledger_inputs'
        held,=inputs.glob('399*.py')
        cmd(sys.executable,'-IB',rep/'ledger.py',build/'carbon-test',inputs/'inputs.npz',held,work/'ledger',*map(str,range(9)),'hint','sc12','sc-30',at=rep,stdout=work/'ledger.log')
        py(rep/'compare.py',work/'ledger',stdout=work/'fresh.csv')
        eq(work/'fresh.csv',E/'fresh.csv')
        assert tree(work/'ledger')==tree(E/'fresh-ledger')
        for i in tree(work/'ledger'):assert js(work/'ledger'/i)==js(E/'fresh-ledger'/i)
        print('Fresh 23-file ledger matched.',flush=True)
check_manifest()
print('PASS. Benchmarks and other hardware workloads were not run.')
