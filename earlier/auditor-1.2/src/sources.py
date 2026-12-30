"""Check pinned inputs and exact inventories. No member is executed on import."""
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from zipfile import ZipFile

from audit import need, sha, dump, material, example, FILES, MANIFEST, encode
from receiver import V11

CHECKS='Lantern_Independent_Checks.zip'
BASELINE='Lantern-Evidence-Auditor-v1.1.0.zip'
RECEIPT='Lantern-Evidence-Auditor-v1.1.0-verification.json'
V1='Lantern-Audit-v1.0.0.zip'
TOTAL='Lantern_Total_Error_Kit.zip'
PINS={
    CHECKS:('625dc08b94d78104b3507963d8f7eb2469998701cc86531e5c4275e5c15bb1da','Lantern_Independent_Checks',13),
    BASELINE:('9f3a8fca3fe750be503a4415f9398d60a7a5d2123ba09afe3ef1aa7ca6c6bae7','lantern-evidence-auditor',59),
    V1:('65b73926169e9a80991de438af45aef364cb1819a01d56753680ee76e2dcb232','lantern-audit',440),
    TOTAL:('02cfb13e2ad1d006be71c9d9859b3430d8ec0ae1ead801fe9c6a55128817e027','Lantern_Total_Error',56)
}
EXTRA={BASELINE+'.sha256':'cb57ccb83b3623564c39d97be00ae30cd19e27e8ba7111df1fcde0acd42f7bfc',
       RECEIPT:'6958af38a6cfb379761c59302321528113b23d829142fc1e2c35db2520961ca4'}


def valid_name(s):
    return (s and not any(t in s for t in ('\x00','\r','\n','\\',':')) and
            not set(s.split('/')) & {'','.','..'})


