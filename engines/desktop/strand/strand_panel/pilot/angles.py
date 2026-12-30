"""Offline choice of adjacent displacement controls. Approximate display only."""
from math import exp,log2,ceil,sqrt

def poly(steps):
    p=[1]
    for j in steps:
        p=[a-b for a,b in zip([0]*j+p,p+[0]*j)]
    return p


def shifted(p,loc):
    return [0]*loc+p+[0]*(257-loc-len(p))


def angle_geometry(a,b,g):
    p=poly([1]*a+[2]*b)
    if len(p)+g>257 or (257-len(p)-g)%2:
        return None
    start=(257-len(p)-g)//2
    left=shifted(p,start)
    right=shifted(p,start+g)
    fused=[(x,y,x-y,x+y) for x,y in zip(left,right,strict=True)]
    n=[(max(map(abs,row))+127)//128 for row in fused]
    if sum(n)>2048:return None
    n[128]+=2048-sum(n)
    return start,fused,n


def best(q,a,b):
    results=[]
    for g in range(1,240):
        info=angle_geometry(a,b,g)
        if info is None:continue
        h,vs,N=info
        m=exp(q/512)
        p=(m-1)**a*(m*m-1)**b*(m**(h-128))*2**126
        D=sum(x*(m**(k-128))for k,x in enumerate(N))
        y=[t*p/D for t in (1,m**g,1-m**g,1+m**g)]
        eps=sqrt(sum((x-round(x))**2 for x in y)/sum(x*x for x in y))
        results.append((g,eps,tuple(round(x)for x in y),sum(z>0 for z in N)))
    for j in range(1,len(results)):
        x,y=results[j-1],results[j]
        if x[1]<0.1<y[1] and x[2]==y[2]:
            print(q,a,b,x,y);break


if __name__=='__main__':
    for q,a,b in [(1,11,2),(1,10,3),(2,10,5),(2,9,6),(3,12,4),(4,13,4),(4,12,5),
                  (5,12,6),(6,12,7),(7,15,4)]:
        best(q,a,b)
    for factors in ((12,12,12),(11,12,13),(11,11,14),(10,13,13),(11,12,12),(10,12,13),
                    (10,11,14),(9,13,14),(8,13,14),(12,11,11)):
        p=poly([k for t in factors for k in range(1,t+1)])
        sizes=[]
        for gap in (1,2,4,8,12,16):
            if len(p)+gap>257:continue
            sizes.append(sum(max(1,ceil(max(abs(x),abs(y))/128))for x,y in zip(p+[0]*gap,[0]*gap+p))+257-len(p)-gap)
        print(factors,len(p),sizes,round(sum(log2(exp(k/512)-1)for t in factors for k in range(1,t+1))+115,1))
