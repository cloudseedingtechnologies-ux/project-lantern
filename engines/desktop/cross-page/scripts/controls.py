"""Replay the short independent controls without writing in source folders."""
import hashlib,json,os,subprocess,sys,shutil,tempfile,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
tests=[
    ('ridge/shifted.py','evidence/shifted.json'),
    ('alias_review/verify.py','alias_review/independent.json'),
    ('ridge_math/check.py','ridge_math/results.json'),
    ('ridge_challenge/structural.py','ridge_challenge/evidence.txt'),
    ('plus_math/proof.py','plus_math/proof.json'),
    ('band_math/check.py','band_math/check.json'),
    ('plus_review/checks.py','plus_review/results.json'),
    ('band_review_v2/checks.py','band_review_v2/results.json'),
    ('precision_challenge/structural.py','precision_challenge/evidence.txt'),
    ('band_challenge/structural.py','band_challenge/evidence.txt'),
    ('quartz_math/limits.py','quartz_math/limits.json'),
    ('quartz_review/checks.py','quartz_review/results.json'),
    ('rays/margins.py','evidence/bank-margin.json'),
    ('packing_review/count.py','packing_review/counts.json'),
    ('plane_storage/check.py','plane_storage/checks.json'),
    ('lift_review/check.py','lift_review/results.json'),
    ('stamp_review/checks.py','stamp_review/results.json'),
    ('codec_review/audit.py','codec_review/synthetic.json'),
    ('codec_review/boundary.py','evidence/boundary.txt'),
    ('proof_review/margins.py','proof_review/results.json'),
    ('bank_boundary/prove.py','bank_boundary/proof.json'),
    ('bank_boundary/check_bank.py','bank_boundary/bank.json'),
    ('audit2/test_review.py','audit2/public.json'),
    ('audit/check.py','audit/verified.json')
]
def per_cpu():
    use=sorted(os.sched_getaffinity(0))
    core=1 if 1 in use else use[0]
    paths={}
    if core!=1:
        # Change only CPU labels in a new working copy when the original CPU index is unavailable.
        for folder in ('plane_storage','bank_boundary'):
            dest=Path(tempfile.mkdtemp(dir=ROOT,prefix='replay_cpu_'))
            for p in (ROOT/folder).iterdir():
                if not p.is_file():continue
                data=p.read_bytes()
                if p.suffix=='.py':
                    data=re.sub(rb'assert os.sched_getaffinity\(0\) *== *\{1\}',b'assert os.sched_getaffinity(0)=={'+str(core).encode()+b'}',data)
                with (dest/p.name).open('xb')as f:f.write(data)
                paths[folder+'/'+p.name]=str(dest/p.name)
        print('Diagnostic CPU index adjusted in separate copies to',core,flush=True)
    return core,paths
def run(long=True):
    core,paths=per_cpu()
    for src,output in tests:
        if not long and src in ('audit/check.py','audit2/test_review.py'):continue
        cmd=[sys.executable,'-IBS',paths.get(src,src)]
        if src.split('/')[0]in ('plane_storage','bank_boundary'):
            cmd=[sys.executable,'-IBS','-c','import os,sys;os.sched_setaffinity(0,{'+str(core)+'});os.execv(sys.executable,sys.argv[1:])',*cmd]
        res=subprocess.run(cmd,cwd=ROOT,capture_output=True)
        if src.endswith('/structural.py') and res.returncode==0:
            if res.stdout.splitlines()[1:]!=(ROOT/output).read_bytes().splitlines()[1:]:raise ValueError(src)
            print('OK',src,'public generator certificate (host line excluded)',flush=True)
            continue
        if src in ('plus_math/proof.py','quartz_math/limits.py','band_math/check.py','alias_review/verify.py') and res.returncode==0:
            q=json.loads(res.stdout);expect=json.loads((ROOT/output).read_bytes())
            for record in (q,expect):record.pop('runtime')
            if q!=expect:raise ValueError('inequality mismatch '+src)
            print('OK',src,'numerical fields',q.get('total',q.get('check_count',q.get('total_checks'))),flush=True)
            continue
        if res.returncode or res.stdout!=(ROOT/output).read_bytes():
            print(res.stderr.decode()[-1200:],flush=True)
            line=next(((i,a,b)for i,(a,b)in enumerate(zip(res.stdout.splitlines(),(ROOT/output).read_bytes().splitlines())) if a!=b),None)
            raise ValueError((src,output,'replay mismatch',res.returncode,str(line)[:260]))
        print('OK',src,output,hashlib.sha256(res.stdout).hexdigest(),flush=True)
if __name__=='__main__':run('--short'not in sys.argv)
