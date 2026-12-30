"""Exact proof of true nearest and 10% classification, by integer Taylor enclosures."""
from pathlib import Path
import sys,math,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shapes import shapes
from mirror import check,digest,spec
# For |s|<=512, the Taylor tail after 96 is <=3/97! < 1/96!.
ERR=1<<(9*96)
DEN=math.factorial(96)*ERR
C=[DEN//(math.factorial(i)<<(9*i))for i in range(97)]
def exp(s):
    y=0
    for c in reversed(C):y=y*s+c
    return y
EX={s:exp(s)for s in range(-512,512)}
def oracle(rows,q):
    n=[0]*4;e=[0]*4;d=0
    for a,b,*v in rows:
        t=EX[a*q[0]+b*q[1]]
        d+=t
        for j,x in enumerate(v):
            n[j]+=x*t;e[j]+=abs(x)
    dE=ERR*len(rows)
    check(d>dE,'normalizer')
    score=radius=0;out=[];active=[]
    for v,h in zip(n,e):
        u=v<<126;A=(ERR*h)<<126
        # Signed nearest integer in the least subnormal region.
        z=(2*u+d)//(2*d)
        check(abs(z)<=1 and 2*(abs(u-z*d)+A+abs(z)*dE)<d-dE,'nearest')
        check(A==0 or abs(u)>A or v==0,'sign')
        out.append(abs(z)+(32768 if u<0 else 0))
        active.append(abs(u)>A)
        delta=u-z*d;B=A+abs(z)*dE
        score+=u*u-100*delta*delta
        radius+=A*(2*abs(u)+A)+100*B*(2*abs(delta)+B)
    check(abs(score)>radius,'exact')
    yes=score>0
    lo=score-radius;hi=score+radius
    low=(lo<<180)//(d+(dE if yes else -dE))**2
    high=-((-hi<<180)//(d+(-dE if yes else dE))**2)
    check(high==low+1 and low*high>0,'q180')
    return dict(verdict='YES'if yes else 'IMPOSSIBLE',nearest=out,margin_Q180=[low,high],proven_nonzero=active)
def main():
    results={}
    for name,rows,q,expected in shapes():
        z=oracle(rows,q)
        check(z['verdict']==expected,('verdict',name,z,expected))
        check(not name.startswith(('thin','four','distinct'))or all(z['proven_nonzero']),'sparse signs')
        results[name]=dict(wire=digest(spec.old.pack(rows)),**z)
    return results
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
