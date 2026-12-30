"""Physical streams, public decisions and raw-byte binding. Writes only on explicit invocation."""
from pathlib import Path
import csv,hashlib,json,lzma,sys,os
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(H),str(R/'demand_panel')]
import pin
from generate import cases
TAGS='mix trial grid ctrl Witness Low Marked Higher Again Apex Four All Seal SealGrid Relay RelayGrid Side Fixed'.split()
OLD=dict(mix='Mix',trial='Trial',grid='Grid',ctrl='Controls',Witness='Witness',Low='Low',Marked='Marked',Higher='Higher',Again='Again',Apex='Apex')
PIN3='3fe78ec3219e8fa8d441ac9a317694b915dc1a9bd3897640fd929157d76c7bc2'
def need(t,m):
    if not t:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def get(f):return json.loads(Path(f).read_bytes())
def dumps(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def dump(f,x):
    with Path(f).open('x')as g:g.write(dumps(x)+'\n')
def listing(folder):
    return {f.name:sha(f.read_bytes())for f in sorted(folder.iterdir())if f.is_file()and f.name!='receipt.json'}
def read(folder):
    a=get(folder/'receipt.json')
    need(a['files']==listing(folder),'input manifest')
    with lzma.open(folder/'raw.xz')as f:
        for meta in get(folder/'streams.json'):
            b=f.read(20480)
            need(len(b)==20480 and sha(b)==meta['raw'],'raw pin')
            yield meta,b
        need(not f.read(1),'extra stream')
def write(dest,meta):
    dest.mkdir()
    h=set()
    rows=[]
    with lzma.open(dest/'raw.xz','xb',preset=2)as f:
        for y,b in meta:
            need(len(b)==20480 and sha(b)==y['raw'] and b not in h,'raw stream')
            h.add(b)
            need(len(set(y['queries']))==len(y['queries']) and all(type(q)is int and 1<=abs(q)<=16 for q in y['queries']),'query')
            rows.append(y)
            f.write(b)
    dump(dest/'streams.json',rows)
    r=dict(streams=len(rows),requests=sum(len(y['queries'])for y in rows),files=listing(dest))
    dump(dest/'receipt.json',r)
    need(len(list(read(dest)))==len(rows),'reread')
    print(dumps(r))
def challenge(dest):
    b=bytes.fromhex(pin.check())
    a=list(cases(b))
    need(len(a)==64 and a==list(cases(b))and all(len(q)==32 for n,f,r,q in a),'new')
    write(dest,[(dict(name=n,family=f,queries=q,raw=sha(x),scope='new'),x)for n,f,x,q in a])
def rows(f):
    with f.open()as f:yield from csv.DictReader(f)
def verify(f,expected):
    b=(f/'SHA256SUMS').read_bytes()
    need(sha(b)==expected,'parent manifest')
    return {line[66:]:line[:64]for line in b.decode().splitlines()}
def parents(parent,current,dest):
    pa=verify(parent,get(current/'source'/'Lantern-Desktop-Port32-v1.0.0-verification.json')['archive']['manifest_sha256'])
    pb=verify(current,PIN3)
    meta=[];seen=set()
    for tag in TAGS:
        old=tag in OLD
        loc=parent if old else current
        src=loc/'records'/('ad'+OLD.get(tag,tag))
        sig=lambda x,base,inventory:need(sha(x.read_bytes())==inventory[x.relative_to(base).as_posix()],'source '+str(x))
        for k in ['streams.xz','streams.json']:sig(src/k,loc,pa if old else pb)
        raw=lzma.decompress((src/'streams.xz').read_bytes())
        info=get(src/'streams.json')
        need(len(raw)==20480*len(info),'length')
        z=current/'records'/('w'+tag)/'ledger.csv'
        sig(z,current,pb)
        costs={(r['name'],r['raw'],int(r['q'])):[r['tree'],r['result'],r['words'],int(r['credits'])]for r in rows(z)}
        extra={}
        if tag not in ('Side','Fixed'):
            p=loc/'records'/('ja'if tag=='mix'else 'j'+tag)/'ledger.csv'
            sig(p,loc,pa if old else pb)
            extra={(r['name'],r['raw'],int(r['q'])):[r['tree'],r['result'],r['words'],int(r['credits'])]for r in rows(p)if r['method']=='Swift'}
        if tag in ('trial','Four','Seal','Relay','Fixed'):continue
        for i,r in enumerate(info):
            b=raw[20480*i:20480*(i+1)]
            h=sha(b)
            need(h==r['raw']and h not in seen,'duplicate')
            seen.add(h)
            lookup=[(r['name'],h,q)for q in r['queries']]
            m=dict(scope=tag,name=r['name'],family=r['family'],raw=h,queries=r['queries'],
                   zero=[costs[k]for k in lookup],swift=[extra[k]for k in lookup]if extra else [])
            meta.append((m,b))
    need(len(meta)==1551 and sum(len(e['queries'])for e,_ in meta)==13152,'historical')
    write(dest,meta)
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1]=='new':challenge(Path(sys.argv[2]))
    elif sys.argv[1]=='parent':parents(*map(Path,sys.argv[2:]))
    else:raise ValueError('usage')
