from itertools import product,combinations
from fractions import Fraction as F
from random import Random
from math import tanh,exp,hypot,sin,sqrt,cos,pi
R=Random(20261229)
def must(p):
    if not p:raise ValueError()
def dot(x,y):return sum(a*b for a,b in zip(x,y,strict=True))
def mix(m,vec):return [dot(m,x) for x in zip(*vec)]
neg=pos=0
cycles=0
for t in range(2400):
    n=R.randint(1,7)
    u=R.randint(-10,10)
    L=[R.randint(1,8) for _ in range(n)]
    U=[x+R.randint(0,6) for x in L]
    b=[R.randint(-20,20) for _ in range(n)]
    ix=sorted(range(n),key=lambda i:-b[i])
    extreme=list(product(*zip(L,U)))
    v=max(F(dot(m,b),sum(m)) for m in extreme)
    must(v==max(F(dot(m,b),sum(m))for m in ([U[i] if i in ix[:k] else L[i]for i in range(n)]for k in range(n+1))))
    must(sum((L[i]+(U[i]-L[i])*(b[i]>v))*(b[i]-v)for i in range(n))==0)
    z=list(R.choice(((1,), (3,4), (2,3,6), (1,2,2,4)))); d=len(z);z=[w*R.choice([-1,1]) for w in z];k=R.randint(0,20);z=[w*k for w in z];zn=round(sqrt(dot(z,z)));must(zn*zn==dot(z,z))
    rad=[R.randint(0,2) for i in range(n)]
    C=[[zz+R.randint(-7,7)for zz in z]for i in range(n)]
    W=[[99*x-100*y for x,y in zip(c,z)]+[10*zn-99*r] for c,r in zip(C,rad)]
    vec=[mix([l+h for l,h in zip(L,U)],W)]+[[(h-l)*x for x in w]for w,l,h in zip(W,L,U)]
    def B(a,b):return dot(a[:-1],b[:-1])-a[-1]*b[-1]
    maxdirect=max(B(c,c)for c in (mix(m,W) for m in extreme))
    mint=min(dot(m,[w[-1] for w in W])for m in extreme)
    must(2*mint==vec[0][-1]-sum(abs(x[-1])for x in vec[1:]))
    G=[[B(a,b) for b in vec]for a in vec]
    value=max(dot(S,mix(S,G))for S in product((-1,1),repeat=n+1))
    must(value==4*maxdirect)
    found=(maxdirect<=0 and mint>=0)
    pos+=found;neg+=not found
    cap={(a,b):abs(G[a][b]) for a,b in combinations(range(n+1),2)}
    bound=sum(G[i][i]for i in range(n+1))+2*sum(cap.values())
    for s in (3,4,5):
        for cycle in combinations(range(n+1),s):
            es=[tuple(sorted(e))for e in zip(cycle,cycle[1:]+cycle[:1])]
            if sum(G[a][b]<0 for a,b in es)%2:
                rec=min(cap[e]for e in es)
                if rec:cycles+=1
                bound-=4*rec
                for e in es:cap[e]-=rec
    must(value<=bound)
print('support, corner signs, cycles',pos,neg,cycles)
for _ in range(6000):
    n=R.randint(1,15); d=R.randint(1,5)
    a=[R.uniform(-35,35)for j in range(n)]
    v=[[R.uniform(-3,3)for j in range(d)] for i in range(n)]
    delta=[R.uniform(-10,10) for j in range(n)]
    def prob(a):
        z=[exp(x-max(a))for x in a];return [x/sum(z)for x in z]
    z1=mix(prob(a),v);z2=mix(prob([x+y for x,y in zip(a,delta)]),v)
    diam=max(hypot(*(x-y for x,y in zip(v1,v2)))for v1 in v for v2 in v)
    must(hypot(*(x-y for x,y in zip(z1,z2)))<=diam*tanh((max(delta)-min(delta))/4)+1e-12)
    ang=R.random()*pi;theta=R.random()*pi
    u,v=R.random(),R.random()
    must(abs(hypot(u*(cos(theta)-cos(ang))-v*(sin(theta)-sin(ang)),u*(sin(theta)-sin(ang))+v*(cos(theta)-cos(ang)))-2*hypot(u,v)*abs(sin((theta-ang)/2)))<1e-13)
print('attention diameter, rotations',6000)
low=999
for n in range(2,33):
    for j in range(n,5*n+1):
        for k in range(j+1):
            for t in (15,35):
                g=lambda a:11*a if a<10 else 6*a+t
                low=min(low,52+g(j)-g(k)-(n-1))
must(low==19)
print('Mosaic lower bound',low)
