"""Graph diagnostics. Exact ordering optima use n<=8 only."""
from fractions import Fraction as F
from itertools import permutations
from pathlib import Path
import json,runpy,csv,time,io
O=runpy.run_path('orders.py');G=O['g']
def rank(rows):
    # Fraction-free integer elimination with gcd reduction.
    from math import gcd
    basis={}
    for rec in rows:
        r=list(rec)
        while any(r):
            i=next(k for k,x in enumerate(r) if x)
            if i not in basis:basis[i]=r;break
            b=basis[i]
            r=[x*b[i]-y*r[i] for x,y in zip(r,b)]
            h=gcd(*r)
            if h>1:r=[x//h for x in r]
    return len(basis)

def metrics(m,c,seq):
    n=len(c);M=O['matrix'](m,n)
    pos={k:i for i,k in enumerate(seq)}
    bw=max((abs(pos[i]-pos[j]) for i in range(n) for j in range(i) if M[i][j]),default=0)
    cut=weight=boundary=cr=0;states=1;maxcredit=1;dropped=0
    live={(0,(0,)*n)}
    for r,i in enumerate(seq):
        A=seq[:r+1];B=seq[r+1:]
        U=[[M[x][y] for y in B] for x in A]
        cut=max(cut,sum(bool(z) for row in U for z in row))
        weight=max(weight,sum(abs(z) for row in U for z in row))
        boundary=max(boundary,sum(any(row) for row in U));cr=max(cr,rank(U))
        dropped+=2*sum(abs(M[i][j]) for j in B[2:])
        if n<=8:
            live={(s+z*c[i],tuple(h+z*M[i][j] for h,j in zip(w[1:],B))) for s,w in live for z in (-1,1)}
            states=max(states,len(live));maxcredit=max(maxcredit,len({s for s,_ in live}))
    return [bw,boundary,cut,weight,cr,states if n<=8 else '',maxcredit if n<=8 else '',dropped]
def exact(m,c):
    n=len(c);G=O['matrix'](m,n)
    sets=1<<n;A=[set(i for i in range(n) if mask>>i&1) for mask in range(sets)]
    allv=A[-1];N=[{j for j in allv if G[i][j]} for i in allv]
    # Best pathwidth, cutwidth, weighted cutwidth, projection count, treewidth.
    table=[[10**20]*5 for _ in range(sets)];table[0]=[0]*5
    for k in range(1,sets):
        X=A[k];Y=allv-X
        pv=sum(bool(N[i]&Y) for i in X)
        cut=sum(len(N[i]&Y) for i in X)
        w=sum(abs(G[i][j]) for i in X for j in Y)
        # Exact prefix state cardinality independent of prefix order.
        seen=set()
        for mask in range(1<<len(X)):
            signs={i:1 if mask>>a&1 else -1 for a,i in enumerate(X)}
            seen.add((sum(signs[i]*c[i] for i in X),tuple(sum(signs[i]*G[i][j] for i in X) for j in Y)))
        for t in X:
            # Connected paths through already eliminated X minus t induce fill.
            gone=X-{t}; reach=N[t].copy();old=set()
            while (reach&gone)-old:
                i=min((reach&gone)-old);old.add(i);reach|=N[i]
            degree=len(reach&Y)
            prev=table[k^(1<<t)]
            for h,v in enumerate([pv,cut,w,len(seen),degree]):table[k][h]=min(table[k][h],max(prev[h],v))
    # Exact bandwidth by all permutations, using the first-edge precheck.
    ed=[(i,j) for i in allv for j in N[i] if j<i]
    best=n
    if not ed:best=0
    else:
        for pos in permutations(range(n)):
            b=0
            for i,j in ed:
                b=max(b,abs(pos[i]-pos[j]))
                if b>=best:break
            if b<best:best=b
    return [best,*table[-1]]

def run():
    rows=[];opts=[]
    for p in map(json.loads,open('original.jsonl')):
        c=p['c'];n=len(c);m=G['data'](p)[2]
        opt=None
        if n<=8:
            opt=exact(m,c);opts.append([p['id'],*opt])
        for kind in O['KINDS']:
            seq=O['order'](m,c,kind)
            met=metrics(m,c,seq)
            if opt is not None and any(x<y for x,y in zip(met[:4]+[met[5]],opt[:5])):raise AssertionError((p['id'],kind))
            rows.append([p['id'],kind,' '.join(map(str,seq)),*met])
    out={}
    for key,head,data in [('orders.csv','id,order,sequence,bandwidth,frontier,cutwidth,weighted_cut,cut_rank,peak_states,credit_count,dropped_band2',rows),
      ('ordering-optima.csv','id,bandwidth,pathwidth,cutwidth,weighted_cut,peak_states,treewidth',opts)]:
        f=io.StringIO();w=csv.writer(f,lineterminator='\n');w.writerow(head.split(','));w.writerows(data);out[key]=f.getvalue()
    return out
if __name__=='__main__':
    for k,d in run().items():
        with open(k,'x') as f:f.write(d)

