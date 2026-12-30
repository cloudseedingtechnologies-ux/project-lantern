"""Independent identities for the polar audit. No candidate calls or challenge data."""
from hashlib import sha256
from itertools import permutations,product
from math import comb
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[2]
EARLY='13c5a83d980f4ea18591b6c19aeb9c6edaedcf5dbe6d844870658c30a8864766'
PIN='25ae6f047209ba224cdae8ae77bbcb73c48f3e4411ede88054ccfd4b23fd4a8a'

def need(c,label):
    if not c:raise ArithmeticError(label)


def monomial(*x):
    return tuple(sorted(x))


def minor(adj_i,adj_j):
    """Cyclic adjugate, atoms numbered by (row,column) in the original 3x3 block."""
    a,b=(adj_j+1)%3,(adj_j+2)%3
    c,d=(adj_i+1)%3,(adj_i+2)%3
    return {monomial((a,c),(b,d)):1,monomial((a,d),(b,c)):-1}


def det(n):
    out={}
    for cols in permutations(range(n)):
        inversions=sum(cols[j]>cols[k] for j in range(n) for k in range(j+1,n))
        out[monomial(*enumerate(cols))]=(-1)**inversions
    return out


def symbolic():
    # Both sides of the adjugate formula, and the generic 4x4 bordered determinant.
    d=det(3)
    for i,j,flip in product(range(3),range(3),range(2)):
        out={}
        for k in range(3):
            a,b,entry=(i,k,(k,j)) if flip else (k,j,(i,k))
            for term,s in minor(a,b).items():
                h=monomial(*term,entry)
                out[h]=out.get(h,0)+s
        need({h:s for h,s in out.items() if s}==(d if i==j else {}),'adjugate')
    border={monomial(*m,(3,3)):s for m,s in d.items()}
    for i,j in product(range(3),repeat=2):
        for m,s in minor(i,j).items():
            border[monomial(*m,(3,i),(j,3))]=-s
    need(border==det(4),'bordered determinant')
    return dict(adjugate_entries=18,border_terms=len(border))


def indexing():
    seen=set()
    for p,s,y in product(range(7),range(6),range(5)):
        I=[i for i in range(7) if i!=p]
        J=[i for i in range(6) if i!=s]
        seen.add((p,I[s],I[J[y]]))
    need(seen==set(permutations(range(7),3)),'pivot indices')
    return len(seen)


def centered():
    # Abstract matrix counterexample only. No request, bank, tick or reader invocation.
    k=32
    rows=[[int(i==j)-int(j==6) for j in range(7)] for i in range(3)]+[
        [0,0,0,2*k,-3*k,k,0]]
    def gram(s):
        return [[sum(v[i]*v[j] for v in rows[s:]) for j in range(s,7)]
                for i in range(s,7)]
    for s in range(4):
        g=gram(s)
        need(all(sum(r)==0 for r in g),'centering')
        i=3-s
        need(g[i][i+1]<0 and g[i][i+2]>0,'mixed off diagonal')
        if s<3:
            h=gram(s+1)
            need(g[0][0]==1 and all(g[a+1][b+1]-g[a+1][0]*g[0][b+1]==h[a][b]
                for a,b in product(range(6-s),repeat=2)),'Schur path')
    c=gram(0)
    q=[-sum(c[i][j]*comb(i+j,r) for i,j in product(range(7),repeat=2))
        for r in range(13)]
    need(q[2]==-1101 and q[6]==7540,'shifted coefficients')
    return dict(failed_simple_tests=4,shifted_degree_2=q[2],shifted_degree_6=q[6])


def cost():
    # Conservative lane magnitudes. Standard dot costs are k products and k-1 adds.
    u=1<<601
    first=2*u*u
    second=2*first*first
    det3=3*first*u
    tail=4*u*det3
    need(first==2**1203 and second==2**2407,'first minors')
    need(det3<2**1806 and tail<2**2409 and 3*tail<2**2411,'adjugate')
    need(max(6*u,5*first,4*second,3*tail)<2**2411,'row sums')
    need(5*2**133*2**160<2**296,'tie')
    n2=6*7//2+5*6//2
    products=2*n2+2*9+3+12*3+10*4
    adds=n2+9+2+12*2+10*3
    return dict(pivot_products=products,pivot_adds=adds,
        dominance_adds=sum(n*(n-2) for n in (7,6,5,4)),
        row_sum_adds=7*6,tie_products=64*8,tie_adds=64*8)


def main():
    s=(ROOT/'scripts'/'geometry.py').read_bytes()
    need(sha256(s).hexdigest()==PIN,'locked geometry source')
    prefix=b'    elif T and near and any(f) and all(sum(row)==0 for row in C):'
    lines=s.splitlines(keepends=True)
    i=next(i for i,v in enumerate(lines) if v.rstrip()==prefix)
    need(sha256(b''.join(lines[:i]+lines[i+2:])).hexdigest()==EARLY,'reviewed delta')
    return dict(earlier_sha256=EARLY,locked_sha256=PIN,symbolic=symbolic(),
        pivot_orders=indexing(),abstract_matrix=centered(),work=cost(),
        scope="Symbolic identities and integer bounds only. No reader execution.")

if __name__=='__main__':
    print(json.dumps(main(),indent=2,sort_keys=True))
