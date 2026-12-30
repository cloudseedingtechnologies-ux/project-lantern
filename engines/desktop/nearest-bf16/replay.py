"""Offline integer replay for the private Nearest BF16 supplement.
python3 -IBS replay.py /path/to/Lantern-Desktop-Pair-Sums-v1.0.0 [--quick]
Check both external ZIP digests before extraction. No proposal dependencies here.
"""
import gzip,hashlib,json,os,sys,subprocess,tempfile
from pathlib import Path
from statistics import median
HERE=Path(__file__).resolve().parent
BASEPIN='794020f32f4815f6cfdfbecbd3b97333845bb29c2a9226c58cd8d013286551c8'
LOCK='1f79530f1d08af60d14766d3d89368437d7c035dccb838464853c5da7cc251c8'
SCANPIN='3b1ecf943b1c5406004014a21d3a8755c80ee08ad3bc5103ae749eced91d7ebc'

def need(b,msg):
    if not b:raise ValueError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def inventory(p,expected=None,cover=True):
    d=p.parent;b=p.read_bytes()
    if expected:need(sha(b)==expected,'wrong '+p.name)
    files=set()
    for line in b.decode().splitlines():
        h,name=line.split('  ',1);item=d/name
        need(name not in files and item.resolve().is_relative_to(d) and item.is_file()
             and not item.is_symlink() and sha(item.read_bytes())==h,'inventory '+name)
        files.add(name)
    if cover:
        entries=list(d.rglob('*'))
        need(not any(x.is_symlink() for x in entries) and
             {x.relative_to(d).as_posix() for x in entries if not x.is_dir()}==files|{p.name},
             'unexpected file, use a fresh extraction of '+d.name)
    return len(files)
def child(filepath,*args,match=None):
    out=subprocess.run([sys.executable,'-IBS',str(HERE/filepath),*map(str,args)],
                       cwd=HERE,stdout=subprocess.PIPE,check=True).stdout
    if match:need(out==(HERE/match).read_bytes(),'different '+match)
    print('PASS',filepath,match or out.decode().strip().splitlines()[0][:126],flush=True)
    return out
def read(p):return json.loads((HERE/p).read_bytes())

def measurements():
    # Check the arithmetic and every recorded result digest. Timings themselves are observations.
    timing=read('timing.json');log=timing['records']
    traces=list(map(json.loads,gzip.decompress((HERE/'fresh/calls.jsonl.gz').read_bytes()).splitlines()))[::2]
    methods=('wide','pair','raw')
    need(len(log)==216 and len(traces)==24,'timing coverage')
    for t,row in enumerate(log):
        turn,k=divmod(t,72);idx,stage=divmod(k,3)
        d=traces[idx];name=methods[(turn+idx+stage)%3]
        need(row['head']==d['stream'] and row['size']==row['head'][2] and
             (turn,stage,name)==(row['rotation'],row['stage'],row['method']),'benchmark pairing')
        data=d['baseline' if name=='wide' else 'outputs']
        result=[[x[k] for k in ('key','old_hex','original','hex')] for x in data]
        need(sha(json.dumps(result,separators=(',',':')).encode())==row['digest'],'benchmark outputs')
        need(row['total']==row['preparation']+row['answers']+row['qr'] and
             min(row[k] for k in ('preparation','answers','qr'))>=0,'timing')
    for n in (0,128,256,512):
        for m in methods:
            def cost(j,field):return sum(e[field] for e in log if e['rotation']==j and e['method']==m and (not n or e['size']==n))
            runs=[{k:cost(j,k) for k in ('total','preparation','answers','qr')} for j in range(3)]
            need(timing['summary'][str(n)][m]==dict(runs=runs,median_ns=median(q['total'] for q in runs)),'median')
    print('PASS 216 stream timings and output digests, three rotations',flush=True)

def replay(base,quick):
    need(sys.version_info>=(3,10) and not sys.flags.optimize,'use standard Python >=3.10 without -O')
    need(not base.is_relative_to(HERE) and not HERE.is_relative_to(base),'separate extractions')
    print('Python',sys.version.split()[0],' / file digests',inventory(HERE/'SHA256SUMS'),inventory(base/'SHA256SUMS',BASEPIN),
          inventory(HERE/'PANEL.sha256',LOCK,False),inventory(HERE/'prefixcheck/SHA256SUMS'),
          inventory(HERE/'SCAN.sha256',SCANPIN,False),flush=True)
    snapshot=HERE/'checkpoint-000010'
    if snapshot.exists():print('Checkpoint hashes',inventory(snapshot/'SHA256SUMS'),flush=True)
    with tempfile.TemporaryDirectory(prefix='lantern-proof-') as directory:
        t=Path(directory)
        child('optimal.py',base,match='prefix_bounds.json')
        child('prefixcheck/prefixcheck.py',base,'--nearest-jsonl',t/'new.jsonl',match='prefixcheck/results.json')
        need((t/'new.jsonl').read_bytes()==(HERE/'prefixcheck/nearest50.jsonl').read_bytes(),'vector bytes')
        child('prefixcheck/verify.py',base)
        child('score.py',match='comparison.json')
        child('score.py','--csv',match='matched.csv')
        child('nearest.py',base,'check','example/input.json','example/proof.json')
        child('fullscan.py',base,'check','example/input.json','example/resident.json')
        sample=read('example/proof.json')['rows']
        for route in ('resident','weighted','ordinary','direct'):
            p=t/(route+'.json')
            child('fullscan.py',base,route,'example/input.json',p)
            for a,b in zip(sample,json.loads(p.read_bytes())['results'],strict=True):
                need(a['status']==b['action'] and all(a[k]==b[k] for k in ('hex','original','old_hex')),'scan sample')
        child('controls.py',base,match='controls.json')
        measurements()
        for filename in ('scan_timing.json','scan_cold.json'):
            child('scan_test.py',base,'--measurements',filename)
        child('reuse.py',base,HERE/'reuse_pass','--measurements',HERE/'reuse_timing.json')
        if not quick:
            child('run.py',base,t/'first')
            for field in ('records.json','lock.json'):
                need((t/'first'/field).read_bytes()==(HERE/'trial01'/field).read_bytes(),'first trial '+field)
            child('audit.py',base,match='audit.json')
            child('panel.py',base,HERE/'fresh')
            child('grade_fresh.py',base,HERE/'fresh',match='fresh_scores.json')
            child('scan_test.py',base,match='scan_results.json')
            child('reuse.py',base,HERE/'reuse_pass')
            child('reuse_oracle.py',base,HERE/'reuse_pass',match='reuse_grades.json')
    print('PASS quick checks only' if quick else 'PASS full integer replay, 50 corrections, 288 order pairs and 1728 reuse calls')
if __name__=='__main__':
    if len(sys.argv) not in (2,3) or sys.argv[2:] not in ([],['--quick']):raise SystemExit(__doc__)
    os.umask(0o077)
    for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
    os.environ['CUDA_VISIBLE_DEVICES']='-1'
    replay(Path(sys.argv[1]).resolve(),bool(sys.argv[2:]))
