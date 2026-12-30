from geometry import *
from collections import Counter
from itertools import product
from pathlib import Path
import hashlib,numpy as np,sys
def corners(M,c,h,E,ED):
    return [(mix(M,mul(s,c)),1+s+e,E) for s,e in product((-h,h),(-ED,ED))]
def exact():
    M=(F(1),F(13,250));c=(F(1),F(13,40));h=F(2,5)
    C=corners(M,c,h,F(3,1000),F(1,1000))
    t=F(3,20)
    ensure(no_scalar(C,t,M) and ok(C,t,(F(1),F(0))))
    ensure(search(C,t)[0]=='YES')
    # Bisection diagnostic with a verified PASS/FAIL bracket
    a,b=F(1,20),F(1,4)
    for _ in range(24):
        m=(a+b)/2;result,w=search(C,m)
        if result=='YES':b=m
        elif result=='NO':a=m
        else:break
    ensure(search(C,b)[0]=='YES' and search(C,a)[0]=='NO')
    print('witness bracket',a,b,float(a),float(b))
    # Squaring before checking a nonnegative radius can make a false positive
    t=F(1,10);R=F(1);n=F(6,5);e=F(4,5)
    ensure((n-R)**2<=(t*R-e)**2 and t*R<e and not ok([((n,),F(1),e)],t,((1-t*t)*R,)))
    cnt=Counter()
    for h,b,r,s,t in product((F(1,20),F(1,5),F(2,5)),[F(i,4) for i in range(-3,4)],(F(0),F(1,75),F(1,20)),(F(0),F(1,100)),(F(1,10),F(3,20),F(1,5))):
        M=(F(1),h*b);c=(F(1),b);C=corners(M,c,h,r,s)
        tag,w=search(C,t);cnt[tag]+=1
        if ok(C,t,midpoint(C)):cnt['midpoint']+=1
        if tag=='YES':
            ensure(ok(C,t,w))
            if no_scalar(C,t,M):cnt['angular wins']+=1
        elif tag=='NO':
            if w is None:ensure(any(e*e>t*t*dot(m,m) for m,d,e in C))
            else:ensure(curved(C,t,w))
        # check exact pairwise lower bounds by selecting opposing ball centers
        if tag=='YES':
            for (a,d,_),(b,e,_) in product(C,repeat=2):
                x=mul(1/d,a);y=mul(1/e,b);v=mix(x,mul(-1,y))
                L=dot(v,v)-t*t*(dot(x,x)+dot(y,y))
                ensure(L<=0 or L*L<=4*t**4*dot(x,x)*dot(y,y))
    print('synthetic grid',dict(cnt))
def archive(path):
    ensure(hashlib.sha256(path.read_bytes()).hexdigest()=='d287b8319ebdb5e010f4c5ebdf930bf1cbc5d59314c544ad7958acd36b676647')
    A=np.load(path,allow_pickle=False)
    totals=Counter();rows=[]
    for i in range(18):
        def bf(y):return (y.astype('u4')<<16).view('f4').astype(float)
        q=A[f'q{i}'].astype(float);k=bf(A[f'k{i}']);v=bf(A[f'v{i}'])
        for j,row in enumerate(q):
            # Freeze synthetic normalized mass + directions to 2^-30
            s=k@row;w=np.exp(s-s.max());w=w/w.sum()
            def grid(x):return F(round(float(x)*2**30),2**30)
            M=tuple(map(grid,w@v))
            # Exact rational corners conditional on the rounded anchor
            for idx in range(4):
                p=slice(4+128*idx,4+128*(idx+1))
                T=w[p].sum()
                if T<1e-10:continue
                c=tuple(map(grid,(w[p]/T)@v[p]))
                for a in (F(1,4),F(1,2),F(3,4)):
                    h=grid(T)*a;E=grid(np.linalg.norm(np.array(M,float)))/100
                    ED=F(1,500)
                    t=F(3,20)
                    C=corners(M,c,h,E,ED)
                    tag,z=search(C,t)
                    fixed=ok(C,t,M)
                    angular=no_scalar(C,t,M)
                    totals[tag]+=1
                    mid=ok(C,t,midpoint(C))
                    if mid:totals['midpoint']+=1
                    if mid or fixed:totals['nominal_or_midpoint']+=1
                    if fixed:totals['nominal']+=1;ensure(tag!='NO')
                    if tag=='YES' and not fixed:totals['rescued_nominal']+=1
                    if tag=='YES' and angular:totals['no_scalar']+=1
                    rows.append((i,j,idx,str(a),tag,int(fixed),int(angular)))
    print('rounded archive stress',len(rows),dict(totals))
    print('angular examples',[a for a in rows if a[-1] and a[-3]=='YES'][:5])
if __name__=='__main__':
    exact()
    if len(sys.argv)>1:archive(Path(sys.argv[1]))
