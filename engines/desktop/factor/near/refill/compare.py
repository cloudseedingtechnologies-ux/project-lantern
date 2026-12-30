"""Run the five precommitted additions. Independent grade is a separate pass.
An isolated entrypoint avoids the Astra and Desktop namespaces colliding.
"""
from pathlib import Path
import sys,csv,lzma,json,os,struct,types
from collections import Counter
H=Path(__file__).resolve().parent
N=H.parent
sys.path.insert(0,str(H))
import refill as f,peak
from refill import need,mirror,lens,slim
from export import read,digest
from device import list_code
sys.path.insert(0,str(N/'reserve'))
import reader,roster
LABELS=('Refill498','Quick99','Quick99R','Peak354','Peak354R')
OTHERS=('Guarded','Reserve','Shelf32','Swift')
def put(file,rows):
    with file.open('x',newline='')as out:
        x=csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n');x.writeheader();x.writerows(rows)
def dump(obj):return (json.dumps(obj,sort_keys=True,separators=(',',':'))+'\n').encode()
def fmt(words):return ' '.join('%04x'%x for x in words)
def packhashes(p):
    return {k.name:digest(k.read_bytes())for k in sorted(p.iterdir())}
def machine(all_methods=False):
    z=f.rom()
    need(digest(z)=='6e5f22d611ec3c28f723b5690540acfb2edb210d789998ffa0670413d3fdaa09','rom')
    if all_methods:
        b=mirror.parity_rom(lens.make())
        v=reader.table(b)
        sw=roster.rom('Swift')
        beam=mirror.beam.build
        fast=types.FunctionType(beam.__code__,dict(beam.__globals__,raw_bins=mirror.grouped,
                                                  survey=lambda g,buf,m:mirror.paired(g,m,buf)))
    def seal(t,raw):
        if t=='Refill498':return f.build(raw,z)
        if t in LABELS:return peak.build(raw,z,t.startswith('Quick'),t.endswith('R'))
        if t=='Guarded':return slim.build(raw,b)
        if t=='Reserve':return reader.build(raw,v,t)
        if t=='Shelf32':return fast(raw,b,t)
        if t=='Swift':return roster.build(t,raw,sw)
        raise ValueError('method')
    def visit(t,p,q,cap=24576):
        if t=='Refill498':return f.read(p,z,q,cap)
        if t in LABELS:return peak.read(p,z,q,cap,t.endswith('R'))
        if t=='Guarded':return slim.read(p,b,q,cap,True)
        if t=='Reserve':return reader.read(p,v,q,t,cap)
        if t in ('Shelf32','Swift'):return roster.read(t,p,b if t=='Shelf32'else sw,q,cap)
        raise ValueError('method')
    return z,seal,visit
def run(src,dst):
    dst.mkdir(mode=0o700)
    table,seal,visit=machine()
    rows=[];meta=[];limits=Counter()
    with lzma.open(dst/'packets.xz','xb',preset=2)as pk,lzma.open(dst/'events.jsonl.xz','xb',preset=2)as events:
        for p,n,fam,m,raw,qs,_ in read(src):
            h=digest(raw)
            trees={t:seal(t,raw)for t in LABELS}
            for t,tr in trees.items():
                ident=digest(tr)
                need(len(tr)==15872,'size')
                if t.endswith('R'):need(tr[:512]==trees[t[:-1]][:512],'prefix')
                pk.write(tr)
                meta.append(dict(panel=p,name=n,family=fam,raw=h,method=t,tree=ident,marks=tr[0]&63,
                         variable=int(bool(tr[0]&64)),bitmaps=int(bool(tr[0]&128)),width=tr[1],active=4-(tr[2]&15).bit_count()))
                for q in qs:
                    a=visit(t,tr,q)
                    result=a['outcome'];charge=a['credits']
                    need(not a['denied']and 0<charge<=24576 and a['attempts']<=4,'full')
                    need(visit(t,tr,q,charge)==a,'equality cap')
                    for cap in (charge-1,0):
                        u=visit(t,tr,q,cap)
                        need(u['denied']and u['outcome']=='HOLD'and u['credits']<=cap and not u['words'],'short cap')
                        limits[t]+=1
                    evt=dump(dict(panel=p,name=n,family=fam,raw=h,method=t,tree=ident,q=q,event=a))
                    events.write(evt)
                    rows.append(dict(panel=p,name=n,family=fam,raw=h,method=t,tree=ident,q=q,result=result,
                         words=fmt(a['words']),credits=charge,attempts=a['attempts'],visits=len(a['visits']),
                         opens=len(a['opens']),table_bytes=a['table_bytes'],wide=a['units']['wide'],
                         first=a['trace'][0]['fraction'],last=a['trace'][-1]['fraction'],proof=digest(evt)))
    put(dst/'ledger.csv',rows);put(dst/'builds.csv',meta)
    note=dict(methods=LABELS,inputs=packhashes(src),data=packhashes(dst),rows=len(rows),streams=len(meta)//5,denial_counts=limits)
    (dst/'sealed.json').write_bytes(dump(note))
    print(json.dumps(dict(rows=len(rows),denial_counts=limits),sort_keys=True))
if __name__=='__main__':
    os.umask(0o077)
    run(*map(Path,sys.argv[1:]))
