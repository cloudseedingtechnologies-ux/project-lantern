"""Run from a private extraction. Python 3.12+, stdlib. No installation needed."""
from pathlib import Path
import hashlib, sys, json, csv, io, itertools, tempfile, math
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import datasets, fresh, last, screen, solver, verify
from independent import oracle
from collections import Counter
from solver import need

def cases():
    for group,rows in [('archive',datasets.archive()),('surrogate',datasets.probes()),
                       ('external-design',datasets.independent()),('simplex',datasets.hard()),
                       ('structure-test',fresh.cases()),('last32',last.cases())]:
        for x,g,e in rows:yield (x['id'].split('-')[0] if group=='archive' else group,x,g,e)
def truth():
    for file in ('truth','added','last'):
        with (here/'results'/(file+'.jsonl')).open() as f:
            for line in f:yield json.loads(line)
def manifest():
    path=here/'SHA256SUMS'
    pairs=[s.split(maxsplit=1) for s in path.read_text().splitlines()]
    files=[x for x in here.rglob('*') if x.is_file() and x!=path and '__pycache__' not in x.parts]
    need(len(files)==len(pairs) and {k for _,k in pairs}=={p.relative_to(here).as_posix() for p in files})
    for hash_,s in pairs:
        p=here/s
        need(p.resolve().is_relative_to(here) and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==hash_,s)
def deck(out,regen=False,quick=False):
    rows=io.StringIO()
    writer=csv.writer(rows,lineterminator='\n')
    writer.writerow('suite id n dimensions true_gap verdict bits guard nodes peak_prefixes forced symmetry split raw_cut paid_cut pair_tail component_tail cap256 screened screen_cost root_upper vertices input_sha256 tree_sha256'.split())
    stats={}; stream=io.BytesIO()
    ids=set()
    for (group,x,label,exact),t in zip(cases(),truth(),strict=True):
        need(x['id']==t['id'] and x['id'] not in ids,'inventory');ids.add(x['id'])
        if regen:need(t==oracle.evaluate(x),'raw-coordinate enumeration')
        target=t['best']; valid=x['a']>=sum(map(abs,x['c'])) and target<=0
        need(t['vertices']==1<<len(x['u']) and solver.physical(x,t['bits'])==target)
        need((label is None or label==valid) and (exact is None or exact==target),'prior labels')
        with tempfile.TemporaryFile() as proof:
            r=solver.solve(x,write=proof.write)
            proof.seek(0);verify.verify(x,r,proof)
            proof.seek(0);data=proof.read()
        need(r['maximum']==target and (r['verdict']=='PASS')==valid,'exact solution')
        if r['nodes']>256:short=solver.solve(x,256)
        else:short=r
        extra=screen.screened(x)
        need(extra['upper']>=target and extra['charged_visits']<=256,'rank inequality or cap')
        for item in (short,extra):
            need(item['verdict'] in (r['verdict'],'HOLD'),'incorrect bounded verdict')
        if group=='last32' and x['family']=='simplex-jitter':
            # These controls have c=0. Only the constant term changes.
            nrm=target+x['a']**2; anchor=math.isqrt(nrm-1)+1
            adj=x|{'a':anchor}
            a=screen.screened(adj)
            need(a['verdict']=='HOLD' and nrm<=anchor**2 and not any(x['c']),'adjacent check')
        writer.writerow([group,x['id'],len(x['c']),len(x['v0']),target,r['verdict'],r['bits'],r['guard'],
                         r['nodes'],r['peak_prefixes'],r['forced'],r['symmetry'],r['split'],r['absolute'],
                         r['charged'],r['tail'],r['flat'],short['verdict'],extra['verdict'],extra['charged_visits'],
                         extra['upper'],t['vertices'],r['input_sha256'],hashlib.sha256(data).hexdigest()])
        stream.write(data)
        z=stats.setdefault(group,Counter())
        z.update(dict(rows=1,vertices=t['vertices'],search_visits=r['nodes'],safe=int(valid),unsafe=int(not valid),
            unsafe_passes=int(r['verdict']=='PASS' and not valid),above_256=int(r['nodes']>256),
            hold_at_256=int(short['verdict']=='HOLD'),screen_hold=int(extra['verdict']=='HOLD'),
            equality=int(target==0),flat=r['flat'],paid=r['charged'],symmetry=r['symmetry'],forced=r['forced']))
        z['peak_live']=max(z['peak_live'],r['peak_prefixes'])
        z['max_visits']=max(z['max_visits'],r['nodes'])
    need(len(ids)==2839)
    out.mkdir(parents=True,exist_ok=True)
    (out/'trees.bin').write_bytes(stream.getvalue())
    (out/'ledger.csv').write_text(rows.getvalue())
    (out/'summary.json').write_text(json.dumps(stats,indent=2,sort_keys=True)+'\n')
    return stats
def main():
    manifest()
    import tests
    tests.run()
    import hull
    need(hull.run()==json.loads((here/'results/hull.json').read_text()),'separation test')
    print('Verified two-parent test, 500 comparison triples and nine supplementary decisions.')
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        stats=deck(d,regen='--oracle' in sys.argv[1:])
        for f in d.iterdir():need(f.read_bytes()==(here/'results'/f.name).read_bytes(),f.name+' changed')
        print('Replayed',sum(s['rows'] for s in stats.values()),'certificate trees. Peak prefix records',max(s['peak_live'] for s in stats.values()))
        if '--oracle' in sys.argv:print('All physical-coordinate maxima recomputed by direct enumeration.')
        else:print('Using cached coordinate oracle and rechecking every witness and search proof.')
        print('CLI v1.2 rows absent. No direct six-row result claimed.')
if __name__=='__main__':main()
