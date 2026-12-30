import sys
from pathlib import Path
from runpy import run_path
from hashlib import sha256
import json
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'scripts'))
import wide
B=run_path(str(ROOT/'challenge2/blind.py'))
C=run_path(str(ROOT/'challenge3/blind.py'))
prod=B['mul']
four=B['four']
need=B['need']
class Fixed:
    def shuffle(self,v):
        pass
    def sign(self):
        return 1

def deliver(k=125,sgn=1):
    t=1<<(149-k)
    X=B['pencil'](t,[3]*13)
    R=[2*sgn*x for x in X]
    H=[1<<(150-6*(j%2)) for j in range(7)]
    D=[99*x for x in H]
    M=[6400*x-r for x,r in zip(prod(H,H),R)]
    need(all(x%2==0 for x in M[1::2]),'odd parity')
    cross=[x//2 for x in M[1::2]]
    diag=[M[j*2]-abs(([0]+cross)[j])-abs((cross+[0])[j]) for j in range(7)]
    F=[]
    for j,c in enumerate(cross):
        for x in four(abs(c)):
            F.append([0]*j+[x,x if c>=0 else -x]+[0]*(5-j))
    for j,d in enumerate(diag):
        for x in four(d):
            F.append([0]*j+[x]+[0]*(6-j))
    F.extend([[0]*7 for _ in range(64-len(F))])
    need([sum(v) for v in zip(*(prod(u,u) for u in F))]==M,'lift identity')
    vec=[[100*h+y for h,y in zip(H,f)] for f in F]
    rows=C['pack'](t,D,vec,Fixed())
    dd,n=C['bank'](t,rows)
    bank=[[x,*y] for x,y in zip(dd,n)]
    image=wide.provision()
    z,status,sig,near,lo,hi,f,_,rule,pen=wide.decide(bank,t,image)
    need(f==tuple(99*a for a in R),'true coefficient identity')
    return dict(k=k,sgn=sgn,t=t,H=H,F=F,rows=rows,key=C['key'](t,rows),D=D,x=X,
            f=f,z=z,status=status,sig=sig,near=near,lo=lo,hi=hi,rule=rule,pen=pen,
            count=sum(r[3] for r in rows),image_sha256=sha256(image).hexdigest())
if __name__=='__main__':
 for k in (125,):
    for s in (1,-1):
        r=deliver(k,s)
        print(k,s,r['key'],r['status'],r['sig'],r['near'],r['rule'],r['count'],len(r['rows']),set(r['z']),r['image_sha256'])