def sha_file(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def files(root):
    need(root.is_dir() and not root.is_symlink(),'invalid tree')
    out={}
    for p in root.rglob('*'):
        need(not p.is_symlink() and (p.is_dir() or p.is_file()),'unexpected local entry')
        if p.is_file():
            out[p.relative_to(root).as_posix()] = sha_file(p)
    return out


def parse(data):
    out={}
    for row in data.decode('utf-8').splitlines():
        name=row[66:].removeprefix('./')
        h=row[:64]
        need(row[64:66]=='  ' and len(h)==64 and set(h)<=set('0123456789abcdef') and
             valid_name(name) and name not in out,'invalid manifest entry')
        out[name]=h
    return out


def tree(root):
    table=files(root)
    held=table.pop('SHA256SUMS')
    need(parse((root/'SHA256SUMS').read_bytes())==table,'release file or inventory mismatch')
    return dict(entries=len(table),sha256=held)


def unpack_checked(name,data,*,extract=None,take=()):
    """Authenticate the supplied bytes before processing ZIP paths. Read each payload to CRC."""
    digest,prefix,count=PINS[name]
    need(sha(data)==digest, 'external pin / '+name)
    base=prefix+'/'
    selected={}
    with ZipFile(io.BytesIO(data)) as z:
        entries=z.infolist()
        names=z.namelist()
        need(len(entries)==len(set(names))==len({x.casefold() for x in names})==count+1 and
             sum(x.file_size for x in entries)<100_000_000,'archive roster / '+name)
        for item in entries:
            need(item.filename.startswith(base) and valid_name(item.filename) and
                 stat.S_IFMT(item.external_attr>>16) in (0,stat.S_IFREG), 'unexpected member')
        manifest=z.read(base+'SHA256SUMS')
        table=parse(manifest)
        need(len(table)==count and {x[len(base):] for x in names}==set(table)|{'SHA256SUMS'},
             'manifest coverage / '+name)
        for key,h in table.items():
            raw=z.read(base+key)
            need(sha(raw)==h,'member / '+key)
            if key in take:
                selected[key]=raw
        need(set(selected)==set(take),'incomplete selected sources')
        if extract is not None:
            dest=extract/prefix
            dest.mkdir(mode=0o700)
            for path in names:
                dst=extract/path
                dst.parent.mkdir(parents=True,exist_ok=True)
                with dst.open('xb') as f:
                    f.write(z.read(path))
            need(tree(dest)==dict(entries=count,sha256=sha(manifest)), 'extraction discrepancy')
    return dict(sha256=digest,bytes=len(data),archive_members=count+1,manifest_entries=count,
                manifest_sha256=sha(manifest),crc='PASS',exact=True),selected


def inventory(root,extract=None):
    source=root/'inputs'
    pins=parse((root/'evidence/source-pins.txt').read_bytes())
    need(files(source)==pins=={CHECKS:PINS[CHECKS][0],BASELINE:PINS[BASELINE][0],**EXTRA},'frozen source roster')
    jr=json.loads((source/RECEIPT).read_bytes())
    need((source/(BASELINE+'.sha256')).read_text().split()==[PINS[BASELINE][0],BASELINE]
         and jr['sidecar_sha256']==EXTRA[BASELINE+'.sha256'],'sidecar discrepancy')
    out={}
    out[CHECKS],a=unpack_checked(CHECKS,(source/CHECKS).read_bytes(),extract=extract,
                 take=('heads.json','auditor.json','q112.json','O0.txt','O3.txt','README.md','SOURCES.txt'))
    take=['src/controls.py','src/toy.py','src/lineage.py','example/custody/pins.json',
          'inputs/'+V1,'inputs/'+TOTAL,*['example/submission/'+n for n in (*FILES,MANIFEST)],
          *['evidence/results/'+n for n in jr['result_hashes']]]
    out[BASELINE],b=unpack_checked(BASELINE,(source/BASELINE).read_bytes(),take=take,extract=extract)
    need(out[BASELINE]==dict(jr['outer'],sha256=jr['sha256'],bytes=jr['bytes']), 'v1.1 receipt')
    need(a['O0.txt']==a['O3.txt'] and a['README.md'] and a['SOURCES.txt'],'Astra documentation or logs')
    for k in ('O0.txt','O3.txt'):
        need(a[k]==(root/'evidence/astra-repeated'/k).read_bytes(),'Astra raw transcript / '+k)
    selected_plan=json.loads((root/'evidence/extended-plan.json').read_bytes())
    need(sha_file(root/'evidence/development/extended-pilot.json')==selected_plan['pilot_report_sha256'],
         'recorded arithmetic pilot')
    for src in ('q112','heads'):
        need(a[src+'.json']==(root/f'evidence/astra-{src}-local.json').read_bytes(),'Astra build / '+src)
    historical=json.loads(a['auditor.json'])
    local=json.loads((root/'evidence/astra-auditor-local.json').read_bytes())
    versions=[item['python'] for item in local['replays']]
    need(versions==['3.12.14','3.13.5'] and [item['python'] for item in historical['replays']]==
         ['3.12.16','3.13.5'],'recorded interpreter list')
    historical['replays'][0]['python']=versions[0]
    need(encode(historical)==encode(local),'inconsistent Astra controls')
    for old,new in [('src/controls.py','tests/baseline_controls.py'),('src/toy.py','src/toy.py'),
                    ('src/lineage.py','src/lineage.py')]:
        need(b[old]==(root/new).read_bytes(),'historical source drift / '+old)
    archived,detached=material(example(V11))
    need(all(raw==b['example/submission/'+k] for k,raw in archived.items()) and
         detached==json.loads(b['example/custody/pins.json']), 'bridge bytes differ')
    for name in (V1,TOTAL):
        out[name],selected=unpack_checked(name,b['inputs/'+name],take=('numerics/returns.f32le',) if name==TOTAL else ())
        need(out[name]==jr['nested'][name], 'nested receipt discrepancy')
    for n,digest in jr['result_hashes'].items():
        need(sha(b['evidence/results/'+n])==digest,'v1.1 result / '+n)
    for label,ver in zip(('3.12','3.13'),versions):
        report=json.loads((root/f'evidence/baseline/v11-{label}.json').read_bytes())
        need(report['python']==ver and report['results']==jr['result_hashes'] and
             report['exact_dashboard'] and report['exact_example'],'local v1.1 repeat')
    need(jr['summary']==json.loads(b['evidence/results/summary.json'])==local['summary'],'v1.1 baseline')
    need(sha(selected['numerics/returns.f32le'])==json.loads(a['heads.json'])['returns_sha256'],'return digest')
    info=dict(archives=out,extra=EXTRA,historical_summary=jr['summary'],baseline_reproduced_on=versions,
              official_controls=248,historical_result_hashes=jr['result_hashes'],v11_submission_bytes_equal=True,
              astra_equal=['heads.json','q112.json'],astra_auditor_only_recorded_difference='3.12.14 vs 3.12.16',
              already_wrong=jr['offset_failures_already_wrong'],control_unrelated='credit study delegated separately')
    return info,selected['numerics/returns.f32le']


def upstream(root,work):
    work.mkdir(mode=0o700)
    inventory(root,work)
    baseline=work/PINS[BASELINE][1]
    checks=work/PINS[CHECKS][1]
    replay=work/'v11-run'
    source=root/'inputs'
    def execute(name,script,*args):
        with (work/name).open('xb') as f:
            subprocess.run([sys.executable,'-IBS',str(script),*map(str,args)],cwd=script.parent,
                           stdout=f,check=True,timeout=240)
    execute('replay.log',baseline/'replay.py','--out',replay)
    execute('heads.json',checks/'independent_heads.py',replay/'Lantern_Total_Error/numerics/returns.f32le')
    execute('auditor.json',checks/'check_auditor.py',source/BASELINE,source/RECEIPT,baseline,replay)
    need((work/'heads.json').read_bytes()==(checks/'heads.json').read_bytes(),'independent heads diverged')
    actual=json.loads((work/'auditor.json').read_bytes())
    expected=json.loads((checks/'auditor.json').read_bytes())
    expected['replays']=expected['replays'][:1]
    expected['replays'][0]['python']=sys.version.split()[0]
    need(encode(actual)==encode(expected),'v1.1 control replay differs')
    r=json.loads((replay/'verification.json').read_bytes())
    return dict(v11_controls=248,baseline_python=r['python'],baseline_results=len(r['results']),
                native_cpp='separate optional step',astra_auditor=True,astra_heads=True)

