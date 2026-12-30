"""Recheck local evidence and pinned upstream sources, then reproduce the ledgers."""
from pathlib import Path
from hashlib import sha256
import json,subprocess,sys

HERE=Path(__file__).resolve().parent


def must(x,reason):
    if not x:raise ArithmeticError(reason)


def verify(name,upstream=False):
    root=HERE.parents[1] if upstream else HERE
    known=set()
    for line in (HERE/name).read_text(encoding='ascii').splitlines():
        h,n=line.split('  ',1)
        f=HERE/n
        must(len(h)==64 and not f.is_symlink() and f.is_file(),n)
        must(f.resolve().is_relative_to(root) and f.resolve()not in known,n)
        if not upstream:must(f.name==n,n)
        must(sha256(f.read_bytes()).hexdigest()==h,n)
        known.add(f.resolve())
    if upstream:must(len(known)==8,'pinned upstream files')
    else:
        must(known=={p for p in HERE.iterdir()if p.is_file()and p.name!=name},'inventory')
    return len(known)


def replay(name):
    got=subprocess.check_output([sys.executable,'-IBS',str(HERE/(name+'.py'))],cwd=HERE)
    must(got==(HERE/(name+'.json')).read_bytes(),name)
    record=json.loads(got)
    must(record['status']=='PASS',name)
    return record


if __name__=='__main__':
    n=verify('SHA256SUMS')
    p=verify('inputs.sha256',True)
    limits=replay('bounds')
    data=replay('audit')
    print(json.dumps(dict(status='PASS',local=n,inputs=p,raw_cases=data['streams'],
                      physical=data['counts'],abstract=data['abstract']['counts'],
                      rejected=data['negative'],setup_upper=limits['setup_upper'],
                      scratch_upper=limits['scratch_upper'],
                      query_upper=limits['query_with_fallback_upper'],
                      index_sha256=sha256((HERE/'SHA256SUMS').read_bytes()).hexdigest()),
                     sort_keys=True))
