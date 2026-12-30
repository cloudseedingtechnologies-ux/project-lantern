"""Run on reviewed, extracted auditor, detached receipt, sidecar and two fresh replay dirs.
python3 -IBS check_auditor.py <archive.zip> <receipt.json> <extracted-root> <replay-dir> [<other-replay-dir> ...]
Requires <archive.zip>.sha256 beside the archive. Does not write into the package.
"""
import hashlib,json,sys,zipfile
from pathlib import Path
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(t):
    if not t:raise ValueError('evidence mismatch')
def read(p):return json.loads(p.read_bytes())
archive,receipt,root,*dirs=map(lambda t:Path(t).resolve(),sys.argv[1:])
j=read(receipt)
side=Path(str(archive)+'.sha256')
check(dirs and sha(archive)==j['sha256']=='9f3a8fca3fe750be503a4415f9398d60a7a5d2123ba09afe3ef1aa7ca6c6bae7')
check(side.read_text().split()==[sha(archive),archive.name] and j['sidecar_sha256']==sha(side))
check(archive.name==j['archive'] and archive.stat().st_size==j['bytes']==30839501)
m=root/'SHA256SUMS'
check(j['outer']['manifest_sha256']==sha(m))
pairs=[line.split(maxsplit=1) for line in m.read_text().splitlines()]
check(len(pairs)==j['outer']['manifest_entries']==59)
files={(root/name.lstrip('*')).resolve():h for h,name in pairs}
check(len(files)==59 and all(p.is_relative_to(root) and sha(p)==h for p,h in files.items()))
with zipfile.ZipFile(archive) as z:
    check(len(set(z.namelist()))==len(z.namelist())==j['outer']['archive_members']==60 and z.testzip() is None)
    check({p.relative_to(root.parent).as_posix() for p in [m,*files]}==set(z.namelist()))
    check(all(z.read(p.relative_to(root.parent).as_posix())==p.read_bytes() for p in [m,*files]))
for key,x in j['nested'].items():check(sha(next(root.rglob(key)))==x['sha256'])
report=dict(zip_sha256=sha(archive),receipt_sha256=sha(receipt),sidecar_sha256=sha(side),manifest=59,members=60,replays=[])
for d in dirs:
    rr=read(d/'verification.json')
    results=d/'results'
    check(rr['exact_dashboard'] and rr['exact_example'] and {p.name:sha(p) for p in results.iterdir()}==j['result_hashes']==rr['results'])
    summary=read(results/'summary.json')
    check(summary==j['summary'] and sum(q['matched'] for q in summary['counts'].values())==248)
    data=read(results/'reconstructed.json')['heads']['rows']
    check(len(data)==60 and all(len(x['component_checks'])==5 and all(x['component_checks'].values()) for x in data))
    failed=[x['trial'] for x in data if x['trial']%7==0 and x['without_offset']=='incorrect']
    check(failed==[28,42] and sum(x['decision']!=x['without_offset'] for x in data)==7)
    check(read(results/'timing.json')['phase_probe']==j['fallback_probe'])
    report['replays'].append(dict(python=rr['python'],result_hashes_matched=len(rr['results']),offsets_already_wrong=failed))
report['summary']=summary
report['historical']=[x for x in read(results/'legacy.json')['rows'] if x['case']=='colluding_observer'][0]
report['fallback']=j['fallback_probe']
report['additional']=[]
sys.path.insert(0,str(root/'src'))
import audit
for head in ['q0','q1','q4']:
    for ref in (['0','10'],['1000','1000']):
        anchor=None
        for proof in (True,False):
            p,o,r=audit.example()
            o['heads'][head]['reference']=ref
            if not proof:r['heads'][head]['proof']=None
            f,pins=audit.material((p,o,r))
            if anchor is None: anchor=pins
            check(pins==anchor)
            out=audit.score(f,anchor)
            row=out['heads'][head]
            report['additional'].append(dict(head=head,proof_present=proof,reference=ref,anchors=anchor,
                gate=row['certificate'],reason=row.get('reason'),accepted=out['certified_numerical_acceptance'],error2=row['error2']))
print(json.dumps(report,indent=2))
