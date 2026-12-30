"""Exploratory input capacity checks. Historical rows tested without any reader."""
from pathlib import Path
import json,struct,sys,runpy,math,itertools
N=Path(__file__).resolve().parent.parent/'marked_probe'
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pilot import F,base,apply
def tabulate(raw):
    counts=[0]*256
    cols=[[0]*256 for _ in range(4)]
    for k,*v in struct.iter_unpack('<5h',raw):
        counts[k+128]+=1
        for i,u in enumerate(v):cols[i][k+128]+=u
    return counts,cols
def inventory():
    H=[[(-1)**((i&j).bit_count())for j in range(4)]for i in range(4)]
    heads={}
    for label,src,fn in [('mass','row','pair'),('side','form','streams'),('first','higher/family','cases'),('later','apex/family','cases')]:
        reports=[]
        for id,raw in enumerate(runpy.run_path(str(N/(src+'.py')))[fn]()):
            counts,cols=tabulate(raw)
            if label=='side'and id==0:
                if cols[:2]!=json.loads(Path(__file__).with_name('side.json').read_bytes()):raise ValueError('basis')
            branches=[]
            for t in [1,-1]:
                need=[max(abs(sum(v[i]*u*(t if i==0 else 1)for i,u in enumerate(h)))for h in H)-128*m for v,m in zip(zip(*cols),counts)]
                branches.append(dict(s=t,overfull=sum(x>0 for x in need),extra_rows=sum(max(0,(x+127)//128)for x in need)))
            reports.append(branches)
        heads[label]=reports
    d,e,(x,y,z,w)=json.loads((N/'candidate.json').read_bytes())
    lim=[128*min(i,j)-abs(k)for i,j,k in zip(d,e,x)]
    def attempt(seq):
        q=y[:]
        for n,s,t in seq:
            for j,u in enumerate(base(n),s):q[j]+=t*u
        return sum(abs(v)>l for v,l in zip(q,lim))
    def options(first):return [(j,k,t)for j in range(first,44)for k in range(257-len(base(j)))for t in (1,-1)]
    best=min((attempt([z]),z)for z in options(37))
    pairs=[t for t in itertools.combinations(options(39),2)if not attempt(t)]
    patch=[(40,9,-1),(42,3,-1),(40,16,1)]
    return dict(earlier_four_lanes=heads,overfull_xy=attempt([]),best_single=best,
                capacity_only_pairs=pairs,selected_three=patch,patched_overfull=attempt(patch))
if __name__=='__main__':print(json.dumps(inventory(),indent=2,sort_keys=True))
