"""Deterministic addendum replay with a new destination, standard library only.
Example: python3 -IBS verify.py ../Lantern-Desktop-Seven-Bins-v1.0.0 ../rerun --full
"""
from pathlib import Path
import sys,subprocess,os,json,hashlib,argparse,platform
os.umask(0o077)
HERE=Path(__file__).resolve().parent
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def put(p,b):
    with p.open('xb') as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    need(p.read_bytes()==b,'reread')
def read(p):return json.loads(p.read_bytes())
def inventory(root):
    need(root.is_dir() and not any(p.is_symlink() for p in root.rglob('*')),'unsafe root')
    m=root/'SHA256SUMS'
    pairs=[s.split('  ',1) for s in m.read_text().splitlines()]
    actual={p.relative_to(root).as_posix():sha(p) for p in root.rglob('*') if p.is_file() and p!=m}
    need(len(pairs)==len(actual) and {k:h for h,k in pairs}==actual,'inventory '+root.name)
    return dict(count=len(actual),manifest_sha256=sha(m))

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('base',type=Path)
    a.add_argument('new',type=Path)
    a.add_argument('--full',action='store_true')
    a.add_argument('--history',type=Path,help='add all-history tests using a finished base --full output directory')
    cfg=a.parse_args()
    base=cfg.base.resolve()
    out=cfg.new.resolve()
    need(not out.exists() and out.parent.is_dir() and not any(out.is_relative_to(z) for z in (HERE,base)),'new sibling required')
    parent=inventory(base)
    need(parent['manifest_sha256']=='31835e96eb9ed44f665c82953f0bfaf1b3e7837d137623029978fdcd5166ed8d','base version')
    here=inventory(HERE)
    env=dict(os.environ,CUDA_VISIBLE_DEVICES='-1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    if hasattr(os,'sched_setaffinity'):
        os.sched_setaffinity(0,[min(os.sched_getaffinity(0))])
    out.mkdir(mode=0o700)
    steps={}
    def job(name,expect,*args):
        subject=HERE/'contact' if name=='kernel-review/verify' else base
        if name.startswith('rank-audit/'):subject=HERE/'rank/range.json'
        stem=name.replace('/','-')
        p=subprocess.run([sys.executable,'-IBS',str(HERE/(name+'.py')),str(subject),*map(str,args)],
                         env=env,cwd=HERE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        emitted=out/(stem+'.json')
        put(emitted,p.stdout)
        if p.stderr:put(out/(stem+'.err'),p.stderr)
        need(p.returncode==0,'error in '+name)
        if expect:need(p.stdout==(HERE/expect).read_bytes(),'different output '+name)
        if name=='kernel-review/verify':
            rec=read(emitted)
            old=read(HERE/'kernel-review/review.json')
            for d in (rec,old):
                for field in ('python','cpu_affinity_count'):d.pop(field)
            need(rec==old,'polynomial sign controls')
        steps[name]=sha(emitted)
        print('PASS',name,flush=True)
    job('check','paired.json')
    job('verify_math','math.json')
    job('contact/check_shapes','contact/shapes.json')
    job('contact/controls','contact/controls.json')
    job('contact/square_check','contact/square.json')
    job('contact/kernel_check','contact/kernel.json')
    job('kernel-review/verify',None)
    job('rank-audit/verify','rank-audit/audit.json')
    job('rank-audit/determinants','rank-audit/determinants.json')
    job('rank/exercise','rank/exercise.json')
    job('contact/f_check','contact/f_check.json')
    job('contact/pairs','contact/pairs.json')
    if cfg.full:
        job('inspect_edges',None,out/'records')
        need(read(out/'inspect_edges.json')==read(HERE/'records/summary.json'),'edge report')
        expected={f.name:sha(f) for f in (HERE/'records').iterdir()}
        actual={f.name:sha(f) for f in (out/'records').iterdir()}
        need(actual==expected,'probe artifacts')
        job('step','step.json')
        job('matched','matched-check.json','--check-only')
        job('refine','refined.json')
        job('regions','loose.json')
        job('rank/swap','rank/swap.json')
        job('rank/range','rank/range.json')
        for test in ('audit','compare','pressure'):
            job('contact/'+test,'contact/'+test+'.json')
        job('panel/run','panel/draw.json',out/'F')
        expected={f.name:sha(f) for f in (HERE/'panel/results').iterdir()}
        actual={f.name:sha(f) for f in (out/'F').iterdir() if f.is_file()}
        need(actual==expected,'panel F replays, inputs, raw, truth and matrix')
    if cfg.history:
        for name in ('history','history_lanes','history_kernel'):
            job('contact/'+name,'contact/'+name+'.json',cfg.history.resolve())
    for label in ['12','13']:
        m=read(HERE/('matched'+label+'.json'))
        need(m['checked']==read(HERE/'matched-check.json') and m['script']==sha(HERE/'matched.py'),'matched source')
        c=read(HERE/('cost'+label+'.json'))
        need(c['script']==sha(HERE/'cost.py') and c['python']==m['python'],'cost source')
        t=read(HERE/('contact/cpu'+label+'.json'))
        need(t['script']==sha(HERE/'contact/time_kernel.py') and t['python']==m['python'],'kernel timing source')
    need(here==inventory(HERE) and parent==inventory(base),'source changed')
    result=dict(status='PASS',python=platform.python_version(),scope='full' if cfg.full else 'focused',
                parent=parent,addendum=here,history=bool(cfg.history),stages=steps,performance='record identity only, measured times vary')
    put(out/'RECEIPT.json',(json.dumps(result,indent=2,sort_keys=True)+'\n').encode())
    print('PASS',len(steps),'stages,',here['count'],'files in supplement')
if __name__=='__main__':main()
