"""Check pinned Astra archives and unpack into new independent directories. No imported supplier modules."""
from pathlib import Path
import hashlib,io,sys,os,stat,zipfile,re,json
from collections import Counter
def need(v,msg):
    if not v:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,b):
    with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    need(p.read_bytes()==b,'reread '+str(p))
def dump(p,obj):save(p,(json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode())
def verify(path,pin,expected=None,path_prefix=''):
    b=path.read_bytes()
    need(sha(b)==pin,'ZIP checksum')
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        names=z.namelist()
        need(len(names)==len(set(t.casefold() for t in names)) and sum(v.file_size for v in z.infolist())<200000000,'members')
        for i in z.infolist():
            need(all(a not in ('.','..','') for a in i.filename.split('/')) and '\\' not in i.filename and not (i.flag_bits&1)
                and not stat.S_ISLNK(i.external_attr>>16) and i.filename.startswith(path_prefix),'member '+i.filename)
        need(z.testzip() is None,'CRC')
        data={n[len(path_prefix):]:z.read(n) for n in names}
    lines=data['SHA256SUMS'].decode().splitlines()
    need(len(lines)+1==len(data) and (expected is None or expected==len(lines)),'count')
    checks={l[66:]:l[:64] for l in lines if l[64:66]=='  '}
    need(len(checks)==len(lines) and checks=={k:sha(v) for k,v in data.items() if k!='SHA256SUMS'},'manifest')
    return data,dict(zip=path.name,bytes=len(b),sha256=pin,crc='PASS',members=len(data),manifest_hashes=len(checks),manifest_sha256=sha(data['SHA256SUMS']))
def extract(files,target):
    target.mkdir(mode=0o700,exist_ok=False)
    for f,b in files.items():
        p=target/f
        need(p.resolve().is_relative_to(target.resolve()),'member')
        p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        save(p,b)
PINS={'astra':('Lantern_v2_3_Cross_Page.zip','60b844f27f4a0fe9427fa6d91e4278d12cdf4cadd8f99285e5240b258b520030',92),
      'cobalt':('Lantern_v2_3_CrossPageCancellation_HStack_HTight_Lean55_2026-12-28.zip','af965ed2bf024beb5d4597f2540ffa1d31932747011bb53cd703271be927cc0c',42),
      'old':('Lantern_v2_2.zip','b68767a8f29d929af09953d5f925602977edc4cf0d32589dce42ee230a572a78',85)}
def input_one(k):
    fn,pin,expected=PINS[k]
    path=Path('input/archives')/fn
    side=path.with_suffix('.zip.sha256')
    need(side.read_bytes()==(pin+'  '+path.name+'\n').encode(),'sidecar')
    data,r=verify(path,pin,expected)
    extract(data,Path('input')/k)
    r['sidecar_sha256']=sha(side.read_bytes())
    dump(Path('input')/(k+'.json'),r)
    print(json.dumps(r))
if __name__=='__main__':
    os.umask(0o077)
    for case in sys.argv[1:] or PINS:input_one(case)
