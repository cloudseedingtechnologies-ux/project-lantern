"""Pin the two supplied inputs and validate their inventories without running any member."""
import hashlib, json, re, sys, zipfile
from pathlib import Path
CARBON="412_Lantern_W142_Carbon_V72_Research_Package.zip"
BASE="Lantern-Evidence-Auditor-v1.2.0"
V12=BASE+".zip"
PINS={
  CARBON:(139169,"60be159d02dfb88452a66d75168122f9ac0f08f03270da12f44c38f38b47f5fd"),
  V12:(32491080,"30b26171efbaba5ee11189a259ca93d7054eeda1334e9a051e037dbf83fda5d5"),
  V12+".sha256":(102,"de26ce5dc09fc3eef002dc5b8325cdb6316c9ddd5e1837f2f5af615322350638"),
  BASE+"-verification.json":(28002,"b82ee7901adef3723c8773848e7972374f44c5765866970d91e1cbda791e2491")}
def require(x, why):
    if not x: raise ValueError(why)
def sha(b):return hashlib.sha256(b).hexdigest()
def check(p):
    data=p.read_bytes()
    require((len(data),sha(data))==PINS[p.name],p.name)
    return dict(bytes=len(data),sha256=sha(data))
def inventory(p, dest=None):
    result=check(p)
    with zipfile.ZipFile(p) as z:
        names=z.namelist()
        top=('Lantern_W142_Carbon_V72_Research_Package/' if p.name==CARBON else 'lantern-evidence-auditor-v1.2.0/')
        n=11 if p.name==CARBON else 3365
        require(len(names)==len(set(names))==n and all(x.startswith(top) and not set(x.split('/')) & {'','.','..'} and chr(92) not in x for x in names),'member list')
        require(all(((i.external_attr>>16)&0o170000) in (0,0o100000) and not i.is_dir() for i in z.infolist()),'regular files')
        def manifest(prefix):
            txt=z.read(prefix+'SHA256SUMS')
            files={}
            for line in txt.decode().splitlines():
                digest,fn=line.split('  ',1)
                require(re.fullmatch('[0-9a-f]{64}',digest) and fn not in files,fn)
                files[fn]=digest
            require({prefix+x for x in files}|{prefix+'SHA256SUMS'}=={x for x in names if x.startswith(prefix)},'manifest inventory')
            for fn,h in files.items():
                require(sha(z.read(prefix+fn))==h,fn)
            return dict(manifest_sha256=sha(txt),verified_files=len(files)),files
        meta,files=manifest(top)
        result.update(meta,members=len(names),exact_inventory=True,crc_on_read=True)
        if p.name==V12:
            result['checkpoint_000006']=manifest(top+'.astralis/lantern-v12/000006/')[0]
        else:
            result['members_sha256']=files
        if dest is not None:
            dest.mkdir(parents=True,exist_ok=False)
            for x in names:
                a=dest/x[len(top):]
                a.parent.mkdir(parents=True,exist_ok=True)
                with a.open('xb') as f:f.write(z.read(x))
    return result
def verify(inputs, dest=None):
    r={n:check(inputs/n) for n in PINS}
    r[CARBON]=inventory(inputs/CARBON, None if dest is None else dest/'carbon')
    r[V12]=inventory(inputs/V12,None if dest is None else dest/'previous')
    v=json.loads((inputs/(BASE+"-verification.json")).read_bytes())
    require(v['sha256']==r[V12]['sha256'] and v['bytes']==r[V12]['bytes'] and v['archive']==V12 and v['sidecar_sha256']==r[V12+'.sha256']['sha256'] and v['checkpoint']=='.astralis/lantern-v12/000006','receipt binding')
    require(v['outer']['manifest_entries']==3364 and v['outer']['archive_members']==3365 and v['outer']['manifest_sha256']==r[V12]['manifest_sha256'],'receipt inventory')
    require((inputs/(V12+'.sha256')).read_bytes()==(r[V12]['sha256']+'  '+V12+'\n').encode(),'sidecar')
    return r
if __name__=='__main__':
    print(json.dumps(verify(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None),sort_keys=True,indent=2))
