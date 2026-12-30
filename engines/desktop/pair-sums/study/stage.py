"""Create an exclusive tree for the private transfer. Paths are explicit."""
from pathlib import Path
import sys,re,hashlib,os
root=Path.cwd()
def add(k):
    p=root/k
    assert p.is_file() and not p.is_symlink() and '..' not in Path(k).parts,k
    loc=target/k
    loc.parent.mkdir(exist_ok=True,mode=0o700,parents=True)
    data=p.read_bytes()
    with loc.open('xb') as o:o.write(data)
    assert loc.read_bytes()==data
def globall(*ps):
    for pat in ps:
        docs=[f.relative_to(root) for f in root.glob(pat) if f.is_file()]
        assert docs,pat
        for f in docs:add(f)
def inventory(m):
    for row in (root/m).read_text().splitlines():
        h,k=row.split('  ')
        p=Path(m).parent/k
        assert hashlib.sha256((root/p).read_bytes()).hexdigest()==h
        add(p)
    add(m)
if __name__=='__main__':
    os.umask(0o077)
    target=Path(sys.argv[1]);target.mkdir(mode=0o700,parents=True)
    globall('drive/*','scripts/*.py','study/*.py','receipts/*','PLAN.md','PROSPECTIVE.md','replay.py')
    globall('review/*.py','review/*.md','review/*.json','tail/*.md','tail/*.py','tail/*.json')
    for file in ('exactfit/EXACTFIT.sha256','proof/PROOF.sha256','proof/ties/TIES.sha256',
                 'crosscheck/SHA256SUMS','residualcheck/SHA256SUMS'):inventory(file)
    globall('independent/oracle.py','independent/README.md','independent/tests/qualification.json',
            'independent/run1/*.json*','comparisons/*','history/*','history/*/*','reports/*',
            'decisions/*/*','sealed/decision_lock.json','dense/*','result/*','timing/*',
            'direct/raw_keep.jsonl','direct/raw_new.jsonl','direct/comparison/receipt.json','posthoc/*',
            'sources/v22/poly.json')
    for file in ('anglecheck/SHA256SUMS','weightedcheck/SHA256SUMS'):inventory(file)
    globall('folded/*.md','folded/*.json','folded/*.py','angular/*','followup/*',
        'confirm/*.json','confirm/*.md','confirm/*.py','confirm/new/*','confirm/seen/*',
        'confirm/development/*','confirm/verification/*',
        'weighted/*.py','weighted/*.json','weighted/*.md','weighted/repair?/*','weighted/test?/*',
        'weighted/unc?/*','weighted/dense/*','weighted/recovery/*',
        'masscheck/*.py','masscheck/*.json','masscheck/*.md','lantern.py',
        'integration/*.py','integration/input.json','integration/proof.json','integration/control_receipt.json',
        'integration/run/*')
    globall('integration/score/*','integration/recovered_*.json','integration/withheld_*.json',
        'integration/rescue_demo.jsonl','rescue.py','limitscheck/*.py','limitscheck/*.md','limitscheck/receipt.json',
        'limits/*.py','limits/*.md','limits/*.json','limits/*/*.json')
    globall('rank/*.py','rank/*.json','rank/*.md','rankcheck/*.py','rankcheck/receipt.json',
        'rankcheck/decode.json','rankcheck/README.md','condition/*','conditioncheck/*.py',
        'conditioncheck/*.md','conditioncheck/*.sha256','conditioncheck/run/*.json')
    globall('cap/PLAN.md','cap/alternatives.py','cap/orient_select.py','cap/bounded.py','cap/batch.py',
        'cap/evaluate.py','cap/wider.py','cap/compare.py','cap/comparison.json','cap/joint.py',
        'cap/trial.py','cap/try.py','cap/diagnostic.py','cap/prior/*','cap/further/*','cap/wider/*','cap/*_scores/*',
        'capcheck/*.py','capcheck/prior.json','capcheck/further.json','capcheck/directions.json','capcheck/README.md',
        'compact128.py','live/PLAN.md','live/guarded.py','live/examples.py','live/independent.py',
        'live/judge_high.py','live/sweep.py','live/*.json')
    # Include only checkpoint materials whose creation predates the external archive.
    for i in range(1,10):
        for p in (root/'.astralis/lantern-desktop-mixed'/f'{i:06d}').rglob('*'):
            if p.is_file():add(p.relative_to(root))
    if len(sys.argv)>2:
        for p in sys.argv[2:]:
            if p.startswith('@'):inventory(p[1:])
            else:globall(p)
    print('Files staged',sum(p.is_file() for p in target.rglob('*')))
