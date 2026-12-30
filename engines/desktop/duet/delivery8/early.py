"""Post-draw. Elide the setup of every low and high program on a fully zero grouped stream.
Pass in the verified public bytes once per batch. Use with a known original and external pins.
"""
from pathlib import Path
import sys,os,csv,json
from collections import Counter
H=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(H/'duet8'))
import grade as g
from duet import need,branch,reader,_run,Session
from inputs import dumps,sha,read
ORDER=(128,)+tuple(j for i in range(1,129) for j in (128-i,128+i))
def _active(rows):
    for k in ORDER:
        for v in rows[k][1:]:
            if v!=0:return True
    return False
def early(raw,public):
    rows=branch.relay._group(raw)
    if not _active(rows):
        return (bytes([15])+bytes(255))*32+bytes(7680)
    e=branch._used(rows)
    packet=reader._program(e,*branch._masks(e),reader.TABLE)
    return _run(packet,'Duet',public,rows)
def check(root):
    tab=Session().public
    sheet=list(csv.DictReader((root/'tables/seals.csv').open()))
    base={r['raw']:r for r in sheet}
    need(len(sheet)==len(base)==1775,'inventory')
    out=[]
    def stream():
        for a,r,b,p in g.history(root/'prior'):yield a,r,b
        for r,b in read(root/'records/dnew'):yield 'Duet',r,b
    for panel,r,b in stream():
        key=sha(b)
        m=base.pop(key)
        result=early(b,tab)
        need(r['raw']==key and sha(result)==m['tree']and m['panel']==panel,'packet')
        import struct
        values={}
        for k,*w in struct.iter_unpack('<5h',b):
            old=values.get(k,[0]*4)
            values[k]=[a+c for a,c in zip(old,w)]
        costs=[4*ORDER.index(128+k)+i+1 for k,w in values.items()for i,v in enumerate(w)if v]
        stop=min(costs,default=1028)
        need((not costs)==(m['mask']=='15'),'mask')
        price=(int(m['Duet']) if costs else 30720)+stop+1
        out.append(dict(name=m['name'],raw=key,panel=panel,packet=m['tree'],original=int(m['Duet']),eager=int(m['EagerReuse']),
            extra_test=stop+1,zero=int(not costs),modified=price))
    need(not base,'all raw')
    def summary(T):
        k=Counter()
        for r in T:
            k.update({n:r[n]for n in ('original','eager','modified','extra_test','zero')})
            k['better_than_eager']+=int(r['modified']<r['eager'])
            k['worse_than_eager']+=int(r['modified']>r['eager'])
            k['new_losses_vs_eager']+=int(r['original']<=r['eager']<r['modified'])
            k['losses_removed']+=int(r['modified']<=r['eager']<r['original'])
            k['losses_vs_duet']+=int(r['modified']>r['original'])
            k['wins_vs_duet']+=int(r['modified']<r['original'])
            k['n']+=1
        return dict(k)
    print(dumps(dict(fresh=summary(r for r in out if r['panel']=='Duet'),combined=summary(out),rows=out)))
if __name__=='__main__':check(Path(sys.argv[1]).resolve())
