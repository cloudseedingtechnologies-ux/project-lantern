"""Arithmetic for the prime-root lemma and the first equality case."""
import json
from itertools import combinations_with_replacement as combinations
def weights(t):
    h=t**3-12289*t
    if h%6:raise ArithmeticError
    return [1,t,0,h//6]
def run():
    data=[]
    for d in (44,43,42):
        L=4096-2*(d+1)
        for p,k in [(7,3),(11,1),(17,0),(19,0)]:
            H=max(abs(weights(t)[k])for t in range(-128,129))
            u,b=divmod(d-k,p-1)
            m=p**(k+u)
            n=L*H//(2*m)
            data.append(dict(d=d,L=L,r=p,k=k,H=H,m=m,b=b,n=n,sufficient=0<=n<b<p))
    matches=[]
    prev={}
    for A in combinations(range(7),4):
        v=tuple(sum(x**s for x in A)%7 for s in (1,2,3))
        for B in prev.get(v,[]):
            if set(A)&set(B):raise ValueError('shared residue')
            matches.append([B,A])
        prev.setdefault(v,[]).append(A)
    if len(matches)!=21 or sum(x['sufficient'] for x in data)!=9:
        raise ValueError('new case')
    print(json.dumps(dict(table=data,order43_conflicts=matches),indent=2,sort_keys=True))
if __name__=='__main__':run()
