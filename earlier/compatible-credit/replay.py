"""Portable read-only checker for the mathematical expedition. See HANDOFF.md."""
import sys,os,hashlib,csv,time,json,argparse,subprocess,runpy,io
from pathlib import Path

def verify(pin):
    seen=set()
    for line in Path(pin).read_text().splitlines():
        h,k=line.split('  ',1);p=Path(k)
        if k in seen or p.name!=k or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:
            raise ValueError((pin,k))
        seen.add(k)
    print('Verified',pin,len(seen),flush=True)
def m(n):return runpy.run_path(n+'.py')
def match(k,s):
    if isinstance(s,str):s=s.encode()
    if Path(k).read_bytes()!=s:raise AssertionError(k)
def many(artifacts):
    for k,s in artifacts.items():match(k,s)
def quick(lean):
    many(m('fixtures')['build']())
    proof=m('proof')
    compact=m('compact')['compact']
    for dataset in ['original','blind']:
        P={p['id']:p for p in map(json.loads,open(dataset+'.jsonl'))}
        # Read existing certificates without consulting oracle labels.
        count=0
        for item in map(json.loads,open(dataset+'-proofs.jsonl')):
            if proof['verify'](P[item['id']],item['D'],iter(item['nodes']))>0:raise AssertionError(item['row'])
            count+=1
        scores=m('truth')['run'](dataset)[0]
        match(dataset+'-truth.jsonl',scores)
        many(proof['run'](dataset))
        for r in map(json.loads,open(dataset+'-nodes.jsonl')):
            ok,b,n,peak=compact(P[r['id']],r['D'])
            if ok!=(r['upper']<=0) or (ok and b!=r['upper']):raise AssertionError(r)
        print('Verified',dataset,count,'proofs, exact oracle and iterative replay',flush=True)
    match('controls.json',json.dumps(m('support')['controls'](),sort_keys=True,indent=2)+'\n')
    match('challenge.json',m('challenge')['run']())
    many(m('coordinates')['controls']())
    many(m('summarize')['run']())
    if lean:
        for k,args in [('lean.version',['--version']),('lean.log',['-j1','SixStars.lean'])]:
            stream=subprocess.run([lean,*args],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
            match(k,stream.stdout)
        print('Matched compiler version and 10 axiom reports',flush=True)
def extended():
    many(m('laplacian')['run']())
    match('pool.json',m('pool')['run']()[0])
    match('audit-pool.json',m('audit-pool')['audit']())
    print('Verified post-selection grouping and Laplacian checks.',flush=True)
    match('baseline.log',m('baseline')['main']())
    many(m('diagnostics')['run']())
    many(m('monotone')['run']())
    s=m('structured')
    if s['compact'](s['families']())!=json.load(open('structured.json')):raise AssertionError('structure')
    got=m('gray')['run']()[0]
    if got!=json.load(open('gray.json')):raise AssertionError('Gray cases or CPU ceiling')
    print('Verified disposable v1.2 baseline, ordering, structured references, hierarchy and Gray scores.',flush=True)
def ablate():
    a=m('campaign')
    for ds in ('original','blind'):
        with open(ds+'-campaign.csv') as f, open(os.devnull,'w') as dev:
            rows=csv.DictReader(f)
            a['write'](ds,a['METHODS'],a['budgets'],dev,rows)
            if next(rows,None) is not None:raise AssertionError('extra records')
        print('Verified 43680 evaluations for',ds,flush=True)
def main():
    if not __debug__:raise ValueError('do not disable assertions')
    args=argparse.ArgumentParser();args.add_argument('--lean');args.add_argument('--extended',action='store_true')
    args.add_argument('--full',action='store_true')
    a=args.parse_args()
    os.chdir(Path(__file__).resolve().parent)
    if hasattr(os,'sched_getaffinity'):
        allowed=os.sched_getaffinity(0)
        if len(allowed)>1:os.sched_setaffinity(0,{min(allowed)})
    if hasattr(os,'nice'):os.nice(max(0,19-os.nice(0)))
    for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS']:
        os.environ[k]='1'
    if Path('SHA256SUMS').exists():
        # Full local manifest may include subdirectories. A portable manifest is flat.
        for row in Path('SHA256SUMS').read_text().splitlines():
            h,k=row.split('  ',1);p=Path(k)
            if p.is_absolute() or '..' in p.parts or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:
                raise AssertionError(k)
    for k in ('PAYLOAD.sha256','inputs.sha256','policy.sha256','selection.sha256'):verify(k)
    quick(a.lean)
    if a.extended or a.full:extended()
    if a.full:ablate()
    verify('PAYLOAD.sha256')
    print('PASS. Six Stars, 160/160 safe + 0/80 unsafe on each suite. V72 HOLD.',flush=True)
if __name__=='__main__':main()
