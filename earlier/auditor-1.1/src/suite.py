"""Offline qualification driver. Inputs are data only in the standard replay."""
from pathlib import Path
import json, stat, zipfile, sys, subprocess, os
import archived, audit, controls, legacy, lineage, timing
from audit import need, sha, dump, equal
PINS={
    'Lantern-Audit-v1.0.0.zip':('65b73926169e9a80991de438af45aef364cb1819a01d56753680ee76e2dcb232','lantern-audit',440),
    'Lantern_Total_Error_Kit.zip':('02cfb13e2ad1d006be71c9d9859b3430d8ec0ae1ead801fe9c6a55128817e027','Lantern_Total_Error',56)}
ROOT=Path(__file__).resolve().parents[1]

def js(file):
    return json.loads(file.read_bytes())

def allfiles(where):
    entries=list(where.rglob('*'))
    need(all(not p.is_symlink() and (p.is_file() or p.is_dir()) for p in entries),'unexpected entry')
    return {p.relative_to(where).as_posix():sha(p.read_bytes()) for p in entries if p.is_file()}

def exact(folder):
    items=(folder/'SHA256SUMS').read_text().splitlines()
    need(all(l[64:66]=='  ' for l in items),'manifest delimiter')
    names={l[66:].removeprefix('./'):l[:64] for l in items}
    data=allfiles(folder)
    data.pop('SHA256SUMS')
    need(len(names)==len(items) and names==data,'manifest inventory or digest mismatch '+str(folder))
    return len(names)

def extract(inputs,work):
    report={}
    for name,(pin,root,n) in PINS.items():
        path=inputs/name
        need(sha(path.read_bytes())==pin,'external archive pin')
        need(not (work/root).exists(),'fresh extraction required')
        with zipfile.ZipFile(path) as z:
            names=z.namelist()
            need(len(names)==len(set(names))==n+1 and sum(i.file_size for i in z.infolist())<100000000,'archive roster')
            for info in z.infolist():
                name2=info.filename
                need(name2.startswith(root+'/') and not set(name2.split('/')) & {'','.','..'}
                     and chr(92) not in name2 and ':' not in name2 and
                     stat.S_IFMT(info.external_attr>>16) in (0,stat.S_IFREG),'unsafe archive member')
            z.extractall(work)
        count=exact(work/root)
        need(count==n,'manifest size')
        report[name]=dict(sha256=pin,bytes=path.stat().st_size,manifest=count,members=n+1)
    a=work/'Lantern_Total_Error'
    v=work/'lantern-audit'
    need((a/'CREW.md').read_bytes()==(inputs/'Lantern_Crew_Handoff.md').read_bytes(),'handoff bytes')
    pdf=(inputs/'Lantern_Total_Error.pdf').read_bytes()
    inside=(a/'Lantern_Total_Error.pdf').read_bytes()
    need(pdf.startswith(inside) and len(pdf)>len(inside),'PDF relationship')
    report['pdf']=dict(inside_sha256=sha(inside),outside_sha256=sha(pdf),inside_bytes=len(inside),
                       outside_bytes=len(pdf),same_prefix=True)
    need((v/'auditor/lantern.py').read_bytes()==(ROOT/'compat/lantern_v1.py').read_bytes(),'frozen copy')
    return v,a,report

def upstream(v,a,work):
    # Explicit option. Only run the two reviewed, pinned releases.
    env=dict(os.environ,TMPDIR=str(work),HOME=str(work),PYTHON=sys.executable,
             OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONPATH='')
    for folder,args,name in [(v,[sys.executable,'-IBS','replay.py'],'v1'),
                             (a,['sh','replay.sh'],'astra')]:
        with (work/(name+'.log')).open('xb') as f:
            subprocess.run(args,cwd=folder,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
        exact(folder)

def build(work,also=False):
    v,a,integrity=extract(ROOT/'inputs',work)
    out=work/'results'
    out.mkdir()
    dump(out/'inputs.json',integrity)
    raw=archived.evaluate(a,v)
    dump(out/'reconstructed.json',raw)
    print('Archive decisions',raw['heads']['counts'],raw['cancellations']['counts'],flush=True)
    fixture=controls.tests(work)
    result=audit.audit(work/'example/submission',work/'example/custody/pins.json')
    dump(out/'example-result.json',result)
    recovery={k:js(work/'recovery'/(k+'.json')) for k in ('interrupted','recovered')}
    dump(out/'recovery.json',recovery)
    t=timing.tests()
    dump(out/'timing.json',t)
    new=dict(integrated=fixture,archived=archived.tests(),lineage=lineage.tests(),timing=t['controls'])
    dump(out/'controls.json',new)
    old=legacy.test(v)
    dump(out/'legacy.json',old)
    different=legacy.phase_probe(v,work)
    dump(out/'legacy-timing.json',different)
    print('Legacy decisions',old['original_status'],flush=True)
    groups=dict(new,legacy=old['rows'],phase_variants=different)
    counts={k:dict(total=len(group),matched=sum(r['pass'] for r in group)) for k,group in groups.items()}
    unexpected=[dict(group=k,row=r) for k,group in groups.items() for r in group if not r['pass']]
    ok=(not unexpected and old['pass'] and raw['pass'] and all(counts[g]['total']>0 for g in counts))
    summary=dict(release='1.1.0',counts=counts,unexpected=unexpected,pass_all=ok,
                 new_controls=sum(map(len,new.values()))+len(different),legacy=len(old['rows']),
                 heads=raw['heads']['counts'],uniform=raw['cancellations']['counts'],gates=result['verdicts'],
                 scope='synthetic qualification only',real_V72='HOLD')
    dump(out/'summary.json',summary)
    print('Checks',counts,flush=True)
    if also:
        upstream(v,a,work)
    need(ok,'unexpected verdicts retained in '+str(out))
    return out

