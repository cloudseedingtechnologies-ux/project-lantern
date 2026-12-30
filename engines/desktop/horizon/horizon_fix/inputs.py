"""Recover exact 2D inputs from authenticated subsets of the previous Orbit release."""
from pathlib import Path
import lzma,json,hashlib,csv,sys
from itertools import groupby
DIR=Path(__file__).resolve().parent
sys.path.insert(0,str(DIR))
from spectrum import need,sha,old
import hybrid as hy
SRC=DIR.parent/'prior10'
MAN='ebaa2c8dc9f514872df0c295fafcc8048e3673aec23572cb063e5edafb5ca82d'
PREV='2d2febbb001355944573781ae0222165f7b9cdf0e3d3828ef7dc260a9766c359'
def archive():
    m=(SRC/'orbit.manifest').read_bytes()
    r=json.loads((SRC/'orbit.json').read_bytes())
    need(r['archive']['sha256']==PREV and sha(m)==MAN==r['archive']['manifest_sha256'],'record')
    pins={s[66:]:s[:64]for s in m.decode().splitlines()}
    rel=[p for p in (SRC/'records').rglob('*')if p.is_file()]
    need(len(rel)==25 and len(pins)==302,'prior inventory')
    for p in rel+[SRC/k for k in ('README.md','ARGUMENT.md','HANDOFF.md')]:
        need(sha(p.read_bytes())==pins[str(p.relative_to(SRC))],'source '+str(p))
    return pins
def earlier(ids):
    archive()
    for cohort in ids:
        src=SRC/'records'/cohort
        wire=lzma.decompress((src/'wires.xz').read_bytes())
        with lzma.open(src/'decisions.csv.xz','rt')as f:
            calls=groupby(csv.DictReader(f),lambda x:x['id'])
            streams=list(csv.DictReader((src/'streams.csv').open()))
            need(len(wire)==len(streams)*20480,'size')
            for i,line in enumerate(streams):
                uid,items=next(calls)
                need(uid==line['id'],'alignment')
                raw=wire[i*20480:(i+1)*20480]
                need(sha(raw)==line['raw'],'raw')
                tests=[]
                for j,rows in groupby(items,lambda x:x['ordinal']):
                    m={x['method']:x for x in rows}
                    q=m['Switch']
                    need(len(m)==7 and int(j)==len(tests)+1,'queries')
                    tests.append((int(q['a']),int(q['b']),m))
                need(len(tests)==int(line['queries']),'address count')
                group='old'if cohort.startswith('oarc')else 'orbit32'if cohort=='ofresh'else 'larger'
                yield uid,group,line['name'],line['family'],raw,tests,line
            need(next(calls,None)is None,'stream tail')
def controls():
    from runpy import run_path
    path=DIR.parent/'budget480/deliver/contact.py'
    need(sha(path.read_bytes())=='7f53fcdf8e3028f0aa796b1f604c1c4f22d27c58a261afa5a07189c14c8aed3f','contact')
    src=run_path(str(path))
    for i,start in enumerate((*src['STARTS'],-638,-630)):
        for bit in range(2):
            rows=src['rows'](start,bool(bit));fold=i>=4
            if fold:
                data=[]
                for x,y,*v in rows:
                    a,b=divmod(15*x+y+128,4)
                    data.append((a,b-128,*v))
                rows=data
            a=4 if fold else 15
            yield 'fixed%02d'%(i*2+bit),'controls',str(start),('fold'if fold else'original')+('-sign'if bit else'-tie'),old.pack(rows),[
                (a,1,None),(-a,-1,None),(a,-1,None),(-a,1,None)],None
