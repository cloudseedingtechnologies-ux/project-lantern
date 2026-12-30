"""Exact diagnostic for the two orthogonal directions of independent/held.csv.
Coordinates use the common normalized two-axis basis of this fixture.
All numbers use the scale in the research note. No floating point is used.
"""
import csv,sys,hashlib,itertools,json
from pathlib import Path
from fractions import Fraction as F
def test(row):
    A,k,j,l,t,g,h=row
    v=(-A+F((2+l)*k,4),F((2+h)*t,4))
    u=(F((2-l)*k,4),F((2-h)*t,4))
    D=10*A+F((2+l)*(10-j)+(2+h)*(10-g),4)
    c=(F((2-l)*(10-j),4),F((2-h)*(10-g),4))
    assert D>=sum(map(abs,c))
    f=[vi*ui-D*ci for vi,ui,ci in zip(v,u,c)]
    const=sum(x*x for x in (*u,*v))-D*D
    def H(b):return const+b*b+2*sum(abs(fi-b*ci) for fi,ci in zip(f,c))
    pairs=[(sum(z*x for z,x in zip(s,c)),sum(z*x for z,x in zip(s,f))) for s in itertools.product([-1,1],repeat=2)]
    S=sorted({k for k,_ in pairs})
    candidates={F(0),*(x/y for x,y in zip(f,c) if y),*((x+y)/2 for x,y in zip(S,S[1:]))}
    best=min(H(b)-min((b-k)**2 for k in S) for b in candidates)
    paired=const+max(2*y-x*x for x,y in pairs)
    assert paired<=best and paired<=0
    return H(0),best,paired
if __name__=='__main__':
    data=Path(sys.argv[1]).read_bytes()
    assert hashlib.sha256(data).hexdigest()=='b07d79cd31e0f1ada28140454c028073786cf5638d960f79fb86b7df37294ade'
    rows=[tuple(map(int,row)) for row in list(csv.reader(data.decode().splitlines()))[1:]]
    scores=[test(r) for r in rows]
    print(json.dumps(dict(n=len(rows),pass_counts=[sum(x<=0 for x in t) for t in zip(*scores)],shift_holds=[(row,str(b),str(p)) for row,(_,b,p) in zip(rows,scores) if b>0]),indent=2))
