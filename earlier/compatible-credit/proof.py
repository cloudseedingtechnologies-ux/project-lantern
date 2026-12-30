"""Independent proof reader for positive decisions. Reprojects the physical
midpoint and credit after every substitution. Does not call the optimizer
or consult oracle labels to verify any pass. Proofs may be read sequentially."""
import json,runpy,sys
from pathlib import Path
def verify(p,D,it):
    U,c=p['U'],p['c'];n=len(c)
    if D<sum(abs(a) for a in c):raise ValueError('credit')
    def val(v,t):return sum(x*x for x in v)-t*t
    def step(v,t,i,z):return [a+z*b for a,b in zip(v,U[i])],t+z*c[i]
    diag=[val(u,k) for u,k in zip(U,c)]
    def effect(v,t,i):
        # Difference of signed squares rather than fields supplied by the search.
        up=val(*step(v,t,i,1));dn=val(*step(v,t,i,-1))
        if (up-dn)%4:raise ValueError('factor')
        return (up-dn)//4
    G={(i,j):effect(U[i],c[i],j) for i in range(n) for j in range(n) if i!=j}
    def check(v,t,rem,plus):
        rec=next(it)
        if tuple(rec['start'])!=(sum(1<<i for i in rem),plus,val(v,t)+sum(diag[i] for i in rem)):
            raise ValueError('start')
        for i,z in rec['forced']:
            if i not in rem or z not in (-1,1) or z*effect(v,t,i)<sum(abs(G[i,j]) for j in rem if j!=i):
                raise ValueError('unsupported substitution')
            rem=rem-{i};v,t=step(v,t,i,z)
            if z>0:plus+=1<<i
        f={i:effect(v,t,i) for i in rem}
        pay={i:abs(z) for i,z in f.items()}
        signs={i:(1 if x>=0 else -1) for i,x in f.items()}
        # Reconstruct fractional triangle packing. Remaining capacities are
        # nonnegative for every original edge and the total bounds every vertex.
        charges=0;residual=0
        for i in sorted(rem):
            for j in sorted(rem):
                if i<=j:continue
                x=G[i,j];a=0
                if x*signs[i]*signs[j]<0:
                    a=min(pay[i],pay[j],abs(x))
                    pay[i]-=a;pay[j]-=a;charges+=a
                residual+=abs(x)-a
        H=val(v,t)+sum(diag[i] for i in rem)+2*(sum(pay.values())+residual+charges)
        if H!=rec['H']:raise ValueError('wrong envelope')
        k=rec['branch']
        if k==-1:
            if H>0:raise ValueError('unproved leaf')
            return H
        if k not in rem:raise ValueError('split')
        both=[check(*step(v,t,k,z),rem-{k},plus+((1<<k) if z>0 else 0)) for z in (signs[k],-signs[k])]
        return min(H,max(both))
    certified=check(p['v'],D,set(range(n)),0)
    if next(it,None) is not None or certified>0:raise ValueError('coverage')
    return certified

def run(dataset,B=256):
    solver=runpy.run_path('graph.py')['search']
    byid={p['id']:p for p in map(json.loads,open(dataset+'.jsonl'))}
    proofs=[];records=[];total=0;peak=0;positive=0
    for r in map(json.loads,open(dataset+'-truth.jsonl')):
        p=byid[r['id']];D=r['D'];nodes=[]
        bound,counts=solver(p,D,B,trace=nodes.append)
        if bound is None or bound<r['exact']:raise AssertionError(r)
        total+=len(nodes);peak=max(peak,counts['peak'])
        if bound<=0:
            if verify(p,D,iter(nodes))!=bound:raise AssertionError(r)
            proofs.append(dict(id=r['id'],D=D,row=r['row'],nodes=nodes))
            positive+=1
        records.append(dict(id=r['id'],row=r['row'],D=D,upper=bound,exact=r['exact'],**counts))
    print(dataset,'certificates',positive,'total nodes',total,'peak',peak)
    def dump(rows):return ''.join(json.dumps(a,sort_keys=True,separators=(',',':'))+'\n' for a in rows)
    return {dataset+'-proofs.jsonl':dump(proofs),dataset+'-nodes.jsonl':dump(records)}
if __name__=='__main__':
    for k,v in run(sys.argv[1]).items():
        with open(k,'x') as f:f.write(v)
