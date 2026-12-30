"""Stand-alone exact controls for conditional two-line recovery.

No project modules, data, draws or numerical tables are imported.
"""
import json
from itertools import combinations
from math import gcd,comb

Z=(0,0,0,0)
e1,e2=(1,0,0,0),(0,1,0,0)
dx,dy=(1,0),(0,1)
RAYS=[(x,y) for x in range(17)for y in range(-16,17)
      if (x>0 or y>0) and x+abs(y)<=16 and gcd(x,y)==1]

def require(ok,why):
    if not ok:raise ValueError(why)

def dot(u,p):
    return u[0]*p[0]+u[1]*p[1]

def det(u,v):
    return u[0]*v[1]-u[1]*v[0]

def add(*polys):
    out={}
    for poly in polys:
        for p,v in poly.items():
            z=tuple(i+j for i,j in zip(out.get(p,Z),v,strict=True))
            if any(z):out[p]=z
            else:out.pop(p,None)
    return out

def shift(P,g,sign=1):
    return {(x+g[0],y+g[1]):tuple(sign*t for t in v)for (x,y),v in P.items()}

def times(P,g):
    return add(P,shift(P,g,-1)) if g else P

def block(p,v,*steps):
    P={p:v}
    for g in steps:P=times(P,g)
    return P

def project(P,u):
    return add(*({dot(u,p):z}for p,z in P.items()))

def divide(D,e):
    require(e!=0,'zero binomial image')
    out={}
    remaining=D.copy()
    # With a fixed sign of e the opposite extreme is initial each time.
    low,high=min(D,default=0),max(D,default=0)
    while remaining:
        j=min(remaining) if e>0 else max(remaining)
        require(low<=j<=high,'inexact scalar binomial')
        v=out[j]=remaining.pop(j)
        remaining=add(remaining,{j+e:v})
    return out

def first(P):
    # Only for the small synthetic controls. Include the first nonzero
    # homogeneous coefficient in the first visible channel.
    for r in range(23):
        for j in range(4):
            terms=[comb(r,k)*sum(c[j]*x**(r-k)*y**k for (x,y),c in P.items())for k in range(r+1)]
            if any(terms):
                return r,[q for q in RAYS if not sum(t*q[0]**(r-k)*q[1]**k for k,t in enumerate(terms))]
    return None,[]

def fits(P):
    require(0<len(P)<=2048 and all(max(map(abs,(*p,*v)))<=128 for p,v in P.items()),'raw domain')
    return len(P)

def exact(x,d):
    require(d!=0 and x%d==0,'nonintegral exponent or offset')
    return x//d

def parallel(z,a):
    return all(z[i]*a[j]==z[j]*a[i]for i,j in combinations(range(4),2))

def infer(P,u,v,w,g=None):
    D,L,M=det(u,v),det(w,v),det(u,w)
    require(D and L and M,'singular directions')
    def image(q):
        z=project(P,q)
        return divide(z,dot(q,g)) if g else z
    F,H,J=map(image,(u,v,w))
    require(F and H and J,'missing signal')
    a,b=F[min(F)],H[min(H)]
    for T,z in [(F,a),(H,b)]:
        require(all(parallel(y,z)for y in T.values()),'rank')
        require(all(sum(y[j]for y in T.values())==0 for j in range(4)),'not centered')
    ij=next(((i,j) for i,j in combinations(range(4),2) if a[i]*b[j]!=a[j]*b[i]),None)
    require(ij is not None,'dependent colors')
    i,j=ij
    X=[p for p,z in J.items() if z[i]*b[j]!=z[j]*b[i]]
    Y=[p for p,z in J.items() if a[i]*z[j]!=a[j]*z[i]]
    def recover(S,T,c,d):
        require(S,'color annihilated')
        t=[exact(f(D*p for p in S)-f(c*k for k in T),d)for f in (min,max)]
        require(t[0]==t[1],'inconsistent endpoints')
        return t[0]
    alpha,beta=recover(X,F,L,M),recover(Y,H,M,L)
    return (alpha,beta),(D,L,M),(F,H,J)

def check_mixed(params):
    (alpha,beta),(D,L,M),(F,H,J)=params
    A={exact(L*k+M*alpha,D):z for k,z in F.items()}
    B={exact(L*beta+M*k,D):z for k,z in H.items()}
    require(add(A,B)==J,'mixed spectrum mismatch')

