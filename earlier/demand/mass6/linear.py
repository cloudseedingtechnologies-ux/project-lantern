"""Smaller one-lane contacts, post-reveal. Integer-only candidate generation.
The replay needs only the chosen coefficients, not a search run.
"""
from pathlib import Path
from math import comb,log2
from functools import lru_cache
import sys,json
import bisect
sys.path.insert(0,str(Path(__file__).resolve().parent))
from search import *
import make
def mul(p,q):
    a=[0]*(len(p)+len(q)-1)
    for j,y in enumerate(q):
        if y:
            for i,x in enumerate(p):a[i+j]+=x*y
    return a
def parts(n):
    base=[None]
    for j in range(1,n+1):
        a=[1]+[0]*(j-1)+[-1]
        for i in range(1,j):
            if j%i:continue
            b=base[i];k=len(a)-len(b)+1
            for u in range(k):
                for v,y in enumerate(b[1:],1):a[u+v]-=a[u]*y
            assert not any(a[k:]);a=a[:k]
        base.append(a)
    return base
phi=parts(23)
def greedy(d,n=21):
    p=[(-1)**(d-i)*comb(d,i)for i in range(d+1)]
    yield p
    while len(p)<257:
        select=None;target=sum(a*a for a in p)
        for m in range(2,n+1):
            if len(p)+len(phi[m])>258:continue
            g=mul(p,phi[m]);s=sum(x*x for x in g)
            key=((log2(s)-log2(target))/(len(phi[m])-1),price(g),m)
            if select is None or key<select[0]:select=(key,g)
        p=select[1]
        yield p
@lru_cache(None)
def bank():
    G={}
    for d in range(1,39):
        a=[]
        for p in greedy(d,23):
            if max(map(abs,p))>128:continue
            a.append(p)
        useful=[]
        for p in sorted(a,key=lambda x:(len(x),price(x))):
            if not useful or price(p)<price(useful[-1])or len(p)==len(a[-1]):useful.append(p)
        for p in useful:
            G[tuple(p)]=d
    for b,p,code in coeffs():
        if max(map(abs,p))<=100:G[tuple(p)]=len(code)
    return G
def samples(q):
    w=weights(q)
    a=[]
    for p,d in bank().items():
        y=mass(p,w)
        assert y>0
        a.append((y,p,d,max(map(abs,p)),price(p)))
    return sorted(a)
def recover(g,q,N,diff,w,coef,mult,h0):
    # Use spare mass for the coarse center. Try sparse higher differences next.
    base=add(negative(diff),[max(h0,cp(x))for x in N])
    F=((coef*mass(N,w))<<126)//(10*mult)
    n=2048-sum(base)
    r=F-mass(w,base)
    if n<=0 or not (n*w[0]<r<n*w[-1]):return
    idx=bisect.bisect_right(w,r//n)-1
    n2,rem=divmod(r-n*w[idx],w[idx+1]-w[idx])
    u=base.copy()
    u[idx]+=n-n2
    u[idx+1]+=n2
    return u,rem
def init(q,d,diff,w,h0=4,count=80):
    cand=[(price(p),p)for y,p,z,h,c in samples(q)if 493<y.bit_length()+126<548]
    cand+= [(c,p)for c,p,strides in numerators(q)]
    out=[]
    for c,p in sorted(cand,key=lambda x:x[0]):
        for scalar in (1,2,3,4,5,6,7,8,9,10,12):
            if max(map(abs,p))*scalar>800:break
            for k in range(0,258-len(p)):
                num=mass(w[k:],p)*scalar<<126
                if num*11<w[0]*2048*10:continue
                if num*9>w[-1]*2048*40:break
                N=pad([x*scalar for x in p],k)
                for coef in [11,9]:
                    ratio=(num*coef)//(10*2048)
                    for mult in range(1,5):
                        if not w[0]*mult<ratio<w[-1]*mult:continue
                        z=recover(None,q,N,diff,w,coef,mult,h0)
                        if not z:continue
                        out.append((N,z[0],z[1],coef,mult))
                        if len(out)>=count:return out
    return out
def ladder(q,limit=5):
    w=weights(q)
    cols={}
    for y,p,z,h,c in samples(q):
        if h>limit or c>510:continue
        v=y
        for k in range(258-len(p)):
            if k:v=(y*w[k])//w[0]
            if v>2*(w[-1]-w[-2]):break
            if v not in cols or cols[v][0]>c:cols[v]=(c,k,p)
    a=sorted(cols)
    return a,[cols[x]for x in a]
def tryit(G,goal,w,z,diff,N):
    B,T=G
    start=[a-b-max(1,cp(c))for a,b,c in zip(z[1],negative(diff),N)]
    u=list(z[1]);r=z[2]
    for i in range(140):
        if 0<r<goal:return u,i
        sign=1 if r>0 else -1
        j=bisect.bisect_left(B,abs(r))
        best=None
        for s in range(0,420):
            for k in (j+s,j-1-s):
                if k<0 or k>=len(B):continue
                c,o,p=T[k]
                if abs(r-sign*B[k])>=abs(r):continue
                if best and abs(r-sign*B[k])>best[0]:continue
                if all(start[o+t]+v*sign>=0 for t,v in enumerate(p)):best=(abs(r-sign*B[k]),o,p)
            if best:break
        if best is None:return None,(i,log2(abs(r))-512)
        _,o,p=best
        r-=sign*mass(p,w[o:])
        for t,v in enumerate(p):
            u[o+t]+=v*sign
            start[o+t]+=v*sign
    return None,(i,log2(abs(r))-512)
def test(q,d,n=12):
    w=weights(q)
    g=[(p,price(p),mass(w,p))for p,a in bank().items()if a==d and price(p)<1600]
    if not g:return
    G=ladder(q,12);B=G[0]
    best=1
    print('order',d,'q',q,'min',round(log2(B[0])-512,3),len(g),flush=True)
    for p,c,h in sorted(g,key=lambda x:x[1])[:5]:
        diff=pad(p,257-len(p))
        goal=mass(w,diff)
        for h0 in range((2048-c)//257,1,-1):
            for z in init(q,d,diff,w,h0,n):
                N=z[0]
                r,j=tryit(G,goal,w,z,diff,N)
                if r:
                    u=add(r,diff)
                    v=make.verify([make.wire(s,N,1)for s in(r,u)],q)
                    print('PASS',d,q,c,h0,j,v['nonzero_rows'],[a['relative_gap'][0]/v['gap_denominator']for a in v['rows']],flush=True)
                    return dict(degree=d,q=q,values=N,count0=r,count1=u)
                best=min(best,j[1])
        print('explored',c,round(log2(goal)-512,3),round(best,3),flush=True)
if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir()
    for i in sys.argv[2:]:
        d,q,n=map(int,i.split(','))
        z=test(q,d,n)
        if z:
            dest=out/f'linear{d}q{q}.json'
            with dest.open('x')as f:f.write(json.dumps(z,separators=(',',':'))+'\n')
