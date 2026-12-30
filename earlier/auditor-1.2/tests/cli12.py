"""Optional end-to-end command checks with independent synthetic copies, no native code."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
CMD=[sys.executable,'-IBS',str(ROOT/'lantern12.py')]
cases=('clean','equality','missing-conflict','proved-conflict','known-wrong','timing-conflict')


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def files(folder):
    return {p.relative_to(folder).as_posix():sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob('*') if p.is_file()}


def run(out,upstream):
    os.umask(0o077)
    require(not out.is_relative_to(ROOT) and (not upstream or not out.is_relative_to(upstream)),'external scratch')
    out.mkdir(mode=0o700)
    log=[]
    def execute(label,rc,*args):
        r=subprocess.run(CMD+list(map(str,args)),cwd=out,capture_output=True,timeout=180)
        for ext,content in [('stdout',r.stdout),('stderr',r.stderr)]:
            with (out/(label+'.'+ext)).open('xb') as f:
                f.write(content)
        require(rc==r.returncode,(label,rc,r.returncode))
        log.append(dict(test=label,exit=rc))
    for case in cases:
        target=out/case
        execute('make-'+case,0,'example','--case',case,'--out',target)
        pins=target/'custody/pins.json'
        dest=target/'result.json'
        execute('read-'+case,0 if case in ('clean','equality') else 3,
                'audit',target/'submission','--pins',pins,'--out',dest,'--require-certified')
        require(files(target)==files(ROOT/'examples'/case),case)
    p=out/'clean'
    before=files(p)
    execute('preserve-example',2,'example','--out',p)
    execute('preserve-file',2,'audit',p/'submission','--pins',p/'custody/pins.json','--out',p/'result.json')
    require(files(p)==before,'existing result changed')
    for case in ('clean','missing-conflict'):
        p=out/case
        partial=out/('partial-'+case)
        partial.mkdir()
        for path in (p/'submission').iterdir():
            raw=path.read_bytes()
            with (partial/path.name).open('xb') as file:
                file.write(raw[:201] if path.name=='response.json' else raw)
        first=files(partial)
        target=out/('recovery-'+case)
        execute('restore-'+case,0 if case=='clean' else 3,'recover',partial,p/'submission',
                '--pins',p/'custody/pins.json','--out',target,'--require-certified')
        require(files(partial)==first and files(p/'submission')==files(target/'fresh'),'copy changed')
        require(json.loads((target/'interrupted.json').read_bytes())['verdicts']['transfer']=='FAIL','interrupted')
        require((target/'recovered.json').read_bytes()==(p/'result.json').read_bytes(),'changed verdict')
    bridge=out/'v11'
    execute('make-bridge',0,'example','--v11','--out',bridge)
    execute('read-bridge',0,'audit',bridge/'submission','--pins',bridge/'custody/pins.json',
            '--out',bridge/'result.json','--require-certified')
    golden=ROOT/'evidence/results'
    require((bridge/'result.json').read_bytes()==(golden/'bridge.json').read_bytes(),'legacy bridge')
    execute('direct',0,'w142','--out',out/'w142.json')
    require((out/'w142.json').read_bytes()==(golden/'w142.json').read_bytes(),'direct')
    execute('route',3,'router','--strict','--out',out/'router.json')
    r=json.loads((out/'router.json').read_bytes())
    require(r['credit'] is False and r['production']=='HOLD','quarantine')
    for kind in ('defaults','routes'):
        require(r[kind]==json.loads((golden/(kind+'.json')).read_bytes()),'route '+kind)
    if upstream:
        prior=upstream/'v11-run/lantern-audit/fixtures/colluding_observer'
        witness=out/'v1.json'
        execute('adapter',0,'legacy',prior,'--pins',prior/'observer-pins.json','--out',witness)
        r=json.loads(witness.read_bytes())
        require(r['original']==json.loads((prior/'result.json').read_bytes()) and
                r['original']['has_qualified_point'] is True and r['verdicts']['certificate']=='HOLD'
                and not r['certified_numerical_acceptance'],'legacy example changed')
    for case in cases:
        require(files(out/case)==files(ROOT/'examples'/case),'input changed after CLI calls')
    return dict(python=sys.version.split()[0],tested=len(log),matched=len(log),commands=log,
                upstream_legacy=bool(upstream),scope='CLI and output identity',real_V72='HOLD')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    ap.add_argument('--out',type=Path,required=True,help='absent directory outside the release')
    ap.add_argument('--upstream',type=Path,help='upstream/ directory of a replay run with --upstream')
    options=ap.parse_args()
    require(not options.out.is_symlink(),'use a fresh directory')
    root=options.out.resolve()
    report=run(root,options.upstream.resolve() if options.upstream else None)
    with (root/'cli.json').open('x') as file:
        json.dump(report,file,indent=2,sort_keys=True)
        file.write('\n')
    print('Matched',report['tested'],'CLI outcomes, real V72 HOLD.')