def reconstruct(P,u,v,w,g=None,selected=()):
    params=infer(P,u,v,w,g)
    check_mixed(params)
    (alpha,beta),(D,L,M),(F,H,J)=params
    def point(k,l):
        a,b=v[1]*k-u[1]*l,u[0]*l-v[0]*k
        require(a%D==b%D==0,'off lattice')
        p=(a//D,b//D)
        require(max(map(abs,p))<=128 and (not g or max(abs(p[j]+g[j])for j in (0,1))<=128),'key range')
        return p
    A={point(k,alpha):z for k,z in F.items()}
    B={point(beta,l):z for l,z in H.items()}
    lifted=times(add(A,B),g)
    residual=add(P,shift(lifted,(0,0),-1))
    require(all(not project(residual,r)for r in (u,v,w,*selected)),'visible residual')
    return (alpha,beta),lifted,residual

def fails(f,why):
    try:f()
    except ValueError as err:
        require(str(err)==why,'wrong guard')
        return str(err)
    raise ValueError('missed guard')

def same(P,Q,dirs):
    require(P!=Q and all(project(P,t)==project(Q,t)for t in dirs),'distinct examples')

def run():
    # Opposite determinant sign, one negative coordinate of the mixed
    # direction, a negative projected common factor and nonorthogonal colors.
    u,v,w=(1,1),(1,-1),(1,2)
    g,s=(1,3),(3,-1)
    a,b=(1,2,0,1),(3,1,1,0)
    A=block((-3,2),a,*((1,1),)*4)
    B=block((4,5),b,*((1,-1),)*5)
    R=block((-11,-9),e1,(1,-1),(1,1),(2,-1))
    P=times(add(A,B,R),g)
    P0=times(add(A,B),g)
    r,roots=first(P)
    require(r==4 and set(roots)=={u,v,w,s},'leading roots')
    require(first(P0)[0]==5 and {u,v}.difference(first(P0)[1]),'pure model roots')
    require(all(not project(times(R,g),t)for t in roots),'hidden remainder')
    offsets,C,residual=reconstruct(P,u,v,w,g,roots)
    require(offsets==(-5,9) and C==P0 and residual==times(R,g),'positive example')
    other,D,_=reconstruct(P,u,v,w,(-1,-3),roots)
    require(other==(-7,13) and D==C,'factor orientation')
    out=dict(success=dict(keys=fits(P),order=r,roots=roots,pure_roots=first(P0)[1],
                          offsets=offsets,reversed_factor=other))
    # Mixed in the coordinate system, but a common zero for the binomial.
    alt=times(add(shift(A,(1,-1)),shift(B,(1,1)),R),g)
    same(P,alt,(u,v,s))
    out['blind_mixed']=fails(lambda:reconstruct(P,u,v,s,g),'zero binomial image')
    fits(alt)
    u,v,w=dx,dy,(1,1)
    R=block((-10,8),e1,dx,dy,(1,-1))
    A=block((0,0),e1,*([dx]*6))
    B=block((0,0),e2,*([dy]*6))
    E=block((1,0),e1,dx,dx,dy,dy)
    P=add(A,B,R,E)
    require(set(first(P)[1])=={u,v,w} and infer(P,u,v,w)[0]==(0,0),'interior perturbation')
    out['interior']=dict(keys=fits(P),offsets=[0,0],guard=fails(
        lambda:reconstruct(P,u,v,w),'mixed spectrum mismatch'))
    # Equal colors. Swapping line offsets leaves all three spectra unchanged.
    def carriers(a,b):
        return add(block((0,a),e1,*([dx]*4)),block((b,0),e1,*([dy]*4)))
    P,Q=add(R,carriers(1,3)),add(R,carriers(3,1))
    same(P,Q,(u,v,w))
    alt=add(P,shift(carriers(3,1),(0,0),-1))
    require(first(alt)[0]==3 and all(not project(alt,r)for r in (u,v,w)),'alternate decomposition')
    out['parallel']=dict(keys=[fits(P),fits(Q)],offsets=[[1,3],[3,1]],
                         guard=fails(lambda:reconstruct(P,u,v,w),'dependent colors'))
    # Every full projected coefficient agrees, yet a line is off the lattice.
    u,v,w=(1,0),(1,2),(3,4)
    f=(2,-1)
    A=add(block((1,0),e1,*([f]*4)),block((3,-2),e1,*([f]*4)))
    B=block((0,0),e2,*([dy]*4))
    R=block((-10,-10),e1,dy,f,(4,-3))
    P=add(A,B,R)
    require(first(P)[0]==3 and set(first(P)[1])=={u,v,w},'lattice control roots')
    params=infer(P,u,v,w)
    require(params[0]==(0,0) and all(k%2 for k in params[2][0]),'odd support')
    check_mixed(params)
    out['lattice']=dict(keys=fits(P),offsets=params[0],A_support=sorted(params[2][0]),
                        mixed_exact=True,guard=fails(lambda:reconstruct(P,u,v,w),'off lattice'))
    return out

if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
