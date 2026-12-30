"""Independent post-draw simplification. Only evaluate proportionality on nonzero lanes.
Works for validated Duet seals. The scripts use activated public data, with startup separate.
"""
from pathlib import Path
import sys,csv,ast,hashlib
from collections import Counter
H=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(H/'duet8'))
import grade as g,duet as d,bill
from meter import Meter
from inputs import sha,dumps,need,read

def _fused(entries):
    z=0
    t=0
    first=entries[0][1]
    for j in range(1,5):
        if all(r[j]==0 for k,r in entries):
            z=z+(1<<(j-1))
            t=t+(1<<(j-1))
        elif all(r[j]*first[0]==first[j]*r[0]for k,r in entries):
            t=t+(1<<(j-1))
    return z,t

def compute(raw,public):
    rows=d.branch.relay._group(raw)
    entries=d.branch._used(rows)
    mask,prop=_fused(entries)
    if mask==15:return (bytes([15])+bytes(255))*32+bytes(7680)
    p=d.reader._program(entries,mask,prop,d.reader.TABLE)
    return d._run(p,'Duet',public,rows,dict(d.PLAIN,_allzero=lambda z:False))

def counter():
    tree=ast.parse(Path(__file__).read_bytes())
    tree.body=[bill.Transform().visit(n)for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='_fused']
    need(len(tree.body)==1,'cost coverage')
    return compile(ast.fix_missing_locations(tree),'<fused checks>','exec')
def profile(raw,metered):
    g0=d.branch.relay._group(raw)
    old,new=Meter(10**7),Meter(10**7)
    prior=bill.bind(old)
    fresh={'_op':new.op}
    exec(metered,fresh)
    e=prior['_used'](g0)
    r=prior['_masks'](e)
    need(r==fresh['_fused'](e),'masks')
    j=len(e)
    need(old.credits==257+new.credits+5*j*r[0].bit_count(),'removed comparisons')
    if r[0]==15:need(30720+257+new.credits+1==31002+4*j,'mask')
    return j,r[0],old.credits-257-new.credits

def check(root):
    tab=d.Session().public
    sheet=list(csv.DictReader((root/'tables/seals.csv').open()))
    base={r['raw']:r for r in sheet}
    need(len(sheet)==len(base)==1775,'inventory')
    def cases():
        for a,r,b,p in g.history(root/'prior'):yield a,r,b
        for r,b in read(root/'records/dnew'):yield 'Duet',r,b
    calc=counter()
    out=[]
    for panel,r,b in cases():
        k=sha(b)
        z=base.pop(k)
        result=compute(b,tab)
        need(sha(result)==z['tree'] and r['raw']==k,'packet')
        old=int(z['Duet'])
        j,mask,save=profile(b,calc)
        fee=31002+4*j if mask==15 else old-save
        need(fee<=old and j==int(z['keys']) and mask==int(z['mask']),'no price regression')
        out.append(dict(raw=k,name=r['name'],panel=panel,packet=z['tree'],fee=fee,base=old,eager=int(z['EagerReuse']),savings=old-fee,mask=mask))
    need(not base,'coverage')
    def stats(xs):
        c=Counter()
        for r in xs:
            c.update({k:r[k]for k in ('fee','savings','base','eager')})
            c['active_saving']+=(r['mask']!=15)*r['savings']
            c['wins']+=r['fee']<r['base']
            c['ties']+=r['fee']==r['base']
            c['losses']+=r['fee']>r['base']
            c['losses_vs_eager']+=r['fee']>r['eager']
            c['wins_vs_eager']+=r['fee']<r['eager']
        return dict(c)
    print(dumps(dict(fresh=stats(x for x in out if x['panel']=='Duet'),combined=stats(out),rows=out)))
if __name__=='__main__':check(Path(sys.argv[1]).resolve())
