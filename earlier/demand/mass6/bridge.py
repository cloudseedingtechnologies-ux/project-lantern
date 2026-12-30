"""One-lane extensions by exchanging a zero row before compensation."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from linear import *
def generate(folder,q,d,reps,draw):
    w=weights(q);G=ladder(q,12)
    selected=sorted([(p,price(p),mass(w,p))for p,a in bank().items()if a==d and price(p)<1370],key=lambda r:(r[1],-r[2]))
    if not selected:return
    best=None;trials=0
    for p,c,h in sorted(selected,key=lambda x:log2(x[2])-(len(x[0])*q/355)-x[1]/77,reverse=True)[:2]:
        diff=pad(p,257-len(p));goal=mass(w,diff)
        for h0 in range((2048-c)//257,1,-1):
            z0=init(q,d,diff,w,h0,reps)
            if not z0:continue
            for i,z in enumerate(z0):
                N=z[0];base=add(negative(diff),[max(1,cp(x))for x in N])
                spare=sub(z[1],base)
                for rep in range(draw):
                    k=(176+(i+rep*133)*33)%257
                    j=(127+(rep*57+i)*67)%257
                    if not spare[k]or j==k:continue
                    t=z[1].copy();t[k]-=1;t[j]+=1
                    v=(N,t,z[2]+w[k]-w[j],z[3],z[4])
                    r,stat=tryit(G,goal,w,v,diff,N)
                    trials+=1
                    if r:
                        u=add(r,diff)
                        proof=make.verify([make.wire(s,N,1)for s in(r,u)],q)
                        print('PASS',d,q,c,h0,i,rep,trials,proof['nonzero_rows'],[a['relative_gap'][0]/proof['gap_denominator']for a in proof['rows']],flush=True)
                        spec=dict(q=q,degree=d,values=N,count0=r,count1=u)
                        with (folder/f'linear{d}q{q}.json').open('x')as f:f.write(json.dumps(spec,separators=(',',':'))+'\n')
                        return
                    s=stat[1]-log2(goal)+512
                    if best is None or s<best:best=s
            print('tried',d,q,c,h0,trials,round(best,4)if best else None,flush=True)
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir()
    for v in sys.argv[2:]:generate(out,*map(int,v.split(',')))
