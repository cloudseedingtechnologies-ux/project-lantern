"""Development counterexample. Change unrelated coordinates, preserving two delicate coordinates."""
import sys,lzma,json,hashlib
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent/'after13')]
import harbor,contact_check as C
from harbor import need,sha,ck
from assay import dumps,tag,fmt
import measure,stripe_oracle as D0
def examples(src):
    d=src/'fvalley'
    need(sha((d/'receipt.json').read_bytes())=='1f91c9e43a8b65dd79a565148039c5229f3f289bf455483f3a72849cc569e1bb','input')
    w=lzma.decompress((d/'wires.xz').read_bytes())
    for idx,a,b,lanes in [(4,5,3,(2,3)),(7,-9,7,(0,3)),(17,7,-6,(1,3))]:
        orig=w[20480*idx:20480*(idx+1)]
        need(sha(orig)==json.loads((d/'streams.jsonl').read_text().splitlines()[idx])['raw'],'raw')
        srcrows=ck.old.unpack(orig)
        for alt in range(3):
            for reflect,swap in ((1,0),(-1,1)):
                rows=[]
                for j,(x,y,*v)in enumerate(srcrows):
                    # Constant or smoothly modulated. No pressure-lane value is changed.
                    h=0 if alt==0 else (j*5)%37-18
                    l=0 if alt==0 else (j*7)%25-12
                    if alt==2:h,l=h-42,l+52
                    u,t=(y,x)if swap else (x,y)
                    rows.append((reflect*u,t,64+h,v[lanes[0]],-64+l,v[lanes[1]]))
                s,t=(b,a)if swap else (a,b)
                labels=[(reflect*s,t),(-reflect*s,-t)]
                totals=[sum(z[j+2]for z in rows)for j in range(4)]
                yield f'masked{idx:02d}-{alt}-{swap}',rows,labels,totals
def main(src,*modes):
    models={'Harbor':harbor}
    if 'alt'in modes:
        import compass
        models.update(Compass=compass)
    summary=Counter()
    for name,rows,queries,totals in examples(src):
        raw=ck.old.pack(rows)
        t=measure.taylor.Original(measure.independent.pack(raw))
        ref=[D0.truth(rows,q)for q in queries]
        results={}
        for key,lib in models.items():
            for bank in lib.ENGINES:
                reader,bill=lib.build(raw,len(queries),bank)
                desc=key+bank
                h=Counter()
                C.inspect(rows,reader,bill,h)
                tests=[]
                for q,j in zip(queries,ref,strict=True):
                    p=t.check(*q,None)
                    need(j['words']==tuple(p['nearest'])and j['gate']=='YES'and p['feasible']=='POSSIBLE','reference')
                    res=lib.ask(reader,*q)
                    item=measure.assess(res,dict(id=name,q=q),p,j['words'])
                    cut=measure.probe(res,lambda n:lib.ask(reader,*q,n))
                    tests.append(dict(**item,q=q,cut=cut,trace=tag(res),nearest=fmt(j['words'])))
                    for col in ('miss','sign','cert','v','b'):summary[desc+'_'+col]+=item[col]
                    summary[desc+'_'+item['y']]+=1
                results[desc]=dict(tests=tests,checked=h,bill=bill)
        print(dumps(dict(id=name,raw=sha(raw),totals=totals,results=results)),flush=True)
    print(dumps(summary))
if __name__=='__main__':main(Path(sys.argv[1]),*sys.argv[2:])
