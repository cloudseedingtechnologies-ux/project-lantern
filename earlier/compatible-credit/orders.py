"""Only observable normalized interactions used. Lexicographic ties."""
import runpy
from pathlib import Path
g=runpy.run_path(str(Path(__file__).with_name('graph.py')))
E=g['edge']
KINDS=('natural','fold','degree','fill','front','weighted','separator','rcm','predicted')
def matrix(m,n):return [[0 if i==j else m[E(i,j)] for j in range(n)] for i in range(n)]
def order(m,c,kind):
    n=len(c);V=list(range(n))
    if kind=='natural':return V
    if kind=='fold':return [i//2 if i%2==0 else n-1-i//2 for i in V]
    G=matrix(m,n);adj=[{j for j in V if G[i][j]} for i in V]
    if kind=='rcm':
        rest=set(V);out=[]
        while rest:
            k=min(rest,key=lambda v:(len(adj[v]),v));queue=[k];rest.remove(k)
            for i in queue:
                out.append(i)
                for j in sorted(adj[i]&rest,key=lambda v:(len(adj[v]),v)):
                    queue.append(j);rest.remove(j)
        return out[::-1]
    if kind=='separator':
        def rec(A):
            if len(A)<3:return sorted(A)
            # Use a median BFS level separator, then recurse on both sides.
            j=min(A,key=lambda i:(len(adj[i]&A),i));b={j};a=set()
            while len(a)+len(b)<len(A)/2:
                a|=b;b=set().union(*(adj[i]&A for i in b))-a
                if not b:b={min(A-a)}
            return rec(a)+sorted(b)+rec(A-a-b)
        return rec(set(V))
    if kind=='predicted':
        # A cheap finite portfolio. Penalize weight of long edges, predict small
        # signed-credit domains early. No search, maximum or labels as features.
        cand=[order(m,c,k) for k in ('natural','fold','weighted','rcm')]
        def score(seq):
            pos={v:i for i,v in enumerate(seq)}
            dist=[(abs(pos[i]-pos[j]),abs(G[i][j])) for i in V for j in adj[i] if j<i]
            return (sum(max(0,d-2)*w for d,w in dist),sum(w*d for d,w in dist),
                    sum(abs(c[i])*(n-t) for t,i in enumerate(seq)))
        return min(cand,key=score)
    A=set(V);out=[]
    while A:
        def key(i):
            N=adj[i]&A
            if kind=='degree':return len(N),i
            if kind=='fill':return sum(len(N-adj[j])-1 for j in N),len(N),i
            # Cut change for moving i from unprocessed to processed.
            if kind=='weighted':return (sum(abs(G[i][j]) for j in N)-sum(abs(G[i][j]) for j in adj[i]-A),abs(c[i]),i)
            if kind=='front':return sum(bool(adj[j]&(A-{i})) for j in out)+bool(N),len(N),i
            raise ValueError(kind)
        i=min(A,key=key);A.remove(i);out.append(i)
        if kind in ('degree','fill'):
            N=adj[i]&A
            for j in N:adj[j]|=N-{j}
    return out
def perm(data,c,seq):
    d,a,m=data
    return (d,[a[i] for i in seq],[m[E(i,j)] for r,i in enumerate(seq) for j in seq[:r]]),[c[i] for i in seq]
