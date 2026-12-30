"""Build one crosswalk without importing the two comparison stacks together."""
import csv,json,lzma,sys,struct,hashlib,runpy
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
ROOT=BASE.parent
def need(x,why):
    if not x: raise ValueError(why)
def digest(x):return hashlib.sha256(x).hexdigest()
def from_a():
    sys.path.insert(0,str(BASE/'upstream'))
    import compare as a
    rec=list(a.inputs(json.loads((BASE/'upstream/draw24.json').read_bytes())['seed']))
    need(len(rec)==416,'inputs')
    for panel,name,fam,m,rows,qs in rec:yield panel,name,fam,m,a.wire(rows),tuple(qs),4
def from_d():
    sys.path.insert(0,str(ROOT/'study'))
    import sources as r,freeze
    r.pin_originals()
    freeze.check()
    seed=bytes.fromhex(json.loads((ROOT/'seed.json').read_text())['hex'])
    for item in r.data('dev'):
        r.inputs_check(item)
        panel,name,*etc=item
        yield {'fresh':'astra','prospective':'cobalt'}.get(panel,panel),name,*etc
    for item in r.data('blind',seed):
        r.inputs_check(item)
        _,name,*etc=item
        yield 'desktop',name,*etc
def extra():
    for q in (-16,16):
        for k in range(-128,128):
            u,v=(65,-63) if q>0 else (-63,65)
            row=struct.Struct('<5h')
            raw=(row.pack(k,u,0,0,0)+row.pack(k+1,v,0,0,0)).ljust(20480,b'\0')
            yield 'sweep',('neg'if q<0 else'pos')+str(k+128),'nearby',7,raw,(q,),1
def write(p,data):
    index=[];seen=set()
    with lzma.open(p/'streams.xz','xb',preset=3)as f:
        for panel,n,fam,m,raw,qs,reuse in data:
            need(len(raw)==20480 and (panel,n)not in seen,'duplicate')
            need(len(qs)==len(set(qs))and all(1<=abs(q)<=16 for q in qs),'query')
            seen.add((panel,n))
            index.append(dict(panel=panel,name=n,family=fam,m=m,raw=digest(raw),queries=qs,reuse=reuse))
            f.write(raw)
    with(p/'streams.json').open('x')as f:json.dump(index,f,indent=2,sort_keys=True);f.write('\n')
    print(p,len(index),sum(len(x['queries'])for x in index))
def read(p):
    with lzma.open(p/'streams.xz','rb')as f:
        for i in json.loads((p/'streams.json').read_bytes()):
            raw=f.read(20480)
            need(len(raw)==20480 and digest(raw)==i['raw'],'rows')
            yield i['panel'],i['name'],i['family'],i['m'],raw,tuple(i['queries']),i['reuse']
        need(f.read(1)==b'','trailing')
def join(a,d):
    idx={}
    for r in read(a):idx[r[:2]]=r
    k=0
    for r in read(d):
        if r[0]!='desktop':
            w=idx.pop(r[:2])
            need(w==r,'physical mismatch '+repr(r[:2]))
            k+=1
    need(k==352 and len(idx)==64 and all(r[0]=='new'for r in idx),'crosswalk')
    yield from read(a)
    yield from (r for r in read(d)if r[0]=='desktop')
    yield from extra()
if __name__=='__main__':
    dest=Path(sys.argv[2]);dest.mkdir(mode=0o700)
    op=sys.argv[1]
    if op=='A':data=from_a()
    elif op=='D':data=from_d()
    elif op=='join':data=join(*map(Path,sys.argv[3:]))
    elif op=='challenge':
        sys.path.insert(0,str(BASE/'paired'))
        import agreement
        seed=agreement.seed()
        gen=runpy.run_path(str(BASE/'scalar_trial/generator.py'))
        data=gen['generate'](seed)
    else:raise ValueError('mode')
    write(dest,data)
