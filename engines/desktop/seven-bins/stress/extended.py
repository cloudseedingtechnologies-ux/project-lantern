"""Analytic extension to a higher contact denominator. Integer construction only."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from angular import trans
from probe import *
from collections import Counter

def square_sum(v):
    return [sum(y) for y in zip(*(prod(z,z) for z in v))]
def rem(total,v):
    return [x-y for x,y in zip(total,square_sum(v))]
def small_rows(M):
    # Two copies each of 1, x^2, x^4, x^6 match the squared-norm polynomial modulo four.
    low=[[int(j==a) for j in range(7)] for a in [0,0,2,2,4,4,6,6]]+[[0]*7]
    for r in range(2,14):
        delta=rem(M,low)
        need(all(x%(1<<r)==0 for x in delta),'coefficient divisibility')
        d=[(x>>r)&1 for x in delta]
        u=d[:7]
        v=[0]+d[7:]
        for j in range(7):
            low[0][j]+=u[j]<<(r-1)
            low[6][j]+=v[j]<<(r-1)
            if r==2:
                low[8][j]+=2*(u[j]+v[j])
    need(all(x%(1<<14)==0 for x in rem(M,low)),'residue correction')
    return low

def pack(N,D):
    rows=Counter()
    for j,c in enumerate(zip(*N)):
        left=D[j]
        for i in range(0,max(abs(x).bit_length() for x in c),8):
            h=min(i,125)
            w=tuple(C['word']((-1 if x<0 else 1)*(((abs(x)>>i)&255)<<h)) for x in c)
            if any(w):
                rows[i-h-144,j,w]+=1
                left-=1<<(i-h)
        need(left>=0,'mass')
        blank=(0,)*64
        for i in range(0,144,4):
            if (left>>i)&15:
                rows[i-144,j,blank]+=(left>>i)&15
        if left>>144:
            rows[0,j,blank]+=left>>144
    out=sorted([a,j,list(w),c] for (a,j,w),c in rows.items())
    need(sum(r[3] for r in out)<=65536,'capacity')
    return out

def extended(k=136):
    t=1<<(149-k)
    x=B['pencil'](t,[3]*13)
    H=[294<<(143-6*(j%2)) for j in range(7)]
    D=[99*h for h in H]
    # All 64 proposed BF16 words equal 2.
    M=[25600*h+2*v for h,v in zip(prod(H,H),x)]
    low=small_rows(M)
    target=[a//4096 for a in trans(rem(M,low))]
    W=[]
    # Resolve all odd powers in Y=(X-1)/(X+1) with four squares.
    for j in (0,6):
        c=[a//2 for a in target[j+1:j+6:2]]
        for power in (105,0):
            z=[0]*7
            z[j]=1<<power
            for i in range(3):
                z[1+2*i]=(c[i]>>power)&~1
                c[i]-=z[1+2*i]<<power
            W.append(z)
    rest=rem(target,W)
    need(not any(rest[1::2]),'odd terms')
    cap=46*sum(H)//64
    def spread(weight,limited):
        need(weight>=0,'negative weight')
        if limited:
            while weight>cap**2:
                yield cap
                weight-=cap**2
        yield from four(weight)
    for j,u,v in [(0,1,6),(2,3,4),(4,7,4)]:
        d=-rest[2*j+2]
        need(d>0 and d%2==0,'sign of cross-term')
        q,r=divmod(d//2,u*v)
        for y in spread(q,j==0):
            z=[0]*7
            z[j],z[j+2]=u*y,-v*y
            W.append(z)
        if r:
            z=[0]*7
            z[j],z[j+2]=1,-r
            W.append(z)
    rest=rem(target,W)
    need(not any(y for j,y in enumerate(rest) if j%4),'pure diagonal')
    for j in (0,2,4,6):
        for y in spread(rest[j*2],j==0):
            W.append([y if i==j else 0 for i in range(7)])
    need(square_sum(W)==target,'transformed identity')
    F=low+[trans([(-1)**i*u for i,u in enumerate(reversed(z))]) for z in W]
    need(square_sum(F)==M,'original identity')
    n=len(F)
    need(n<=64,'lane count')
    F.extend([[0]*7 for _ in range(64-n)])
    N=[[200*h+v for h,v in zip(H,p)] for p in F]
    rows=pack(N,D)
    need(C['bank'](t,rows)==(D,[list(v) for v in zip(*N)]),'packing')
    bank=[[d,*v] for d,v in zip(D,zip(*N))]
    image=wide.provision()
    z,status,sig,near,lo,hi,f,_,rule,pen=wide.decide(bank,t,image)
    need(f==tuple(-198*a for a in x),'true coefficient identity')
    return dict(k=k,sgn=-1,t=t,H=H,F=F,rows=rows,key=C['key'](t,rows),D=D,x=x,
            f=f,z=z,status=status,sig=sig,near=near,lo=lo,hi=hi,rule=rule,pen=pen,
            count=sum(r[3] for r in rows),image_sha256=sha256(image).hexdigest(),lanes=n)
if __name__=='__main__':
    r=extended()
    print(r['status'],r['sig'],r['near'],r['count'],len(r['rows']),set(r['z']),r['lanes'],r['key'])
