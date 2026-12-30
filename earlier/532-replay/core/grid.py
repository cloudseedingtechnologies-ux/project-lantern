import sys
from pathlib import Path
from itertools import product
from collections import Counter
import csv,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gram import split,assess,pair
def need(x):
    if not x:raise ValueError('grid mismatch')
def grid():
    stats=Counter()
    q=list(product((-64,-32,-16,-8,0,8,16,32,64),(0,4,12),(0,1,2)))
    extra=[]
    for geom,A,(k,j,l),(m,r,b) in product((0,1),(1,2,4,8,16),q,q):
        pages=[(2*A,2*A,(-1,0),10),(l,2,(k,0),10-j),(b,2,(0,m) if geom else (m,0),10-r)]
        worst=max((-2*A+i*k+(1-geom)*o*m)**2+(geom*o*m)**2-(20*A+i*(10-j)+o*(10-r))**2
                  for i,o in product((l,2),(b,2)))
        guard=20*A+min(l*(10-j),2*(10-j))+min(b*(10-r),2*(10-r))
        good=worst<=0 and guard>=0
        old=split(pages)
        new=pair(pages)
        mat=assess(pages)
        need(new==good==(mat['verdict']=='PASS') and (not old or new))
        if guard>=0:need(mat['upper']==4*worst)
        naive=mat.get('raw',1)<=0
        if new and not old:
            need(geom==1)
            extra.append((A,k,j,l,m,r,b))
        stats.update(dict(rows=1,safe=good,old=old,raw=naive,raw_extra=naive and not old,
                          pair=new,new_extra=new and not old,unsafe_pass=new and not good,
                          new_boundary=new and not old and worst==0,unsafe=not good))
    with (Path(__file__).resolve().parents[1]/'independent'/'held.csv').open() as f:
        expected=[tuple(map(int,row)) for row in list(csv.reader(f))[1:]]
    need(sorted(extra)==expected and len(set(extra))==532)
    return dict(stats,independent_rows_identical=True)
if __name__=='__main__':print(json.dumps(grid(),sort_keys=True,indent=2))
