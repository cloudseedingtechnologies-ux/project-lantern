"""Extra constant-state stream class with root at ln(2)."""
import sys
from pathlib import Path
from fractions import Fraction as F
import random,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import block,R,O,proto,A,CHECK
class ShiftBlocks(R.Blocks):
    def append(self,rec):
        try:
            j,b,v,n=R.row(rec)
            CHECK(j+b<=0 and j+b-self.r>=-144,'unsupported shifted key')
            super().append((j+b,b,rec[2],n))
        except (ValueError,TypeError):
            self.bad=True
            raise
    def get(self):
        return [[x<<(6-b) for x in row] for b,row in enumerate(super().get())]

def query(g,t):
    CHECK(type(t)==int and 0<=t<=A,'positive domain')
    return R.shifted(g.get(),t)

def run(path):
    h=F(1,128)+F(1,2**129)
    eta=2*h/(F(3,2)*(F(5,7)-F(1,128)-h))
    bound=(1+F(3,200))**6*F(257,256)-1
    CHECK(eta<F(3,200) and bound<F(1,10),'threshold')
    CHECK(F(7,10)*(F(1,2**18)-1/F(A))/F(5,2)>F(1,2**20),'normal')
    CHECK(3*R.LOG2>2*A and 10*(R.LOG2+1)<7*A,'log range')
    rng=random.Random(25526)
    ok=0;maxerr=0;partial=0
    for r in range(1,7):
        guard=ShiftBlocks(r,proto)
        for i in range(48):
            data=[(j-b,b,v,n) for j,b,v,n in block(r,-((53*i)%(145-r)))]
            rows=[(j,b,v,1) for j,b,v,n in data for _ in range(n)]
            rng.shuffle(rows)
            for row in rows[:-1]:
                guard.append(row)
                try:guard.get();raise RuntimeError('accepted partial')
                except ValueError:partial+=1
            guard.append(rows[-1])
            a=R.LOG2
            t=(0,A,a-(A>>18),a+(A>>18)+1)[i] if i<4 else rng.randint(0,A)
            CHECK(abs(t-a)>=1+(A>>18) or t==a-(A>>18),'test domain')
            w,p=query(guard,t)
            e=O.reference(O.truth(data,t),w)
            CHECK(p and e>=0,'unproved')
            ok+=1;maxerr=max(e,maxerr)
    out=dict(completed=ok,partial=partial,maximum_ppq=maxerr,upper=str(bound))
    with path.open('x') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n')
    print(out)
if __name__=='__main__':run(Path(sys.argv[1]))
