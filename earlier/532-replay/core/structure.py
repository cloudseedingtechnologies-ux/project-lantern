import sys,json,csv
from pathlib import Path
from collections import Counter,defaultdict
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'core'))
from many import generate,active,need
from gram import assess,split
from count import count
from bands import bands
def simplex(n,slack=0):
    # n=16 or 64, scaled X = n e_i - 1_n. Norm at a vertex
    # with k unit masses is sqrt(n*k*(n-k)). Max at k=n//2.
    # choose a fixed aggregate of zero residual with headroom sqrt(n^3/4)
    h={16:32,64:256}[n]+slack
    return [(1,1,(0,)*64,h)]+[(0,1,tuple((n if i==j else 0)-int(j<n) for j in range(64)),0) for i in range(n)]
def run():
    out={}
    for n in (16,64):
        rows=simplex(n)
        r=assess(rows,4) if n==16 else None
        a=count(rows);b=count(simplex(n,-1))
        need(a==0 and b>0 and (r is None or r['upper']>0),'simplex')
        out[str(n)]=dict(old=split(rows),depth4=r,count=a,below=b)
    records=defaultdict(Counter)
    with (base/'results'/'many.csv').open() as f:
        for row in csv.DictReader(f):
            case=[active(int(row['A']))]+generate(int(row['n']),row['kind'],int(row['seed']))
            rank=count(case)
            ok=rank is not None and rank<=0
            small=bool(int(row['gram0']))
            two=bool(int(row['gram2']))
            need(not ok or row['safe']=='1','false positive')
            for key in [row['group'],row['group']+'_'+row['n']]:
                records[key].update(dict(n=1,rank=ok,with_g0=ok or small,with_g2=ok or two))
    orth=[]
    for n in (8,16,32,63):
        p=generate(n,'orth',7700+n)
        a=1
        while not bands([active(a)]+p)['passed']:a+=1
        check=bands([active(a)]+p)
        need(check['orthogonal'] and not bands([active(a-1)]+p)['passed'],'orthogonal')
        orth.append(dict(n=n,A=a,totals=check['states'],upper=check['upper'],previous=bands([active(a-1)]+p)['upper'],old=split([active(a)]+p)))
    return dict(simplex=out,counts=records,orth=orth)
if __name__=='__main__':print(json.dumps(run(),indent=2,sort_keys=True))
