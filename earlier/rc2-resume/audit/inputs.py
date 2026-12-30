"""Read the 13 supplied pinned objects and verify all parent packages. No packaged code is executed."""
import json,hashlib,os,stat,zipfile,sys,re
from pathlib import Path,PurePosixPath as PP
def need(x,n):
    if not x:raise ValueError(n)
def sha(b):return hashlib.sha256(b).hexdigest()
def safe(n):
    return n and '\\' not in n and ':' not in n and all(t not in ('.','..','') for t in n.split('/')) and n==PP(n).as_posix()
def checkdir(d):
    inv={}
    for line in (d/'SHA256SUMS').read_text().splitlines():
        h,k=line.split('  ',1)
        need(safe(k) and re.fullmatch('[0-9a-f]{64}',h) and k not in inv,'manifest shape')
        need((d/k).is_file() and not (d/k).is_symlink() and sha((d/k).read_bytes())==h,'manifest '+k)
        inv[k]=h
    names={p.relative_to(d).as_posix() for p in d.rglob('*') if p.is_file()}
    need(names==set(inv)|{'SHA256SUMS'},'exact inventory '+str(d))
    return dict(records=len(inv),manifest=sha((d/'SHA256SUMS').read_bytes()))
def cases(root,dest,frozen):
    p=json.loads((frozen/'surviving-source/imports-prefix.txt').read_text().strip().removeprefix('const FILES='))
    objs=[root/v['name'] for v in p]
    report={'objects':[],'packages':{}}
    for i,(o,v) in enumerate(zip(objs,p)):
        need(o.is_file() and not o.is_symlink() and o.stat().st_size==v['bytes'] and sha(o.read_bytes())==v['sha'],'original hash '+str(o))
        report['objects'].append({'name':o.name,'bytes':v['bytes'],'sha256':v['sha']})
    for i in [1,4,6,11]:
        need(objs[i+1].read_bytes()==(p[i]['sha']+'  '+p[i]['name']+'\n').encode(),'sidecar '+str(i))
    dest.mkdir(mode=0o700)
    for i,t in [(1,'rc1'),(4,'grid'),(6,'review'),(9,'418'),(11,'legacy')]:
        d=dest/t;d.mkdir(mode=0o700)
        with zipfile.ZipFile(objs[i]) as z:
            names=z.namelist()
            need(len(set(n.casefold() for n in names))==len(names) and len(names)=={1:78,4:8,6:31,9:12,11:43}[i],'ZIP inventory')
            need(z.testzip() is None,'CRC')
            expanded=0
            for f in z.infolist():
                k=f.filename
                need(safe(k) and stat.S_IFMT(f.external_attr>>16) in (0,stat.S_IFREG),'plain member')
                if i==1:
                    need(k.startswith(objs[i].stem+'/'),'root');k=k.split('/',1)[1]
                o=d/k;o.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
                b=z.read(f);expanded+=len(b)
                with o.open('xb') as h:h.write(b)
                need(sha(o.read_bytes())==sha(b),'readback '+k)
        report['packages'][t]={'members':len(names),'expanded':expanded,'crc':'PASS',**checkdir(d)}
    report['grid_payload']=checkdir(dest/'grid/payload')
    rr=dest/'rc1'
    original=json.loads(objs[3].read_bytes())
    meta=json.loads((rr/'VERIFICATION.json').read_bytes())
    need(report['packages']['rc1']['manifest']==original['outer']['manifest'] and original['sha256']==p[1]['sha'] and sha((rr/'VERIFICATION.json').read_bytes())==original['seal_receipt_sha256'],'branch pins')
    need(len(meta['verified_reports'])==17 and all(sha((rr/'results'/k).read_bytes())==h for k,h in meta['verified_reports'].items()),'report pins')
    need(sha((rr/'frozen/reference.jsonl').read_bytes())=='6cf8dd7c20de2cdd284c026786bad28fa4aeb5109e71368c1c89fb8405697976','reference')
    need(sha((rr/'evidence/raw.txt').read_bytes())=='8180489322b4b53bf5d5e9bf06b88b9e4fc9c371c9ab6d0bc4e6b3339cd72a66','original capture')
    need(sha((dest/'grid/payload/inputs.dat').read_bytes())=='28d5fe342103d3d2841617ff0396c8736a5c300c6229b290c7df155b71b51167','input')
    need((dest/'418'/objs[10].name).read_bytes()==objs[10].read_bytes(),'Carbon 413 loose vs package')
    prev=None
    for j in range(1,4):
        d=rr/'.astralis/lantern-v13'/f'{j:06}'
        if prev:need(prev in (d/'CHECKPOINT.md').read_text(),'checkpoint history')
        cp=checkdir(d);prev=cp['manifest'];report[f'checkpoint_{j}']=cp
    need(prev=='92a5836707cf3daa22eef578167199b6a27f00ef30d8c8559ad96f2b9bfc70c2','000003')
    report.update(verified_reports=17,carbon_header_match=True,prior_receipt=original['preserved_prior'],rc1_parent=original['checkpoint'],sidecars=4)
    return report
if __name__=='__main__':
    os.umask(0o077)
    print(json.dumps(cases(Path(sys.argv[1]),Path(sys.argv[2]),Path(__file__).resolve().parents[1]),indent=2))
